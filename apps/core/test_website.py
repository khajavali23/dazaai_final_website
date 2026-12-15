"""Tests for the header and the website pages."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.staffing.models import StaffingService
from apps.training.models import Course, CourseCategory

from .models import Enquiry, MenuItem, SiteSettings, Subscriber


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


class FooterTests(TestCase):
    def join(self, email="Ravi@X.com", **extra):
        return self.client.post(reverse("core:newsletter"), {"email": email, **extra})

    def test_footer_text_comes_from_the_database(self):
        self.assertContains(self.client.get("/"), "Let&#x27;s build something together")
        page = self.client.get("/about/").content.decode()
        for text in ("tel:", "wa.me", "instagram", "/privacy/", "/terms/"):
            self.assertNotIn(text, page)
        site = SiteSettings.load()
        site.footer_title, site.newsletter_title = "Talk to us", ""
        site.phone, site.whatsapp_number = "+919876543210", "9876543210"
        site.instagram_url, site.privacy_text = "https://insta.example/x", "Our <b>rules"
        site.save()
        MenuItem.objects.filter(page="staffing").update(footer_button_text="Find staff")
        page = self.client.get("/about/")
        for text in ("Talk to us", "tel:+919876543210", "+91 98765 43210", "https://wa.me/919876543210",
                     "https://insta.example/x", "/privacy/", "Find staff"):
            self.assertContains(page, text)
        self.assertNotContains(page, 'id="newsletter"')
        self.assertNotContains(page, "/terms/")
        self.assertContains(self.client.get("/privacy/"), "Our &lt;b&gt;rules")
        self.assertEqual(self.client.get("/terms/").status_code, 404)

    def test_newsletter_saves_each_email_once(self):
        self.assertRedirects(self.join(next="/about/"), "/about/")
        self.assertRedirects(self.join("ravi@x.com", next="https://bad.example/"), "/")
        self.assertEqual([row.email for row in Subscriber.objects.all()], ["ravi@x.com"])

    def test_newsletter_answers_in_the_page(self):
        for email, status, ok in [("sita@x.com", 200, True), ("wrong", 400, False), ("", 400, False)]:
            with self.subTest(email=email):
                answer = self.client.post(
                    reverse("core:newsletter"), {"email": email},
                    headers={"accept": "application/json"},
                )
                self.assertEqual(answer.status_code, status)
                self.assertEqual(answer.json()["ok"], ok)
                self.assertTrue(answer.json()["text"])
        self.assertEqual(Subscriber.objects.count(), 1)

    def test_spam_programs_are_not_saved(self):
        self.join(website="spam")
        self.assertFalse(Subscriber.objects.exists())
        self.assertEqual(self.client.get(reverse("core:newsletter")).status_code, 405)


class ContactTests(TestCase):
    letter = {"name": "Sita", "division": "training", "message": "Hello", "email": "sita@x.com", "phone": ""}

    def send(self, json=True, **changes):
        headers = {"accept": "application/json"} if json else {}
        return self.client.post(reverse("core:contact"), {**self.letter, **changes}, headers=headers)

    def test_letter_is_saved_for_the_admin(self):
        answer = self.send(phone="9876543210", status="closed", admin_note="x")
        self.assertEqual((answer.status_code, answer.json()["ok"]), (200, True))
        saved = Enquiry.objects.get()
        self.assertEqual(
            (saved.name, saved.division, saved.message, saved.status, saved.admin_note),
            ("Sita", "training", "Hello", "new", ""),
        )

    def test_works_without_javascript(self):
        self.assertContains(self.client.post(reverse("core:contact"), self.letter, follow=True), "Thank you")
        page = self.send(json=False, email="wrong")
        self.assertContains(page, "Please write a correct email", status_code=400)

    def test_wrong_letters_are_not_saved(self):
        for field, value in [("name", ""), ("message", " "), ("email", "wrong"), ("phone", "12"), ("division", "x")]:
            with self.subTest(field=field):
                answer = self.send(**{field: value})
                self.assertEqual(answer.status_code, 400)
                self.assertEqual(list(answer.json()["errors"]), [field])
        self.assertFalse(Enquiry.objects.exists())

    def test_double_click_and_spam(self):
        self.send()
        self.send()
        self.send(website="spam", message="Buy")
        self.assertEqual(Enquiry.objects.count(), 1)

    def test_map_follows_the_address(self):
        self.assertNotContains(self.client.get("/contact/"), 'id="where"')
        site = SiteSettings.load()
        site.address = "Road 1,\nHyderabad"
        site.save()
        page = self.client.get("/contact/")
        self.assertContains(page, "q=Road+1%2C+Hyderabad")
        self.assertContains(page, "google.com/maps/search/")
        site.map_url = "https://maps.example/ours"
        site.save()
        self.assertContains(self.client.get("/contact/"), "https://maps.example/ours")
