"""Harbor: ferry tickets from the command line.

Usage:
    python3 harbor.py printed <ticket number>
"""

import os
import sys

from src.tickets.data import find_ticket
from src.tickets.printed import DEFAULT_WIDTH, render_printed

USAGE = "usage: python3 harbor.py printed <ticket number>"


def printer_width():
    """The paper width of the current terminal's printer, in characters."""
    return int(os.environ.get("HARBOR_PRINTER_WIDTH", DEFAULT_WIDTH))


def main(argv):
    if len(argv) != 2 or argv[0] != "printed":
        print(USAGE, file=sys.stderr)
        return 2

    try:
        number = int(argv[1])
    except ValueError:
        print("harbor: ticket number must be a whole number, got {!r}".format(argv[1]), file=sys.stderr)
        return 1

    ticket = find_ticket(number)
    if ticket is None:
        print("harbor: no ticket {}".format(number), file=sys.stderr)
        return 1

    print(render_printed(ticket, printer_width()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
