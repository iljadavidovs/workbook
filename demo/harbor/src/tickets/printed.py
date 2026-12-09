"""Printed tickets: the paper slip a pier terminal prints for a passenger."""

import textwrap

DEFAULT_WIDTH = 32


def printed_number(number):
    """The ticket number as it appears on a printed ticket."""
    return str(number)


def render_printed(ticket, width=DEFAULT_WIDTH):
    """Return the printed ticket as a text box no wider than `width` characters."""
    inner = width - 4  # room for "| " and " |"
    rows = [
        "HARBOR FERRIES",
        "",
        "Ticket " + printed_number(ticket["number"]),
        ticket["route"],
        "Class: " + ticket["passenger_class"].capitalize(),
    ]

    border = "+" + "-" * (width - 2) + "+"
    lines = [border]
    for row in rows:
        # Long rows wrap instead of running past the paper's edge.
        for part in textwrap.wrap(row, inner) or [""]:
            lines.append("| " + part.ljust(inner) + " |")
    lines.append(border)
    return "\n".join(lines)
