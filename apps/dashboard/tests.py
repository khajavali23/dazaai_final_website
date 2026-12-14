from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import ClientProfile, StudentProfile
from apps.payments.models import Payment
from apps.training.models import Batch, Course, CourseCategory, Enrollment

User = get_user_model()
PASSWORD = "Strong-pass-123"
HOME = reverse("dashboard:home")
LOGIN = reverse("dashboard:login")


class DashboardAccessTests(TestCase):
    def login(self, email):
        return self.client.post(LOGIN, {"username": email, "password": PASSWORD})

    def test_visitor_goes_to_login_page(self):
        self.assertRedirects(self.client.get(HOME), f"{LOGIN}?next={HOME}")

    def test_admin_can_log_in_and_log_out(self):
        User.objects.create_superuser("boss@example.com", PASSWORD)
        self.assertRedirects(self.login("boss@example.com"), HOME)
        self.assertRedirects(self.client.get(LOGIN), HOME)
        self.assertRedirects(self.client.post(reverse("dashboard:logout")), LOGIN)
        self.assertEqual(self.client.get(HOME).status_code, 302)

    def test_other_roles_cannot_enter(self):
        for role in ["student", "client", "trainer"]:
            with self.subTest(role=role):
                user = User.objects.create_user(f"{role}@x.com", PASSWORD, role=role)
                self.assertEqual(self.login(user.email).status_code, 200)
                self.assertNotIn("_auth_user_id", self.client.session)
                self.client.force_login(user)
                self.assertEqual(self.client.get(HOME).status_code, 403)
                self.client.logout()


class DashboardHomeTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser("b@x.com", PASSWORD))

    def test_empty_dashboard_opens(self):
        self.assertContains(self.client.get(HOME), "No payments yet")

    def test_money_and_tasks_are_correct(self):
        hr = User.objects.create_user("hr@x.com", PASSWORD, role="client")
        ClientProfile.objects.create(user=hr, company_name="ABC Ltd")
        batch = Batch.objects.create(
            course=Course.objects.create(
                category=CourseCategory.objects.create(name="Programming"),
                name="Python",
                duration="6 months",
                fee=40000,
            ),
            name="Morning",
            mode="online",
            start_date=date(2027, 1, 4),
            start_time=time(9, 0),
            end_time=time(11, 0),
            days="Monday to Friday",
        )

        def enrol(email, **extra):
            user = User.objects.create_user(email, PASSWORD)
            student = StudentProfile.objects.create(user=user)
            return Enrollment.objects.create(student=student, batch=batch, **extra)

        ravi = enrol("ravi@x.com", discount=5000)
        enrol("gone@x.com", status="cancelled")
        long_ago = timezone.now() - timedelta(days=40)
        for amount, status, paid_at in [
            (10000, "paid", None),
            (4000, "paid", long_ago),
            (7000, "pending", None),
        ]:
            Payment.objects.create(
                enrollment=ravi,
                amount=amount,
                method="cash",
                status=status,
                paid_at=paid_at,
            )

        page = self.client.get(HOME)
        self.assertEqual(page.context["money"]["this_month"], 10000)
        self.assertEqual(page.context["money"]["fees_left"], 21000)
        tasks = {task["label"]: task for task in page.context["tasks"]}
        self.assertEqual(tasks["Companies to approve"]["count"], 1)
        for task in tasks.values():
            with self.subTest(task=task["label"]):
                self.assertEqual(self.client.get(task["url"]).status_code, 200)
