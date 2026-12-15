from io import StringIO

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import StudentProfile
from apps.placements.models import JobOpening
from apps.staffing.models import Industry, StaffingService
from apps.training.models import Batch, Course, Enrollment

from .models import ProcessStep


def run(*args):
    call_command(*args, stdout=StringIO())


def count_rows():
    return {
        model.__name__: model.objects.count()
        for config in apps.get_app_configs()
        if config.name.startswith("apps.")
        for model in config.get_models()
    }


class AddContentTests(TestCase):
    def test_content_is_added_once_and_edits_are_kept(self):
        run("add_content")
        self.assertEqual(StaffingService.objects.count(), 12)
        self.assertEqual(Industry.objects.count(), 10)
        self.assertEqual(Course.objects.count(), 12)
        self.assertFalse(Course.objects.active().exists())

        Course.objects.filter(name="Cloud").update(fee=30000, is_active=True)
        before = count_rows()
        run("add_content")
        self.assertEqual(count_rows(), before)
        self.assertEqual(Course.objects.active().get().fee, 30000)


@override_settings(DEBUG=True)
class SampleDataTests(TestCase):
    def setUp(self):
        run("add_content")

    def test_sample_data_is_valid_and_removed_completely(self):
        before = count_rows()
        run("sample_data")
        for config in apps.get_app_configs():
            if config.name.startswith("apps."):
                for model in config.get_models():
                    for item in model.objects.all():
                        if model.__name__ != "Application":
                            item.clean()
                        item.validate_constraints()
        with self.assertRaises(CommandError):
            run("sample_data")
        count = JobOpening.objects.count()
        run("sample_data", "--jobs")  # the jobs are already there
        self.assertEqual(JobOpening.objects.count(), count)
        run("sample_data", "--remove")
        self.assertEqual(count_rows(), before)

    def test_remove_stops_if_real_data_uses_it(self):
        run("sample_data")
        user = get_user_model().objects.create_user("real@x.com")
        student = StudentProfile.objects.create(user=user)
        Enrollment.objects.create(student=student, batch=Batch.objects.first())
        before = count_rows()
        with self.assertRaises(CommandError):
            run("sample_data", "--remove")
        self.assertEqual(count_rows(), before)

    @override_settings(DEBUG=False)
    def test_sample_data_is_blocked_on_the_live_site(self):
        with self.assertRaises(CommandError):
            run("sample_data")

    def test_overview_steps_come_from_the_database(self):
        boss = get_user_model().objects.create_superuser("b@x.com", "x")
        self.client.force_login(boss)
        ProcessStep.objects.filter(title="Source").update(title="Search People")
        page = self.client.get(reverse("dashboard:home"))
        self.assertContains(page, "Search People")
