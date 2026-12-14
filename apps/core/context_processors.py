"""
Data that every website page can use: {{ site }} and {{ main_menu }}.

It is lazy: the database is asked only when a template uses the data. So the
dashboard pages do not become slower.
"""
from django.urls import reverse
from django.utils.functional import SimpleLazyObject

from apps.services.models import DigitalService
from apps.staffing.models import StaffingService
from apps.training.models import Course, TrainingService

from .models import MenuItem, SiteSettings


def website(request):
    return {
        "site": SimpleLazyObject(SiteSettings.load),
        "main_menu": SimpleLazyObject(lambda: build_main_menu(request)),
    }


def build_main_menu(request):
    match = request.resolver_match
    current = match.url_name if match and match.app_name == "core" else ""
    return [
        {
            "page": item.page,
            "label": item.label,
            "tagline": item.tagline,
            "url": reverse(f"core:{item.page}"),
            "is_current": item.page == current,
            "groups": get_groups(item),
        }
        for item in MenuItem.objects.active()
    ]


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
