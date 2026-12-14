from datetime import date, time
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.accounts.models import StudentProfile

from .models import Batch, ClassMode, Course, CourseCategory, Enrollment

User = get_user_model()


class TrainingTestCase(TestCase):
    def setUp(self):
        category = CourseCategory.objects.create(name="Programming")
        self.course = Course.objects.create(
            category=category, name="Python Full Stack", duration="6 months", fee=40000
        )
        self.batch = self.make_batch(name="Morning")
        self.batch.save()

    def make_batch(self, **extra):
        data = {
            "course": self.course,
            "name": "Evening",
            "mode": ClassMode.ONLINE,
            "start_date": date(2027, 1, 4),
            "start_time": time(9, 0),
            "end_time": time(11, 0),
            "days": "Monday to Friday",
        }
        return Batch(**{**data, **extra})

    def make_student(self, email):
        user = User.objects.create_user(email, "Strong-pass-123")
        return StudentProfile.objects.create(user=user)


class BatchTests(TrainingTestCase):
    def test_batch_uses_course_fee_unless_it_has_its_own(self):
        self.assertEqual(self.batch.current_fee, 40000)
        self.assertEqual(self.make_batch(fee=35000).current_fee, 35000)
        self.assertEqual(self.make_batch(fee=0).current_fee, 0)

    def test_wrong_batches_are_rejected(self):
        wrong = [
            {"end_date": date(2026, 1, 1)},
            {"end_time": time(8, 0)},
            {"capacity": 0},
            {"fee": -1},
            {"name": "Morning"},
        ]
        for values in wrong:
            with self.subTest(values=values):
                with self.assertRaises(ValidationError):
                    self.make_batch(**values).full_clean()

    def test_batch_mode_must_match_course(self):
        self.course.mode = Course.Mode.CLASSROOM
        with self.assertRaises(ValidationError) as error:
            self.make_batch(mode=ClassMode.ONLINE).full_clean()
        self.assertIn("mode", error.exception.message_dict)
        self.make_batch(mode=ClassMode.CLASSROOM).full_clean()


class EnrollmentTests(TrainingTestCase):
    def setUp(self):
        super().setUp()
        self.student = self.make_student("ravi@example.com")

    def test_fee_is_copied_and_does_not_change_later(self):
        enrollment = Enrollment.objects.create(
            student=self.student, batch=self.batch, discount=5000
        )
        self.course.fee = 50000
        self.course.save()
        enrollment = Enrollment.objects.get(pk=enrollment.pk)
        self.assertEqual(enrollment.fee, Decimal("40000"))
        self.assertEqual(enrollment.total_fee, Decimal("35000"))

    def test_discount_cannot_be_more_than_fee(self):
        with self.assertRaises(ValidationError):
            Enrollment(
                student=self.student, batch=self.batch, discount=40001
            ).full_clean()

    def test_student_cannot_join_same_batch_twice(self):
        first = Enrollment.objects.create(student=self.student, batch=self.batch)
        again = Enrollment(student=self.student, batch=self.batch)
        with self.assertRaises(ValidationError):
            again.full_clean()

        first.status = Enrollment.Status.CANCELLED
        first.save()
        again.full_clean()

    def test_full_batch_is_rejected_until_a_seat_is_free(self):
        self.batch.capacity = 1
        self.batch.save()
        first = Enrollment.objects.create(student=self.student, batch=self.batch)
        self.assertTrue(self.batch.is_full)
        first.full_clean()  # the student inside can still be edited

        second = Enrollment(student=self.make_student("sita@example.com"), batch=self.batch)
        with self.assertRaises(ValidationError) as error:
            second.full_clean()
        self.assertIn("batch", error.exception.message_dict)

        first.status = Enrollment.Status.CANCELLED
        first.save()
        second.full_clean()
