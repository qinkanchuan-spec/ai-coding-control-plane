"""Write-domain lease kit — reference implementation (local SQLite mode).

Cross-machine mode (central claim service) follows the same contract:
  POST /v1/claim {change_id, owner, paths, migration} -> {ok, migration|null, conflicts}
  POST /v1/heartbeat {change_id, owner}               -> refresh TTL
  POST /v1/release {change_id, owner}                 -> release
Any non-2xx, timeout, or malformed response is fail-closed: the client stops.
"""
from __future__ import annotations

import fnmatch
import json
import sqlite3
import time
from dataclasses import dataclass, field


DEFAULT_TTL = 3600  # seconds


@dataclass
class Lease:
    ok: bool
    migration: str | None = None
    conflicts: list = field(default_factory=list)
    error: str | None = None


class WriteDomain:
    """Local-mode write-domain ledger. SQLite WAL; one process per machine
    is the deployment assumption (cross-machine goes through the central service)."""

    def __init__(self, db_path: str):
        self.con = sqlite3.connect(db_path, timeout=10)
        self.con.execute("PRAGMA journal_mode=WAL")
        self.con.executescript("""
        CREATE TABLE IF NOT EXISTS leases (
          change_id TEXT PRIMARY KEY,
          owner TEXT NOT NULL,
          paths TEXT NOT NULL,
          migration TEXT,
          expires_at REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS seq (
          prefix TEXT PRIMARY KEY, next INTEGER NOT NULL);
        """)

    def _expired_sweep(self):
        self.con.execute("DELETE FROM leases WHERE expires_at < ?", (time.time(),))

    @staticmethod
    def _overlap(paths_a, paths_b):
        for a in paths_a:
            for b in paths_b:
                if a == b or fnmatch.fnmatch(a, b) or fnmatch.fnmatch(b, a):
                    return True
        # migrations/ directory is exclusive as a whole
        ma = any(p.rstrip("/").endswith("migrations") for p in paths_a)
        mb = any(p.rstrip("/").endswith("migrations") for p in paths_b)
        if ma and mb:
            return True
        return False

    def claim(self, change_id: str, owner: str, paths: list[str],
              migration: str | None = None, ttl: int = DEFAULT_TTL) -> Lease:
        with self.con:
            self._expired_sweep()
            row = self.con.execute("SELECT owner, paths FROM leases WHERE change_id=?",
                                   (change_id,)).fetchone()
            if row and row[0] != owner:
                return Lease(ok=False, error="change owned by " + row[0])
            held = [json.loads(r[0]) for r in
                    self.con.execute("SELECT paths FROM leases WHERE change_id!=?", (change_id,))]
            conflicts = []
            for h in held:
                if self._overlap(paths, h):
                    conflicts.append(h)
            if conflicts:
                return Lease(ok=False, conflicts=conflicts)
            mig = None
            if migration == "auto":
                nxt = self.con.execute(
                    "SELECT next FROM seq WHERE prefix='default'").fetchone()
                n = (nxt[0] if nxt else 1)
                mig = f"{n:04d}"
                self.con.execute(
                    "INSERT INTO seq(prefix,next) VALUES('default',?) "
                    "ON CONFLICT(prefix) DO UPDATE SET next=?", (n + 1, n + 1))
            elif migration:
                mig = migration
            self.con.execute(
                "INSERT INTO leases(change_id,owner,paths,migration,expires_at) VALUES(?,?,?,?,?) "
                "ON CONFLICT(change_id) DO UPDATE SET owner=?, paths=?, migration=?, expires_at=?",
                (change_id, owner, json.dumps(sorted(paths)), mig, time.time() + ttl,
                 owner, json.dumps(sorted(paths)), mig, time.time() + ttl))
            return Lease(ok=True, migration=mig)

    def heartbeat(self, change_id: str, owner: str, ttl: int = DEFAULT_TTL) -> Lease:
        with self.con:
            self._expired_sweep()
            row = self.con.execute("SELECT owner FROM leases WHERE change_id=?",
                                   (change_id,)).fetchone()
            if not row or row[0] != owner:
                return Lease(ok=False, error="no matching lease")
            self.con.execute("UPDATE leases SET expires_at=? WHERE change_id=?",
                             (time.time() + ttl, change_id))
            return Lease(ok=True)

    def release(self, change_id: str, owner: str) -> Lease:
        with self.con:
            row = self.con.execute("SELECT owner FROM leases WHERE change_id=?",
                                   (change_id,)).fetchone()
            if not row or row[0] != owner:
                return Lease(ok=False, error="no matching lease")
            self.con.execute("DELETE FROM leases WHERE change_id=?", (change_id,))
            return Lease(ok=True)
