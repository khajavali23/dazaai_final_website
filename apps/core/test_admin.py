"""Opens every admin page of our apps, so a broken page is found early."""
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase
from django.urls import reverse

from .models import Enquiry, SiteSettings


class AdminPagesTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "boss@example.com", "Strong-pass-123"
        )
        self.client.force_login(self.user)

    def test_list_search_and_add_pages_open(self):
        request = RequestFactory().get("/")
        request.user = self.user
        for model, model_admin in admin.site._registry.items():
            if not model.__module__.startswith("apps."):
                continue
            name = f"{model._meta.app_label}_{model._meta.model_name}"
            with self.subTest(model=name):
                url = reverse(f"admin:{name}_changelist")
                page = self.client.get(url, follow=True)
                self.assertEqual(page.status_code, 200)
                if model_admin.search_fields:
                    page = self.client.get(url, {"q": "test"})
                    self.assertEqual(page.status_code, 200)
                if model_admin.has_add_permission(request):
                    page = self.client.get(reverse(f"admin:{name}_add"))
                    self.assertEqual(page.status_code, 200)

    def test_site_settings_opens_the_only_row(self):
        page = self.client.get(reverse("admin:core_sitesettings_changelist"))
        self.assertRedirects(page, reverse("admin:core_sitesettings_change", args=[1]))
        self.assertEqual(SiteSettings.objects.count(), 1)

    def test_enquiry_page_opens(self):
        enquiry = Enquiry.objects.create(
            name="Ravi", email="ravi@example.com", message="Hello"
        )
        page = self.client.get(reverse("admin:core_enquiry_change", args=[enquiry.pk]))
        self.assertContains(page, "Hello")
