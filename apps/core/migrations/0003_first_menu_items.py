"""The first links of the top menu. Admin can change them in the dashboard."""
from django.db import migrations

ITEMS = [
    ("home", "Home", ""),
    ("staffing", "Staffing", "Find the right people for your company."),
    ("training", "Training", "Learn a skill and start your career."),
    ("services", "Services", "Websites, apps and videos for your business."),
    ("jobs", "Jobs", ""),
    ("about", "About", ""),
    ("contact", "Contact", ""),
]


def add_items(apps, schema_editor):
    MenuItem = apps.get_model("core", "MenuItem")
    for order, (page, label, tagline) in enumerate(ITEMS, start=1):
        MenuItem.objects.get_or_create(
            page=page,
            defaults={"label": label, "tagline": tagline, "display_order": order},
        )


class Migration(migrations.Migration):
    dependencies = [("core", "0002_top_menu")]

    operations = [migrations.RunPython(add_items, migrations.RunPython.noop)]
