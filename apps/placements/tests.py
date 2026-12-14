from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import ClientProfile, StudentProfile

from .models import Application, Interview, JobOpening, Placement

User = get_user_model()


class PlacementsTestCase(TestCase):
    def setUp(self):
        self.company = self.make_company("hr@example.com", "approved")
        self.job = self.make_job(status="open")
        self.job.save()
        user = User.objects.create_user("ravi@example.com", "Strong-pass-123")
        self.student = StudentProfile.objects.create(user=user)

    def make_company(self, email, approval_status):
        user = User.objects.create_user(
            email, "Strong-pass-123", role=User.Role.CLIENT
        )
        return ClientProfile.objects.create(
            user=user, company_name=email, approval_status=approval_status
        )

    def make_job(self, **extra):
        data = {
            "client": self.company,
            "title": "Python Developer",
            "description": "Build websites",
        }
        return JobOpening(**{**data, **extra})

    def apply(self, **extra):
        return Application.objects.create(job=self.job, student=self.student, **extra)


class JobOpeningTests(PlacementsTestCase):
    def test_pending_company_can_save_draft_but_not_open_job(self):
        pending = self.make_company("new@example.com", "pending")
        self.make_job(client=pending, status="draft").full_clean()
        with self.assertRaises(ValidationError) as error:
            self.make_job(client=pending, status="open").full_clean()
        self.assertIn("status", error.exception.message_dict)

    def test_open_list_and_is_open_follow_the_same_rule(self):
        today = timezone.localdate()
        rejected = self.make_company("bad@example.com", "rejected")
        cases = [
            ({"status": "open"}, True),
            ({"status": "open", "last_date": today}, True),
            ({"status": "open", "last_date": today - timedelta(days=1)}, False),
            ({"status": "draft"}, False),
            ({"status": "open", "client": rejected}, False),
        ]
        for values, expected in cases:
            with self.subTest(values=values):
                job = self.make_job(**values)
                job.save()
                self.assertEqual(job.is_open, expected)
                in_list = JobOpening.objects.open().filter(pk=job.pk).exists()
                self.assertEqual(in_list, expected)

    def test_same_title_gets_different_slugs(self):
        second = self.make_job()
        second.save()
        self.assertNotEqual(self.job.slug, second.slug)


class ApplicationTests(PlacementsTestCase):
    def test_student_cannot_apply_twice(self):
        self.apply()
        with self.assertRaises(ValidationError):
            Application(job=self.job, student=self.student).full_clean()

    def test_student_cannot_apply_for_closed_job(self):
        self.job.status = "closed"
        with self.assertRaises(ValidationError) as error:
            Application(job=self.job, student=self.student).full_clean()
        self.assertIn("job", error.exception.message_dict)

    def test_company_sees_candidate_only_after_shortlist(self):
        application = self.apply()
        self.assertFalse(Application.objects.visible_to_client().exists())
        application.status = "shortlisted"
        application.save()
        self.assertTrue(Application.objects.visible_to_client().exists())


class InterviewAndPlacementTests(PlacementsTestCase):
    def test_result_needs_completed_interview(self):
        interview = Interview(
            application=self.apply(), scheduled_at=timezone.now(), result="passed"
        )
        with self.assertRaises(ValidationError):
            interview.full_clean()
        interview.status = "completed"
        interview.full_clean()

    def test_only_selected_candidate_can_be_placed(self):
        application = self.apply()
        placement = Placement(application=application)
        with self.assertRaises(ValidationError):
            placement.full_clean()
        application.status = "selected"
        placement.full_clean()

    def test_joined_needs_a_correct_joining_date(self):
        application = self.apply(status="selected")
        offer = date(2027, 1, 10)
        for joining in [None, date(2027, 1, 1)]:
            with self.subTest(joining=joining):
                with self.assertRaises(ValidationError):
                    Placement(
                        application=application,
                        offer_date=offer,
                        joining_date=joining,
                        status="joined",
                    ).full_clean()
        Placement(
            application=application,
            offer_date=offer,
            joining_date=date(2027, 2, 1),
            status="joined",
        ).full_clean()
