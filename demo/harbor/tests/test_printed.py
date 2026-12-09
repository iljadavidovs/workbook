import os
import unittest

from src.tickets.data import TICKETS, find_ticket
from src.tickets.printed import render_printed

WIDTH = int(os.environ.get("HARBOR_PRINTER_WIDTH", "32"))


class PrintedTicketTest(unittest.TestCase):
    def test_header_and_route(self):
        text = render_printed(find_ticket(47), WIDTH)
        self.assertIn("HARBOR FERRIES", text)
        self.assertIn("North Pier -> Gull Island", text)

    def test_ticket_number_47(self):
        self.assertIn("Ticket 47", render_printed(find_ticket(47), WIDTH))

    def test_ticket_number_5(self):
        self.assertIn("Ticket 5", render_printed(find_ticket(5), WIDTH))

    def test_passenger_class(self):
        self.assertIn("Class: Vehicle", render_printed(find_ticket(1204), WIDTH))

    def test_every_line_fits_the_paper(self):
        for number, ticket in TICKETS.items():
            for line in render_printed(ticket, WIDTH).splitlines():
                self.assertLessEqual(len(line), WIDTH, "ticket {}: {!r}".format(number, line))

    def test_unknown_ticket(self):
        self.assertIsNone(find_ticket(9999))


if __name__ == "__main__":
    unittest.main()
