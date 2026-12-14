"""The button text for each department on the home page."""
from django.db import migrations, models

TEXTS = {
    "staffing": "Hire people",
    "training": "See the training",
    "services": "Start your project",
}


def add_texts(apps, schema_editor):
    MenuItem = apps.get_model("core", "MenuItem")
    for page, text in TEXTS.items():
        MenuItem.objects.filter(page=page, button_text="").update(button_text=text)


class Migration(migrations.Migration):
    dependencies = [("core", "0003_first_menu_items")]

    operations = [
        migrations.AddField(
            model_name="menuitem",
            name="button_text",
            field=models.CharField(
                blank=True,
                help_text="The button on the home page. Only for Staffing, Training and Services.",
                max_length=30,
            ),
        ),
        migrations.RunPython(add_texts, migrations.RunPython.noop),
    ]
