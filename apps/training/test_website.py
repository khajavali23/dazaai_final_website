import tempfile
from datetime import date, time
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.core.models import HeroSection, ProcessStep

from .models import Batch, ClassMode, Course, CourseCategory, TrainingService
from .views import open_batches


class TrainingPageTests(TestCase):
    """The public Training page, and the command that saves the pictures."""

    def setUp(self):
        self.category = CourseCategory.objects.create(name="Programming")

    def make_course(self, name, **extra):
        data = {"category": self.category, "duration": "Not added yet", "fee": 0}
        return Course.objects.create(name=name, **{**data, **extra})

    def test_page_shows_trainings_first_then_courses_with_pictures(self):
        with tempfile.TemporaryDirectory() as folder, self.settings(MEDIA_ROOT=folder):
            service = TrainingService.objects.create(name="Corporate Training")
            TrainingService.objects.create(name="Old Training", is_active=False)
            course = self.make_course("DevOps", short_description="Release software")
            self.make_course("Hidden Course", is_active=False)
            hero = HeroSection.objects.create(division="training", title="Learn a skill")
            ProcessStep.objects.create(division="training", title="Free Demo")
            ProcessStep.objects.create(division="staffing", title="Source people")
            for _ in range(2):  # the second time, it changes nothing
                call_command("add_training_pictures", stdout=StringIO())
            for item in (service, course, hero):
                item.refresh_from_db()
            self.assertEqual(service.image.name, "training/corporate-training.webp")
            self.assertEqual(course.image.name, "courses/devops.webp")
            page = self.client.get("/training/")
            for text in (service.image.url, course.image.url, hero.image.url, "Learn a skill",
                         "Release software", "Free Demo", reverse("accounts:student_signup")):
                self.assertContains(page, text)
            for text in ("Old Training", "Hidden Course", "Source people"):
                self.assertNotContains(page, text)
            html = page.content.decode()
            self.assertLess(
                html.index('id="corporate-training"'), html.index('id="devops"')
            )

    def test_fee_shows_only_when_admin_added_it(self):
        course = self.make_course("DevOps")
        page = self.client.get("/training/")
        self.assertNotContains(page, "₹")
        self.assertNotContains(page, "Not added yet")
        Course.objects.filter(pk=course.pk).update(fee=40000, duration="6 months")
        page = self.client.get("/training/")
        self.assertContains(page, "₹40,000")
        self.assertContains(page, "6 months")

    def test_page_opens_without_content(self):
        self.assertEqual(self.client.get("/training/").status_code, 200)

    def test_student_cannot_join_before_the_fee_is_added(self):
        batch = Batch.objects.create(
            course=self.make_course("DevOps"), name="Morning", mode=ClassMode.ONLINE,
            start_date=date(2027, 1, 4), start_time=time(9), end_time=time(11), days="Monday",
        )
        self.assertFalse(open_batches().exists())
        batch.fee = 0  # admin says: this batch is free
        batch.save()
        self.assertTrue(open_batches().exists())
        batch.fee = None
        batch.save()
        Course.objects.update(fee=40000)
        self.assertTrue(open_batches().exists())
