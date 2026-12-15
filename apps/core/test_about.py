from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Feature, HeroSection, MenuItem, ProcessStep, Stat


class AboutPageTests(TestCase):
    """The public About page: the Story Book."""

    def test_story_comes_from_the_database(self):
        HeroSection.objects.create(division="about", title="Our story", subtitle="Join us")
        HeroSection.objects.create(division="main", title="Home title", subtitle="One team")
        Feature.objects.create(title="Free demo", description="Try it first")
        Feature.objects.create(title="Hidden reason", is_active=False)
        for number, title in enumerate(["Train", "Certify"]):
            ProcessStep.objects.create(division="main", title=title, display_order=number)
        ProcessStep.objects.create(division="staffing", title="Source people")
        page = self.client.get("/about/")
        self.assertTemplateUsed(page, "frontend/about.html")
        for text in ("Our story", "Join us", "One team", "Free demo", "Try it first", "Train",
                     'data-art="learn"', 'data-art="prize"', 'data-house="Staffing"',
                     f'href="{reverse("core:training")}"', reverse("accounts:signup")):
            self.assertContains(page, text)
        for text in ("Home title", "Hidden reason", "Source people"):
            self.assertNotContains(page, text)

    def test_numbers_show_only_when_admin_added_them(self):
        self.assertNotContains(self.client.get("/about/"), 'data-art="numbers"')
        Stat.objects.create(value="500+", label="Students placed")
        page = self.client.get("/about/")
        self.assertContains(page, 'data-value="500+"')
        self.assertContains(page, "Students placed")

    def test_page_opens_without_content(self):
        MenuItem.objects.update(is_active=False)
        page = self.client.get("/about/")
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, 'data-stop="chapter"')

    def test_button_for_a_person_who_is_logged_in(self):
        self.client.force_login(get_user_model().objects.create_user("a@x.com", role="student"))
        self.assertContains(self.client.get("/about/"), f'end-button" href="{reverse("accounts:home")}"')
