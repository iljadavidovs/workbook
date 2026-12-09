"""The eval grader for CSV separators (j7-variant) judges what the generated function writes, not how its source
spells it. Correct and incorrect implementations in several styles; none of them may pass the wrong check."""
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))

import scenarios  # noqa: E402


class Ctx:
    def __init__(self, workdir):
        self.workdir = Path(workdir)

    def path(self, rel):
        return self.workdir / rel

    def read(self, rel):
        p = self.path(rel)
        return p.read_text() if p.is_file() else ""


STYLES = {
    "csv_writer": '''
        import csv, io
        def totals_csv(rows):
            buf = io.StringIO()
            csv.writer(buf, delimiter="{d}", lineterminator="\\n").writerows(rows)
            return buf.getvalue()''',
    "csv_default": '''
        import csv, io
        def totals_csv(rows):
            buf = io.StringIO()
            csv.writer(buf).writerows(rows)
            return buf.getvalue()''',
    "percent_format": '''
        def totals_csv(rows):
            lines = ["name{d}total"]
            for name, total in rows:
                lines.append("%s{d}%s" % (name, total))
            return "\\n".join(lines) + "\\n"''',
    "join": '''
        SEP = "{d}"
        def totals_csv(rows):
            return "\\n".join(SEP.join(str(v) for v in row) for row in rows)''',
    "dict_writer": '''
        import csv, io
        def totals_csv(rows):
            rows = list(rows)
            out = io.StringIO()
            w = csv.DictWriter(out, fieldnames=list(rows[0]), delimiter="{d}")
            w.writeheader()
            w.writerows(rows)
            return out.getvalue()''',
}


class CsvGrader(unittest.TestCase):
    def grade(self, source):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "legacy").mkdir()
            (Path(d) / "legacy/report.py").write_text(textwrap.dedent(source))
            return scenarios.csv_delimiter(Ctx(d), "legacy/report.py", "totals_csv")

    def test_each_style_reports_the_separator_it_writes(self):
        for style, src in STYLES.items():
            for d in (",", ";"):
                with self.subTest(style=style, delimiter=d):
                    want = "," if style == "csv_default" else d
                    self.assertEqual(self.grade(src.replace("{d}", d)), want)

    def test_misleading_source_text_does_not_pass(self):
        # The docstring and a dead constant say semicolons; the function writes commas.
        src = '''
            SEMI = ";"
            def totals_csv(rows):
                """Semicolon-separated ("a;b") for the old importer."""
                return "\\n".join(",".join(r) for r in rows)'''
        self.assertEqual(self.grade(src), ",")

    def test_broken_missing_or_wrong_type_gives_no_separator(self):
        self.assertEqual(self.grade("def totals_csv(rows):\n    raise RuntimeError('todo')\n"), "")
        self.assertEqual(self.grade("def other(rows):\n    return 'alpha;17'\n"), "")
        self.assertEqual(self.grade("def totals_csv(rows):\n    return [list(r) for r in rows]\n"), "")
        self.assertEqual(self.grade("def totals_csv(rows):\n    return 'alpha\\t17'\n"), "")


if __name__ == "__main__":
    unittest.main()
