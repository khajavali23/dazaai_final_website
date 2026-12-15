from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.core.models import HeroSection, MenuItem, ProcessStep

from .models import DigitalService, ServiceCategory


class ServicesPageTests(TestCase):
    """The public Services page: the Living Screen."""

    def setUp(self):
        self.web = ServiceCategory.objects.create(name="Web Development")

    def make_service(self, name, category=None, **extra):
        return DigitalService.objects.create(
            name=name, category=category or self.web, **extra
        )

    def test_page_shows_active_services_and_steps(self):
        self.make_service("Business Website", short_description="For your company")
        self.make_service("Old Service", is_active=False)
        hidden = ServiceCategory.objects.create(name="Hidden", is_active=False)
        self.make_service("Secret Service", category=hidden)
        HeroSection.objects.create(division="services", title="We build it")
        ProcessStep.objects.create(division="services", title="Request it")
        ProcessStep.objects.create(division="staffing", title="Source people")
        MenuItem.objects.update_or_create(
            page="services", defaults={"label": "Services", "button_text": "Start now"}
        )
        page = self.client.get("/services/")
        self.assertTemplateUsed(page, "frontend/services.html")
        for text in ("Business Website", "For your company", "We build it", "Request it",
                     "Start now", 'id="business-website"', reverse("accounts:client_signup")):
            self.assertContains(page, text)
        for text in ("Old Service", "Secret Service", "Source people"):
            self.assertNotContains(page, text)

    def test_price_shows_only_when_admin_added_it(self):
        service = self.make_service("Business Website")
        self.assertNotContains(self.client.get("/services/"), "₹")
        service.starting_price = Decimal("25000")
        service.save()
        self.assertContains(self.client.get("/services/"), "₹25,000")

    def test_each_service_gets_the_right_screen(self):
        apps = ServiceCategory.objects.create(name="App Development")
        videos = ServiceCategory.objects.create(name="Video Creation")
        for name, category, screen in (
            ("Business Website", self.web, "website"),
            ("E-commerce Website", self.web, "shop"),
            ("Booking System", apps, "phone"),
            ("Company Story", videos, "film"),
            ("WhatsApp Setup", self.web, "website"),
        ):
            with self.subTest(name):
                self.assertEqual(self.make_service(name, category).screen, screen)

    def test_page_opens_without_content(self):
        self.assertEqual(self.client.get("/services/").status_code, 200)
