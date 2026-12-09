import unittest

from src.tickets.data import find_ticket
from src.web.ticket import digital_number, render_digital


class DigitalTicketTest(unittest.TestCase):
    def test_digital_number(self):
        self.assertEqual(digital_number(47), "47")

    def test_preview_shows_number_route_and_departure(self):
        preview = render_digital(find_ticket(312))
        self.assertEqual(preview, "Ticket 312 - South Quay -> Lantern Bay - departs 12:05")


if __name__ == "__main__":
    unittest.main()
