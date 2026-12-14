from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import Division, Enquiry, HeroSection, SiteSettings, Stat


class SiteSettingsTests(TestCase):
    def test_only_one_row_exists(self):
        site = SiteSettings.load()
        site.phone = "+919876543210"
        site.save()
        self.assertEqual(SiteSettings.load().phone, "+919876543210")
        self.assertEqual(SiteSettings.objects.count(), 1)


class HeroSectionTests(TestCase):
    def setUp(self):
        HeroSection.objects.create(division=Division.TRAINING, title="Learn")

    def test_second_active_hero_is_rejected(self):
        with self.assertRaises(ValidationError):
            HeroSection(division=Division.TRAINING, title="New").full_clean()

    def test_hidden_hero_and_other_division_are_allowed(self):
        HeroSection(
            division=Division.TRAINING, title="Draft", is_active=False
        ).full_clean()
        HeroSection(division=Division.STAFFING, title="Hire").full_clean()

    def test_unsafe_button_link_is_rejected(self):
        hero = HeroSection(
            division=Division.STAFFING,
            title="Hire",
            primary_button_link="javascript:alert(1)",
        )
        with self.assertRaises(ValidationError) as error:
            hero.full_clean()
        self.assertIn("primary_button_link", error.exception.message_dict)


class ContentTests(TestCase):
    def test_active_hides_items_and_keeps_order(self):
        Stat.objects.create(value="2", label="Second", display_order=2)
        Stat.objects.create(value="1", label="First", display_order=1)
        Stat.objects.create(value="0", label="Hidden", is_active=False)
        labels = [stat.label for stat in Stat.objects.active()]
        self.assertEqual(labels, ["First", "Second"])

    def test_new_enquiry_has_status_new(self):
        enquiry = Enquiry.objects.create(
            name="Ravi", email="ravi@example.com", message="Hello"
        )
        self.assertEqual(enquiry.status, Enquiry.Status.NEW)


class FaviconTests(TestCase):
    def test_every_kind_of_page_has_the_icon(self):
        for page in ["/login/", "/signup/student/", "/dashboard/login/"]:
            with self.subTest(page=page):
                self.assertContains(self.client.get(page), "backend/images/favicon.ico")
        icon = self.client.get("/favicon.ico")
        self.assertEqual(icon.url, "/static/backend/images/favicon.ico")
