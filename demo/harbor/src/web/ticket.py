"""Digital tickets: what the passenger sees on the Harbor web page."""


def digital_number(number):
    """The ticket number as it appears on a digital ticket."""
    return str(number)


def render_digital(ticket):
    """A one-line preview of the digital ticket."""
    return "Ticket {} - {} - departs {}".format(
        digital_number(ticket["number"]), ticket["route"], ticket["departure"]
    )
