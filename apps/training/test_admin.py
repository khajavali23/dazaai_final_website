from datetime import date, time

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import StudentProfile
from apps.payments.models import Payment

from .models import Batch, Course, CourseCategory, Enrollment

User = get_user_model()


class TrainingAdminTests(TestCase):
    def setUp(self):
        boss = User.objects.create_superuser("boss@example.com", "Strong-pass-123")
        self.client.force_login(boss)
        self.category = CourseCategory.objects.create(name="Programming")
        self.course = Course.objects.create(
            category=self.category, name="Python", duration="6 months", fee=40000
        )
        self.batch = Batch.objects.create(
            course=self.course,
            name="Morning",
            mode="online",
            start_date=date(2027, 1, 4),
            start_time=time(9, 0),
            end_time=time(11, 0),
            days="Monday to Friday",
            capacity=10,
        )

    def add_student(self, email, **extra):
        user = User.objects.create_user(email, "Strong-pass-123")
        student = StudentProfile.objects.create(user=user)
        return Enrollment.objects.create(student=student, batch=self.batch, **extra)

    def test_course_and_syllabus_are_saved_together(self):
        self.client.post(
            reverse("admin:training_course_add"),
            {
                "name": "Cloud",
                "slug": "",
                "category": self.category.pk,
                "duration": "3 months",
                "mode": "both",
                "fee": "25000",
                "display_order": "0",
                "is_active": "on",
                "modules-TOTAL_FORMS": "1",
                "modules-INITIAL_FORMS": "0",
                "modules-0-title": "AWS Basics",
                "modules-0-topics": "EC2\nS3",
                "modules-0-display_order": "1",
                "modules-0-is_active": "on",
            },
        )
        course = Course.objects.get(slug="cloud")
        self.assertEqual(course.modules.get().title, "AWS Basics")

    def test_batch_list_does_not_count_cancelled_students(self):
        self.add_student("a@example.com")
        self.add_student("b@example.com", status="cancelled")
        page = self.client.get(reverse("admin:training_batch_changelist"))
        self.assertContains(page, "1 / 10")

    def test_enrollment_pages_show_correct_money(self):
        enrollment = self.add_student("a@example.com", discount=5000)
        for amount, status in [(10000, "paid"), (5000, "paid"), (7000, "pending")]:
            Payment.objects.create(
                enrollment=enrollment, amount=amount, method="cash", status=status
            )
        pages = [
            reverse("admin:training_enrollment_changelist"),
            reverse("admin:training_enrollment_change", args=[enrollment.pk]),
        ]
        for url in pages:
            with self.subTest(url=url):
                page = self.client.get(url)
                self.assertContains(page, "₹35,000.00")
                self.assertContains(page, "₹15,000.00")
                self.assertContains(page, "₹20,000.00")

    def test_admin_can_enrol_a_student_without_typing_the_fee(self):
        user = User.objects.create_user("c@example.com", "Strong-pass-123")
        student = StudentProfile.objects.create(user=user)
        self.client.post(
            reverse("admin:training_enrollment_add"),
            {
                "student": student.pk,
                "batch": self.batch.pk,
                "status": "active",
                "fee": "",
                "discount": "0",
            },
        )
        self.assertEqual(Enrollment.objects.get(student=student).fee, 40000)

    def test_enrollment_list_stays_fast_with_more_students(self):
        url = reverse("admin:training_enrollment_changelist")

        def count_queries():
            with CaptureQueriesContext(connection) as queries:
                self.client.get(url)
            return len(queries)

        self.add_student("a@example.com")
        count_queries()  # the first visit fills Django's caches
        before = count_queries()
        for number in range(5):
            self.add_student(f"student{number}@example.com")
        self.assertEqual(count_queries(), before)
