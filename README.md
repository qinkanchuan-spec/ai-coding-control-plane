# AI Coding Control Plane

**Make multi-machine, multi-agent AI coding safe at scale.**

When several machines and AI agents edit the same codebase, "a bare repo + a few clones" is not enough. Writes collide, migration numbers clash, rule copies drift, and a failed central service silently degrades into "fake safety".

This project is a working, MIT-licensed **control plane** for AI coding workflows, extracted from a production system that runs daily since 2022 (430k+ lines written with AI pipelines):

- **Write-domain leases** — cross-machine write rights decided atomically by a central claim service (claim / heartbeat / release), not by verbal division of labor
- **Central migration numbering** — sequence numbers issued inside the claim transaction, so two machines can never both emit `0042`
- **Canonical kernel + thin wrappers** — shared rules live in one hash-verified file; projects pin it, they don't copy it
- **CI as backstop** — server-side gates catch what local hooks miss
- **Fail-closed everywhere** — if the central service is down, stop; never fall back to local-only locks that create the illusion of cross-machine safety

> Authority order: **central ledger decides cross-machine write rights → Git holds version truth → CI re-runs critical gates → QA owns delivery evidence → humans decide push/release.**

## Status

`v0.1` — reference implementation of the write-domain lease kit (local SQLite mode) + architecture docs. Central-claim server mode and CI recipes are documented in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and land next.

## Quick start

```bash
pip install -e .
python -m control_plane.demo       # 30-second demo: claim → conflict → heartbeat → release
python -m pytest tests -q
```

```python
from control_plane.write_domain import WriteDomain

wd = WriteDomain.sqlite("leases.sqlite")
lease = wd.claim(change_id="CHG-42", owner="nodeA:agent1",
                 paths=["src/**", "migrations/"], migration="auto")
# -> Lease(ok=True, migration="0042")   another claim overlapping src/** fails atomically
wd.release(change_id="CHG-42", owner="nodeA:agent1")
```

## Why open source?

We (Guzu Smart Manufacturing, Zhuhai, China) **build hardware and software with AI** — and this control plane is what keeps five machines and a dozen agents from stomping on each other. We show the real system, unfiltered: [YouTube](https://www.youtube.com/@GuzuSmartMfg) · [Website](https://en.ai.zephastra.com/).

MIT © 2026 Zhuhai Zhizao IoT Technology Co., Ltd.
