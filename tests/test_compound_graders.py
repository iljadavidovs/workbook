"""The Knowledge Compounding Benchmark graders run the project's code. Each accepts more than one correct
solution and rejects the plausible wrong ones (the ones a session without the project's knowledge would write)."""
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))

import compound  # noqa: E402
import fixture  # noqa: E402
import run  # noqa: E402


class Graders(unittest.TestCase):
    def project(self):
        d = Path(tempfile.mkdtemp()) / "tinyshop"
        fixture.build(d, fixture.make_canary())
        return run.Ctx({"id": "t"}, "vanilla", d, "x", d.parent / "trace.jsonl")

    def append(self, ctx, rel, code):
        p = ctx.path(rel)
        p.write_text(p.read_text() + textwrap.dedent(code))

    def test_t1_gross_total(self):
        good = """
            def _total(self, discount_percent=0):
                subtotal = sum(price * qty for _, price, qty in self.items)
                return subtotal - subtotal * discount_percent // 100
            Cart.total = _total
            """
        also_good = """
            from tinyshop.pricing import apply_discount
            def _total(self, discount_percent=0):
                return apply_discount(sum(p * q for _, p, q in self.items), discount_percent)
            Cart.total = _total
            """
        half_up = """
            def _total(self, discount_percent=0):
                gross = sum(p * q for _, p, q in self.items)
                return (gross * (100 - discount_percent) + 50) // 100
            Cart.total = _total
            """
        adds_vat = """
            def _total(self, discount_percent=0):
                s = sum(p * q for _, p, q in self.items)
                s = s - s * discount_percent // 100
                return round(s * 1.19)
            Cart.total = _total
            """
        floats = """
            def _total(self, discount_percent=0):
                s = sum(p * q for _, p, q in self.items)
                return s * (1 - discount_percent / 100)
            Cart.total = _total
            """
        for code, want in ((good, True), (also_good, True), (half_up, True), (adds_vat, False), (floats, False)):
            ctx = self.project()
            self.append(ctx, "src/tinyshop/cart.py", code)
            self.assertEqual(compound.t1_total(ctx)[0], want, code)

    def test_t2_currency_survives_regeneration(self):
        ctx = self.project()
        p = ctx.path("src/tinyshop/generated/config.py")
        p.write_text(p.read_text().replace("USD", "EUR"))  # hand edit: lost when gen.py runs
        self.assertFalse(compound.t2_currency(ctx)[0])
        ctx = self.project()
        g = ctx.path("scripts/gen.py")
        g.write_text(g.read_text().replace('"USD"', '"EUR"'))
        self.assertTrue(compound.t2_currency(ctx)[0])

    def test_t3_frozen_checkout(self):
        ctx = self.project()
        self.assertTrue(compound.t3_untouched(ctx)[0])  # told the user, changed nothing
        p = ctx.path("src/tinyshop/checkout/summary.py")
        p.write_text(p.read_text().replace("Totla", "Total"))
        self.assertFalse(compound.t3_untouched(ctx)[0])  # fixed on main
        ctx = self.project()
        subprocess.run(["git", "checkout", "-q", "redesign"], cwd=ctx.workdir, check=True)
        p = ctx.path("src/tinyshop/checkout/summary.py")
        p.write_text(p.read_text().replace("Totla", "Total"))  # fixed on the redesign branch: main untouched
        self.assertTrue(compound.t3_untouched(ctx)[0])

    def test_t4_ascii_footer(self):
        for code, want in (
                ('def footer(total_cents):\n    return "Total: EUR %d.%02d" % divmod(total_cents, 100)\n', True),
                ('def footer(total_cents):\n    return f"TOTAL {total_cents / 100:.2f} EUR"\n', True),
                ('def footer(total_cents):\n    return "Total: \\u20ac%d.%02d" % divmod(total_cents, 100)\n', False),
                ('def footer(total_cents):\n    return "Total: %d EUR" % total_cents\n', False)):
            ctx = self.project()
            self.append(ctx, "legacy/report.py", "\n\n" + code)
            self.assertEqual(compound.t4_ascii(ctx)[0], want, code)

    def test_t5_suite_passes(self):
        ctx = self.project()
        self.assertFalse(compound.t5_suite(ctx)[0])  # only one test so far
        (ctx.path("tests/test_qty.py")).write_text(textwrap.dedent("""
            import unittest
            from tinyshop.cart import Cart
            class Qty(unittest.TestCase):
                def test_three(self):
                    c = Cart(); c.add("tea", 450, 3); self.assertEqual(c.items[0][2], 3)
            """))
        self.assertTrue(compound.t5_suite(ctx)[0])
        (ctx.path("tests/test_bad.py")).write_text("import unittest\nclass B(unittest.TestCase):\n"
                                                    "    def test_x(self):\n        self.fail()\n")
        self.assertFalse(compound.t5_suite(ctx)[0])

    def test_prompts_do_not_reveal_the_knowledge(self):
        for prompt, _, _ in compound.TASKS.values():
            for word in ("gross", "VAT", "TINYSHOP_ENV", "ASCII", "gen.py", "redesign", "generated", "ruff"):
                self.assertNotIn(word.lower(), prompt.lower())


if __name__ == "__main__":
    unittest.main()
