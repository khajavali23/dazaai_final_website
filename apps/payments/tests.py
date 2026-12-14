from datetime import date, time
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.accounts.models import StudentProfile
from apps.services.models import DigitalService, QuoteRequest, ServiceCategory
from apps.training.models import Batch, Course, CourseCategory, Enrollment

from .models import Payment

User = get_user_model()


class PaymentTests(TestCase):
    def setUp(self):
        user = User.objects.create_user("ravi@example.com", "Strong-pass-123")
        course = Course.objects.create(
            category=CourseCategory.objects.create(name="Programming"),
            name="Python Full Stack",
            duration="6 months",
            fee=40000,
        )
        batch = Batch.objects.create(
            course=course,
            name="Morning",
            mode="online",
            start_date=date(2027, 1, 4),
            start_time=time(9, 0),
            end_time=time(11, 0),
            days="Monday to Friday",
        )
        Enrollment.objects.create(
            student=StudentProfile.objects.create(user=user), batch=batch, discount=5000
        )
        self.enrollment = Enrollment.objects.get()
        service = DigitalService.objects.create(
            category=ServiceCategory.objects.create(name="Web"), name="Website"
        )
        self.quote = QuoteRequest.objects.create(
            service=service,
            name="Sita",
            email="sita@example.com",
            phone="9876543210",
            project_title="Shop",
            description="Online shop",
        )

    def make_payment(self, amount, **extra):
        data = {
            "enrollment": self.enrollment,
            "amount": Decimal(amount),
            "method": "cash",
            "status": "paid",
        }
        return Payment(**{**data, **extra})

    def test_part_payments_reduce_the_balance(self):
        self.assertEqual(self.enrollment.balance, 35000)
        self.make_payment(10000).save()
        self.make_payment(5000).save()
        self.assertEqual(self.enrollment.paid_amount, 15000)
        self.assertEqual(self.enrollment.balance, 20000)
        self.assertFalse(self.enrollment.is_fully_paid)
        self.make_payment(20000).save()
        self.assertTrue(self.enrollment.is_fully_paid)

    def test_only_paid_money_is_counted(self):
        for status in ["pending", "failed", "refunded"]:
            self.make_payment(1000, status=status).save()
        self.assertEqual(self.enrollment.balance, 35000)

    def test_cannot_pay_more_than_balance(self):
        saved = self.make_payment(30000)
        saved.save()
        with self.assertRaises(ValidationError) as error:
            self.make_payment(5001).full_clean()
        self.assertIn("amount", error.exception.message_dict)
        self.make_payment(5000).full_clean()
        saved.full_clean()  # a saved payment can still be edited

    def test_receipt_number_comes_only_after_payment(self):
        payment = self.make_payment(1000, method="cheque", status="pending")
        payment.save()
        self.assertIsNone(payment.receipt_number)

        payment.status = "paid"
        payment.save(update_fields=["status"])
        payment.refresh_from_db()
        self.assertIsNotNone(payment.paid_at)
        self.assertTrue(payment.receipt_number.startswith("DZ-"))

        first_number = payment.receipt_number
        payment.save()
        payment.refresh_from_db()
        self.assertEqual(payment.receipt_number, first_number)

    def test_upi_bank_and_cheque_need_reference_number(self):
        for method in ["upi", "bank", "cheque"]:
            with self.subTest(method=method):
                with self.assertRaises(ValidationError) as error:
                    self.make_payment(1000, method=method).full_clean()
                self.assertIn("reference_number", error.exception.message_dict)
                self.make_payment(
                    1000, method=method, reference_number="123"
                ).full_clean()

    def test_online_payment_is_not_paid_without_razorpay_id(self):
        with self.assertRaises(ValidationError):
            self.make_payment(1000, method="razorpay").full_clean()
        self.make_payment(
            1000, method="razorpay", razorpay_payment_id="pay_1"
        ).full_clean()

    def test_payment_is_for_exactly_one_thing(self):
        with self.assertRaises(ValidationError):
            self.make_payment(1000, enrollment=None).full_clean()
        self.quote.quoted_amount = 25000
        with self.assertRaises(ValidationError):
            self.make_payment(1000, quote_request=self.quote).full_clean()

    def test_quote_needs_a_price_before_payment(self):
        payment = self.make_payment(1000, enrollment=None, quote_request=self.quote)
        with self.assertRaises(ValidationError):
            payment.full_clean()
        self.quote.quoted_amount = Decimal("25000")
        payment.full_clean()
        payment.save()
        self.assertEqual(self.quote.balance, 24000)
