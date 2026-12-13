"""30-second demo: claim -> conflict -> heartbeat -> release."""
import os
import tempfile

from .write_domain import WriteDomain


def main():
    db = os.path.join(tempfile.gettempdir(), "control_plane_demo.sqlite")
    if os.path.exists(db):
        os.remove(db)
    wd = WriteDomain(db)
    a = wd.claim("CHG-1", "nodeA:agent", ["src/**", "migrations/"], migration="auto")
    print("A claims src/** + migrations/ ->", a)
    b = wd.claim("CHG-2", "nodeB:agent", ["src/app.py"])
    print("B claims src/app.py          ->", b, "(expected conflict)")
    c = wd.claim("CHG-2", "nodeB:agent", ["docs/**"])
    print("B claims docs/**              ->", c)
    print("A heartbeat                   ->", wd.heartbeat("CHG-1", "nodeA:agent"))
    print("B releases (wrong owner)      ->", wd.release("CHG-1", "nodeB:agent"))
    print("A releases                    ->", wd.release("CHG-1", "nodeA:agent"))
    d = wd.claim("CHG-2", "nodeB:agent", ["src/**"], migration="auto")
    print("B now claims src/**           ->", d, "(migration continues sequence)")


if __name__ == "__main__":
    main()
