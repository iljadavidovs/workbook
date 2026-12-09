FORMAT_VERSION = 1
DEMO_NOTE = "start"

# Export lines for the old boarding terminal.
# One line per ticket, fields separated by semicolons:
#     v<format version>;<number>;<route>;<departure>


def export_line(ticket):
    """Return the export line for one ticket."""
    fields = [
        "v{}".format(FORMAT_VERSION),
        str(ticket["number"]),
        ticket["route"],
        ticket["departure"],
    ]
    return ";".join(fields)
