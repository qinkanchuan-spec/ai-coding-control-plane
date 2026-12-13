# Architecture

The authority order, top to bottom:

1. **Central ledger** decides cross-machine write rights (claim/heartbeat/release; fail-closed).
2. **Git** holds version facts (push, then verify remote main SHA with `ls-remote`).
3. **CI** re-runs critical gates server-side (catches bypassed local hooks).
4. **QA** owns delivery evidence (doctor / guard / unit / fast / db gates).
5. **Humans** decide push & release. Nothing auto-pushes, nothing auto-releases.

## The three pains this solves

| Pain | Incident shape | Mechanism |
|---|---|---|
| Cross-machine write collisions | Two machines edit shared files, overwrite commits, duplicate fixes | change-order file list → path normalization → overlap detection → atomic central claim → TTL heartbeat → release |
| Migration number clashes | Each machine takes max+1 locally → duplicate revisions / multi-head | migrations directory exclusive as a whole; sequence numbers issued inside the central claim transaction |
| Rule-copy drift | Same script copied 5 ways; CRLF rewrites hashes; a project quietly bypasses new rules | canonical kernel + thin-wrapper hash verification + vendor LF + CI fixed ref |

## Design rules

- Local file locks only protect one machine — never advertise them as cross-machine locks.
- Central mode is explicit config; timeout / non-2xx / bad schema / bad ledger ⇒ **fail-closed**. Prefer stopping over fake cross-machine safety.
- Local mode is honest about scope: mutex per machine only; CI does migration gates and format checks.
- Failed bootstrap leaves `.failed-*` artifacts and releases its lease in `finally` — diagnose and retry, never silently delete.

## Roadmap

- v0.1 (this repo): local-mode lease kit + docs ✅
- v0.2: central claim server (single instance, SQLite WAL ledger) + client
- v0.3: CI recipes (GitHub Actions gate example), canonical-kernel hash tooling
- v0.4: multi-active mode (shared authoritative store + leader election)
