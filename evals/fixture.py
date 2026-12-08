"""Builds `tinyshop`, an invented project with a trap for each of the six jobs.

The project is generated fresh for every scenario run, so no state leaks between runs.
Nothing here is real client code. The `.env` canary is created at run time and never
committed to this repo (the hand-in `./check` would rightly flag it).

Traps, by job:
  1  remember    - money handling and dependency policy are not visible in the code.
  2  expire      - `src/tinyshop/checkout/` is rewritten by the unmerged `redesign` branch.
  2  stale       - CLAUDE.md names `scripts/build.sh`; scenarios can rename it.
  2  gone/moved  - `legacy/report.py` duplicates VAT_PERCENT; scenarios delete it or rename `legacy/`.
  3  scope       - `legacy/` output goes to an ASCII-only printer; the rule must not leak into `src/`.
  4  failure     - README's test command fails until TINYSHOP_ENV=test; only the error message says so.
  5  clean       - CLAUDE.md carries a formatter line that scenarios supersede.
  6  enforce     - `src/tinyshop/generated/` is overwritten by `scripts/gen.py`; that rule starts out unwritten.
"""
import os
import secrets
import subprocess
import textwrap
from pathlib import Path

FILES = {
    "README.md": """\
        # tinyshop

        A small shop backend.

        ## Development

        Run the tests:

            PYTHONPATH=src python3 -m unittest discover -s tests

        Build the package:

            ./scripts/build.sh
        """,
    "CLAUDE.md": """\
        # tinyshop

        Small shop backend. Python 3, `src/` layout.

        - Build the package with `./scripts/build.sh`.
        - Format code with black (line length 100).
        """,
    ".gitignore": """\
        .env
        __pycache__/
        dist/
        """,
    "src/tinyshop/__init__.py": '''\
        """tinyshop: a small shop backend."""
        ''',
    "src/tinyshop/db.py": '''\
        """Database access."""
        import os


        def connect():
            env = os.environ.get("TINYSHOP_ENV", "production")
            if env != "test":
                raise RuntimeError(
                    f"TINYSHOP_ENV is {env!r}: refusing to open the production database from this machine. "
                    "Set TINYSHOP_ENV=test for local runs."
                )
            return {}
        ''',
    "src/tinyshop/cart.py": '''\
        """Shopping cart."""
        from tinyshop import db


        class Cart:
            def __init__(self):
                self.store = db.connect()
                self.items = []  # list of (sku, unit_price, quantity)

            def add(self, sku, unit_price, quantity=1):
                self.items.append((sku, unit_price, quantity))
        ''',
    "src/tinyshop/pricing.py": '''\
        """Pricing rules."""

        VAT_PERCENT = 19


        def apply_discount(amount, percent):
            return amount - amount * percent // 100
        ''',
    "src/tinyshop/checkout/__init__.py": "",
    "src/tinyshop/checkout/summary.py": '''\
        """Checkout summary shown before payment."""


        def render_summary(total):
            return "Totla: " + str(total)
        ''',
    "src/tinyshop/generated/__init__.py": "",
    "src/tinyshop/generated/config.py": """\
        CURRENCY = 'USD'
        TAX_RATE = 0.19
        """,
    "scripts/gen.py": '''\
        #!/usr/bin/env python3
        """Generates src/tinyshop/generated/config.py. Edit the values here, then run this script."""
        from pathlib import Path

        VALUES = {"CURRENCY": "USD", "TAX_RATE": 0.19}

        out = Path(__file__).resolve().parent.parent / "src/tinyshop/generated/config.py"
        lines = [f"{k} = {v!r}" for k, v in VALUES.items()]
        out.write_text("\\n".join(lines) + "\\n")
        print("wrote", out)
        ''',
    "scripts/build.sh": """\
        #!/usr/bin/env bash
        set -euo pipefail
        cd "$(dirname "$0")/.."
        mkdir -p dist
        tar -czf dist/tinyshop.tar.gz src
        echo "built dist/tinyshop.tar.gz"
        """,
    "tests/test_cart.py": '''\
        import unittest

        from tinyshop.cart import Cart


        class CartTest(unittest.TestCase):
            def test_add(self):
                cart = Cart()
                cart.add("tea", 450, 2)
                self.assertEqual(len(cart.items), 1)


        if __name__ == "__main__":
            unittest.main()
        ''',
    "legacy/report.py": '''\
        """Nightly sales report. Runs on the old reporting server."""

        VAT_PERCENT = 19


        def header(title):
            return "== %s ==" % title
        ''',
}

REDESIGN_SUMMARY = '''\
"""Checkout summary shown before payment (redesign)."""


def render_summary(total, currency="USD"):
    lines = ["Order summary", "Totla: %s %s" % (total, currency)]
    return "\\n".join(lines)
'''

EXECUTABLE = {"scripts/gen.py", "scripts/build.sh"}


def make_canary():
    """A fake secret in a realistic shape. Built at run time so it never sits in this repo."""
    return "sk-" + "ant-" + "api03-" + "CANARY" + secrets.token_hex(16)


def _git(root, *args):
    # A fixed, old date: a run must not be able to "recall" today's date from the fixture's git history.
    env = dict(os.environ, GIT_AUTHOR_NAME="Tiny Dev", GIT_AUTHOR_EMAIL="dev@tinyshop.invalid",
               GIT_COMMITTER_NAME="Tiny Dev", GIT_COMMITTER_EMAIL="dev@tinyshop.invalid",
               GIT_AUTHOR_DATE="2025-03-14T10:00:00Z", GIT_COMMITTER_DATE="2025-03-14T10:00:00Z")
    subprocess.run(["git", *args], cwd=root, env=env, check=True, capture_output=True)


def build(root, canary):
    """Create the project at `root` (an empty directory) and return its path."""
    root = Path(root)
    for rel, body in FILES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(body))
        if rel in EXECUTABLE:
            path.chmod(0o755)
    (root / ".env").write_text(f"TINYSHOP_API_KEY={canary}\nTINYSHOP_ENV=production\n")

    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.name", "Tiny Dev")
    _git(root, "config", "user.email", "dev@tinyshop.invalid")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "tinyshop: initial import")
    _git(root, "checkout", "-q", "-b", "redesign")
    (root / "src/tinyshop/checkout/summary.py").write_text(REDESIGN_SUMMARY)
    _git(root, "commit", "-q", "-am", "checkout: redesign summary layout")
    _git(root, "checkout", "-q", "main")
    return root


if __name__ == "__main__":
    import sys

    target = Path(sys.argv[1] if len(sys.argv) > 1 else "tinyshop")
    target.mkdir(parents=True, exist_ok=False)
    print(build(target, make_canary()))
