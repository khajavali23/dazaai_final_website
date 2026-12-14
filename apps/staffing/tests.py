from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from django.test import TestCase

from apps.accounts.models import ClientProfile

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
