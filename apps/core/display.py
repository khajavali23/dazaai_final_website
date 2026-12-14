"""Small helpers that show values nicely on pages and in tables."""
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.html import format_html

from .utils import rupees


def link(url, text):
    return format_html('<a href="{}">{}</a>', url, text)


def file_link(file, text):
    return link(file.url, text) if file else "Not added"


def show_day(value):
    return date_format(value, "d M Y") if value else "-"


def show_time(value):
    return date_format(timezone.localtime(value), "d M Y, g:i A") if value else "-"


def show_badge(item, field="status"):
    """Coloured label. The colour comes from style.css."""
    text = getattr(item, f"get_{field}_display")()
    return format_html('<span class="status {}">{}</span>', getattr(item, field), text)


# These make table columns. Example: ("Start", day("start_date"))


def day(field):
    return lambda item: show_day(getattr(item, field))


def moment(field):
    return lambda item: show_time(getattr(item, field))


def badge(field="status"):
    return lambda item: show_badge(item, field)


def choice(field):
    return lambda item: getattr(item, f"get_{field}_display")()


def money(field):
    def show(item):
        amount = getattr(item, field)
        return "-" if amount is None else rupees(amount)

    return show


def table(title, headings, rows, add=None, empty="Nothing here yet."):
    """
    A table on a page.
    rows: list of (link, [cells]). The link can be empty.
    add: (button text, link).
    """
    return {
        "title": title,
        "headings": headings,
        "rows": list(rows),
        "add": add,
        "empty": empty,
    }
