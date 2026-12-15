"""
Saves the 3D pictures from apps/training/pictures/ in the database.

Run: python manage.py add_training_pictures
The file name is the slug of the training or the course. top.webp is the prize at the top of the
tower, and it goes to the Training banner. It is safe to run again.
"""
from pathlib import Path

from django.core.management.base import BaseCommand

from apps.core.models import Division, HeroSection
from apps.core.pictures import add_pictures
from apps.training.models import Course, TrainingService

FOLDER = Path(__file__).resolve().parents[2] / "pictures"


class Command(BaseCommand):
    help = "Adds the 3D pictures to trainings and courses without a picture."

    def handle(self, *args, **options):
        items = [*TrainingService.objects.all(), *Course.objects.all()]
        rows = [(item, item.slug) for item in items]
        banners = HeroSection.objects.active().filter(division=Division.TRAINING)
        rows += [(banner, "top") for banner in banners]
        add_pictures(rows, FOLDER, self.stdout.write)
