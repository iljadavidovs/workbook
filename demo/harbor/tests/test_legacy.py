import unittest

from src.legacy.exporter import FORMAT_VERSION, export_line
from src.tickets.data import find_ticket


class LegacyExportTest(unittest.TestCase):
    def test_export_line_fields(self):
        line = export_line(find_ticket(47))
        self.assertEqual(
            line, "v{};47;North Pier -> Gull Island;09:40".format(FORMAT_VERSION)
        )

    def test_export_line_starts_with_format_version(self):
        for number in (5, 312, 1204):
            line = export_line(find_ticket(number))
            self.assertTrue(line.startswith("v{};".format(FORMAT_VERSION)), line)


if __name__ == "__main__":
    unittest.main()
