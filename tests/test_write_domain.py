"""Tests for the write-domain lease kit."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from control_plane.write_domain import WriteDomain  # noqa: E402


def fresh(tmp_path):
    return WriteDomain(str(tmp_path / "w.sqlite"))


def test_claim_and_conflict(tmp_path):
    wd = fresh(tmp_path)
    assert wd.claim("A", "n1", ["src/**"]).ok
    r = wd.claim("B", "n2", ["src/app.py"])
    assert not r.ok and r.conflicts
    assert wd.claim("B", "n2", ["docs/**"]).ok


def test_migration_sequence(tmp_path):
    wd = fresh(tmp_path)
    a = wd.claim("A", "n1", ["migrations/"], migration="auto")
    b = wd.claim("B", "n2", ["docs/**"], migration="auto")
    assert a.migration == "0001" and b.migration == "0002"


def test_owner_and_release(tmp_path):
    wd = fresh(tmp_path)
    wd.claim("A", "n1", ["src/**"])
    assert not wd.release("A", "n2").ok
    assert wd.release("A", "n1").ok
    assert wd.claim("B", "n2", ["src/**"], migration="auto").ok


def test_ttl_expiry(tmp_path):
    wd = fresh(tmp_path)
    wd.claim("A", "n1", ["src/**"], ttl=-1)  # already expired
    assert wd.claim("B", "n2", ["src/**"]).ok


def test_reclaim_same_owner_updates(tmp_path):
    wd = fresh(tmp_path)
    assert wd.claim("A", "n1", ["src/**"]).ok
    assert wd.claim("A", "n1", ["src/**", "tests/**"]).ok  # widen own domain
