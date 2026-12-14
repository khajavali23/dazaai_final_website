from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import ClientProfile, StudentProfile

from .models import Application, Interview, JobOpening, Placement

User = get_user_model()


class PlacementAdminTests(TestCase):
    def setUp(self):
        boss = User.objects.create_superuser("boss@example.com", "Strong-pass-123")
        self.client.force_login(boss)
        hr = User.objects.create_user("hr@example.com", "Strong-pass-123", role="client")
        self.job = JobOpening.objects.create(
            client=ClientProfile.objects.create(
                user=hr, company_name="ABC Ltd", approval_status="approved"
            ),
            title="Python Developer",
            description="Build websites",
            status="open",
        )

    def add_application(self, email, status):
        user = User.objects.create_user(email, "Strong-pass-123")
        student = StudentProfile.objects.create(user=user)
        return Application.objects.create(job=self.job, student=student, status=status)

    def test_shortlist_changes_only_new_applications(self):
        new = self.add_application("a@example.com", "applied")
        rejected = self.add_application("b@example.com", "rejected")
        self.client.post(
            reverse("admin:placements_application_changelist"),
            {"action": "shortlist", "_selected_action": [new.pk, rejected.pk]},
        )
        new.refresh_from_db()
        rejected.refresh_from_db()
        self.assertEqual(new.status, "shortlisted")
        self.assertEqual(rejected.status, "rejected")

    def test_pages_with_data_open(self):
        application = self.add_application("a@example.com", "selected")
        interview = Interview.objects.create(
            application=application, scheduled_at=timezone.now()
        )
        placement = Placement.objects.create(application=application)
        for item in [self.job, application, interview, placement]:
            name = item._meta.model_name
            with self.subTest(model=name):
                page = self.client.get(reverse(f"admin:placements_{name}_changelist"))
                self.assertContains(page, "Python Developer")
                page = self.client.get(
                    reverse(f"admin:placements_{name}_change", args=[item.pk])
                )
                self.assertEqual(page.status_code, 200)
