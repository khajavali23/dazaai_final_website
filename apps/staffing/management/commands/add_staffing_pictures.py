"""
Saves the 3D pictures from apps/staffing/pictures/ in the database.

Run: python manage.py add_staffing_pictures
The file name is the slug of the service. It is safe to run again.
"""
from pathlib import Path

from django.core.management.base import BaseCommand

from apps.core.pictures import add_pictures
from apps.staffing.models import StaffingService

FOLDER = Path(__file__).resolve().parents[2] / "pictures"


class Command(BaseCommand):
    help = "Adds the 3D pictures to staffing services without a picture."

    def handle(self, *args, **options):
        rows = [(service, service.slug) for service in StaffingService.objects.all()]
        add_pictures(rows, FOLDER, self.stdout.write)
