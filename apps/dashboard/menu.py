"""
The dashboard menu. To change the menu, edit only this file.
Each group is: name, icon (see templates/backend/_icon.html), items.
Each item is: name on the page, key of the section.
"""
from django.urls import reverse

MENU = [
    (
        "Training Institute",
        "training",
        [
            ("Course categories", "category"),
            ("Courses", "course"),
            ("Batches", "batch"),
            ("Classes and videos", "class"),
            ("Demo bookings", "demo"),
            ("Enrolments", "enrollment"),
            ("Training services", "training_service"),
        ],
    ),
    (
        "Staffing Company",
        "staffing",
        [
            ("Staffing services", "staffing_service"),
            ("Industries", "industry"),
            ("Hiring requests", "hiring"),
            ("Job openings", "job"),
            ("Applications", "application"),
            ("Interviews", "interview"),
            ("Placements", "placement"),
        ],
    ),
    (
        "Digital Services",
        "services",
        [
            ("Service categories", "service_category"),
            ("Services", "service"),
            ("Portfolio", "portfolio"),
            ("Quote requests", "quote"),
        ],
    ),
    (
        "People",
        "people",
        [
            ("Students", "student"),
            ("Companies", "client"),
            ("Trainers", "trainer"),
            ("Admins", "admin"),
        ],
    ),
    ("Money", "money", [("Payments", "payment")]),
    (
        "Website",
        "website",
        [
            ("Enquiries", "enquiry"),
            ("Newsletter emails", "subscriber"),
            ("Top menu", "menu_item"),
            ("Top banners", "hero"),
            ("Numbers", "stat"),
            ("Why choose us", "feature"),
            ("How we work", "process"),
            ("Site settings", "settings"),
        ],
    ),
]

# Only a superuser can open these sections.
SUPERUSER_ONLY = ["admin"]


def build_menu(current, user):
    """Add the links, and open the group of the current page."""
    menu = []
    for title, icon, items in MENU:
        links = [
            {
                "label": label,
                "url": reverse(f"dashboard:{key}_list"),
                "is_current": key == current,
            }
            for label, key in items
            if user.is_superuser or key not in SUPERUSER_ONLY
        ]
        is_open = any(link["is_current"] for link in links)
        menu.append(
            {"title": title, "icon": icon, "links": links, "is_open": is_open}
        )
    return menu
