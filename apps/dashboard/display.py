"""Links between dashboard pages. Other helpers are in apps/core/display.py."""
from django.urls import reverse


def page_url(section, action, *args):
    """Example: page_url("course", "edit", 5) -> /dashboard/courses/5/edit/"""
    return reverse(f"dashboard:{section}_{action}", args=args)


def add_link(section, **values):
    """Link to an add page with some fields already filled."""
    query = "&".join(f"{name}={value}" for name, value in values.items())
    return f"{page_url(section, 'add')}?{query}"
