import tempfile
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import ClientProfile
from apps.core.models import ProcessStep

from .models import HiringRequest, Industry, StaffingService

User = get_user_model()


class SlugTests(TestCase):
    def test_slug_is_created_from_name(self):
        service = StaffingService.objects.create(name="Bulk Hiring")
        self.assertEqual(service.slug, "bulk-hiring")

    def test_similar_names_get_different_slugs(self):
        Industry.objects.create(name="Real Estate")
        second = Industry.objects.create(name="Real-Estate")
        self.assertEqual(second.slug, "real-estate-2")

    def test_slug_stays_same_when_name_changes(self):
        industry = Industry.objects.create(name="Banking")
        industry.name = "Banking and Finance"
        industry.save()
        self.assertEqual(industry.slug, "banking")


class HiringRequestTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(
            "hr@example.com", "Strong-pass-123", role=User.Role.CLIENT
        )
        self.client_profile = ClientProfile.objects.create(
            user=user, company_name="ABC Ltd"
        )
        self.service = StaffingService.objects.create(name="Permanent")

    def make_request(self, **extra):
        data = {
            "client": self.client_profile,
            "service": self.service,
            "job_title": "Python Developer",
            "description": "Build websites",
        }
        return HiringRequest(**{**data, **extra})

    def test_good_request_is_saved_as_new(self):
        request = self.make_request(min_salary=300000, max_salary=600000)
        request.full_clean()
        request.save()
        self.assertEqual(request.status, HiringRequest.Status.NEW)

    def test_only_one_salary_value_is_allowed(self):
        self.make_request(min_salary=300000).full_clean()
        self.make_request(max_salary=600000).full_clean()

    def test_wrong_numbers_are_rejected(self):
        wrong = [
            {"positions": 0},
            {"min_experience": 5, "max_experience": 2},
            {"min_salary": 600000, "max_salary": 300000},
        ]
        for values in wrong:
            with self.subTest(values=values):
                with self.assertRaises(ValidationError):
                    self.make_request(**values).full_clean()

    def test_used_service_cannot_be_deleted(self):
        self.make_request().save()
        with self.assertRaises(ProtectedError):
            self.service.delete()


class StaffingPageTests(TestCase):
    """The public page, and the command that saves the pictures."""

    def test_page_shows_the_database_and_the_pictures(self):
        with tempfile.TemporaryDirectory() as folder, self.settings(MEDIA_ROOT=folder):
            StaffingService.objects.create(name="Bulk Hiring", short_description="Many people")
            StaffingService.objects.create(name="New One")
            StaffingService.objects.create(name="RPO", is_active=False)
            Industry.objects.create(name="Banking")
            ProcessStep.objects.create(division="staffing", title="Source")
            ProcessStep.objects.create(division="training", title="Enrol")
            for _ in range(2):  # the second time, it changes nothing
                call_command("add_staffing_pictures", stdout=StringIO())
            services = {item.name: item for item in StaffingService.objects.all()}
            self.assertEqual(services["Bulk Hiring"].image.name, "staffing/bulk-hiring.webp")
            self.assertFalse(services["New One"].image)
            page = self.client.get("/staffing/")
            for text in ("Bulk Hiring", "Many people", services["Bulk Hiring"].image.url,
                         'id="new-one"', "Banking", "Source", reverse("accounts:client_signup")):
                self.assertContains(page, text)
            self.assertNotContains(page, 'id="rpo"')
            self.assertNotContains(page, "Enrol")

    def test_page_opens_without_content(self):
        self.assertEqual(self.client.get("/staffing/").status_code, 200)
