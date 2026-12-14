"""Tests for the header and the website pages."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.staffing.models import StaffingService
from apps.training.models import Course, CourseCategory

from .models import MenuItem, SiteSettings


class HeaderTests(TestCase):
    def open(self, page="home"):
        return self.client.get(reverse(f"core:{page}"))

    def menu(self, page="home"):
        return {item["page"]: item for item in self.open(page).context["main_menu"]}

    def test_every_page_opens_and_is_marked_in_the_menu(self):
        self.assertEqual(MenuItem.objects.count(), 7)
        for page in MenuItem.Page.values:
            with self.subTest(page=page):
                self.assertEqual(self.open(page).status_code, 200)
                current = [key for key, item in self.menu(page).items() if item["is_current"]]
                self.assertEqual(current, [page])

    def test_menu_text_comes_from_the_database(self):
        MenuItem.objects.filter(page="staffing").update(label="Hire People")
        MenuItem.objects.filter(page="about").update(is_active=False)
        site = SiteSettings.load()
        site.site_name, site.login_text, site.start_text = "<b>Brand", "Enter", "Join us"
        site.save()
        page = self.open()
        for text in ("Hire People", "&lt;b&gt;Brand", "Enter", "Join us"):
            self.assertContains(page, text)
        self.assertNotIn("about", self.menu())

    def test_dropdown_shows_only_active_items(self):
        StaffingService.objects.create(name="Bulk Hiring", short_description="Many")
        StaffingService.objects.create(name="Old Service", is_active=False)
        shown = CourseCategory.objects.create(name="Data")
        hidden = CourseCategory.objects.create(name="Secret", is_active=False)
        for name, category, active in [
            ("Python", shown, True), ("Draft", shown, False), ("Spy", hidden, True)
        ]:
            Course.objects.create(
                name=name, category=category, duration="1 month", fee=1, is_active=active
            )
        menu = self.menu()
        names = [link["name"] for link in menu["staffing"]["groups"][0]["links"]]
        self.assertEqual(names, ["Bulk Hiring"])
        group = menu["training"]["groups"]
        self.assertEqual([item["title"] for item in group], ["Data"])
        self.assertEqual(group[0]["links"][0]["url"], "/training/#python")
        self.assertEqual(menu["services"]["groups"], [])
        self.assertContains(self.open("training"), 'id="python"')

    def test_home_shows_the_departments_from_the_database(self):
        StaffingService.objects.create(name="Bulk Hiring", short_description="Many")
        MenuItem.objects.filter(page="staffing").update(label="Hire", button_text="Find staff")
        MenuItem.objects.filter(page="training").update(is_active=False)
        page = self.open()
        self.assertEqual(
            [item["page"] for item in page.context["departments"]], ["staffing", "services"]
        )
        for text in ("Hire</h2>", "Find staff", "/staffing/#bulk-hiring", "1 / 2", "2 / 2"):
            self.assertContains(page, text)
        self.assertNotContains(page, "department-training")

    def test_home_opens_without_departments(self):
        MenuItem.objects.update(is_active=False)
        page = self.open()
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, 'id="departments"')

    def test_login_buttons_and_user_menu(self):
        self.assertContains(self.open(), reverse("accounts:signup"))
        for role, text in [("student", "Student dashboard"), ("client", "Client dashboard"),
                           ("trainer", "Trainer dashboard"), ("admin", "Admin dashboard")]:
            user = get_user_model().objects.create_user(
                f"{role}@x.com", first_name="Ravi", role=role
            )
            self.client.force_login(user)
            page = self.open()
            self.assertContains(page, text)
            self.assertContains(page, "Ravi")
            self.assertNotContains(page, reverse("accounts:signup"))
            self.assertEqual(self.client.get(reverse("accounts:signup")).status_code, 302)

    def test_dashboard_pages_do_not_load_the_website_menu(self):
        with self.assertNumQueries(0):
            self.client.get(reverse("accounts:login"))

    def test_choose_account_page(self):
        page = self.client.get(reverse("accounts:signup"))
        self.assertContains(page, reverse("accounts:student_signup"))
        self.assertContains(page, reverse("accounts:client_signup"))
