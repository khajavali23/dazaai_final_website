"""
Data that every website page can use: {{ site }}, {{ main_menu }} and
{{ departments }} (the menu items of Staffing, Training and Services).

It is lazy: the database is asked only when a template uses the data. So the
dashboard pages do not become slower.
"""
from django.urls import reverse
from django.utils.functional import SimpleLazyObject

from apps.services.models import DigitalService
from apps.staffing.models import StaffingService
from apps.training.models import Course, TrainingService

from .models import MenuItem, SiteSettings


DEPARTMENTS = (MenuItem.Page.STAFFING, MenuItem.Page.TRAINING, MenuItem.Page.SERVICES)


def website(request):
    main_menu = SimpleLazyObject(lambda: build_main_menu(request))
    return {
        "site": SimpleLazyObject(SiteSettings.load),
        "main_menu": main_menu,
        "departments": SimpleLazyObject(
            lambda: [item for item in main_menu if item["page"] in DEPARTMENTS]
        ),
    }


def build_main_menu(request):
    match = request.resolver_match
    current = match.url_name if match and match.app_name == "core" else ""
    menu = [
        {
            "page": item.page,
            "label": item.label,
            "tagline": item.tagline,
            "button_text": item.button_text,
            "footer_button_text": item.footer_button_text,
            "url": reverse(f"core:{item.page}"),
            "is_current": item.page == current,
            "groups": get_groups(item),
        }
        for item in MenuItem.objects.active()
    ]
    for item in menu:  # all links in one list, without the group titles
        item["links"] = [link for group in item["groups"] for link in group["links"]]
    return menu


def get_groups(item):
    """The items of a big dropdown: [{"title": ..., "links": [...]}, ...]."""
    get = {
        MenuItem.Page.STAFFING: staffing_groups,
        MenuItem.Page.TRAINING: training_groups,
        MenuItem.Page.SERVICES: service_groups,
    }.get(item.page)
    return get(item) if get else []


def staffing_groups(item):
    return make_groups(item, [("", StaffingService.objects.active())])


def training_groups(item):
    services = TrainingService.objects.active()
    return make_groups(item, [*by_category(Course), (item.label, services)])


def service_groups(item):
    return make_groups(item, by_category(DigitalService))


def by_category(model):
    """[(category name, [items]), ...], only for shown items."""
    rows = (
        model.objects.active()
        .filter(category__is_active=True)
        .select_related("category")
        .order_by("category__display_order", "category_id", "display_order", "id")
    )
    groups = {}
    for row in rows:
        groups.setdefault(row.category.name, []).append(row)
    return groups.items()


def make_groups(item, groups):
    page = reverse(f"core:{item.page}")
    result = []
    for title, rows in groups:
        links = [
            {
                "name": row.name,
                "about": row.short_description,
                "slug": row.slug,
                "url": f"{page}#{row.slug}",
            }
            for row in rows
        ]
        if links:
            result.append({"title": title, "links": links})
    return result
