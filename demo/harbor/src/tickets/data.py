"""The tickets Harbor knows about.

A real deployment would read these from the booking system; the demo keeps
a few in memory so every command works offline.
"""

TICKETS = {
    5: {
        "number": 5,
        "route": "North Pier -> Gull Island",
        "departure": "08:15",
        "passenger_class": "deck",
    },
    47: {
        "number": 47,
        "route": "North Pier -> Gull Island",
        "departure": "09:40",
        "passenger_class": "cabin",
    },
    312: {
        "number": 312,
        "route": "South Quay -> Lantern Bay",
        "departure": "12:05",
        "passenger_class": "deck",
    },
    1204: {
        "number": 1204,
        "route": "Lantern Bay -> North Pier",
        "departure": "17:30",
        "passenger_class": "vehicle",
    },
}


def find_ticket(number):
    """Return the ticket with this number, or None if Harbor has no such ticket."""
    return TICKETS.get(number)
