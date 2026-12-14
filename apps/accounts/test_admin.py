from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from .models import ClientProfile

User = get_user_model()
PASSWORD = "Strong-pass-123"


class UserAdminTests(TestCase):
    def setUp(self):
        self.boss = User.objects.create_superuser("boss@example.com", PASSWORD)
        self.client.force_login(self.boss)

    def test_admin_can_create_a_trainer_who_can_log_in(self):
        self.client.post(
            reverse("admin:accounts_user_add"),
            {
                "email": "Trainer@Example.com",
                "first_name": "Asha",
                "role": "trainer",
                "usable_password": "true",
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
        )
        trainer = User.objects.get(email="trainer@example.com")
        self.assertTrue(trainer.is_trainer)
        self.assertFalse(trainer.is_staff)
        self.assertTrue(trainer.check_password(PASSWORD))

    def test_user_page_shows_only_the_matching_profile(self):
        names = ["student_profile", "client_profile", "trainer_profile"]
        for role in ["student", "client", "trainer", "admin"]:
            with self.subTest(role=role):
                user = User.objects.create_user(f"{role}@x.com", PASSWORD, role=role)
                url = reverse("admin:accounts_user_change", args=[user.pk])
                html = self.client.get(url).content.decode()
                shown = [n for n in names if f"{n}-TOTAL_FORMS" in html]
                expected = [] if role == "admin" else [f"{role}_profile"]
                self.assertEqual(shown, expected)

    def test_approve_and_reject_actions(self):
        user = User.objects.create_user("hr@example.com", PASSWORD, role="client")
        company = ClientProfile.objects.create(user=user, company_name="ABC")
        for action, status in [
            ("approve_companies", "approved"),
            ("reject_companies", "rejected"),
        ]:
            self.client.post(
                reverse("admin:accounts_clientprofile_changelist"),
                {"action": action, "_selected_action": [company.pk]},
            )
            company.refresh_from_db()
            self.assertEqual(company.approval_status, status)


class StaffSafetyTests(TestCase):
    """Office staff with user permissions must not become superusers."""

    def setUp(self):
        self.boss = User.objects.create_superuser("boss@example.com", PASSWORD)
        self.staff = User.objects.create_user("staff@example.com", PASSWORD, is_staff=True)
        self.staff.user_permissions.set(
            Permission.objects.filter(content_type__app_label="accounts")
        )
        self.client.force_login(self.staff)

    def test_staff_cannot_make_themselves_superuser(self):
        page = self.client.post(
            reverse("admin:accounts_user_change", args=[self.staff.pk]),
            {
                "email": "staff@example.com",
                "first_name": "Changed",
                "is_active": "on",
                "is_superuser": "on",
                "role": "admin",
                "student_profile-TOTAL_FORMS": "0",
                "student_profile-INITIAL_FORMS": "0",
            },
        )
        self.assertEqual(page.status_code, 302)
        self.staff.refresh_from_db()
        self.assertEqual(self.staff.first_name, "Changed")
        self.assertFalse(self.staff.is_superuser)
        self.assertFalse(self.staff.is_admin)

    def test_staff_cannot_change_superuser_password(self):
        url = reverse("admin:auth_user_password_change", args=[self.boss.pk])
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_staff_cannot_create_an_admin(self):
        self.client.post(
            reverse("admin:accounts_user_add"),
            {
                "email": "new@example.com",
                "role": "admin",
                "usable_password": "true",
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
        )
        self.assertFalse(User.objects.filter(role="admin").exclude(pk=self.boss.pk).exists())
