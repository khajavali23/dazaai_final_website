from datetime import date, time

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import StudentProfile
from apps.training.models import Batch, Course, CourseCategory, Enrollment

from .models import Payment

User = get_user_model()


class PaymentAdminTests(TestCase):
    def setUp(self):
        self.boss = User.objects.create_superuser("boss@example.com", "Strong-pass-123")
        self.client.force_login(self.boss)
        student = User.objects.create_user("ravi@example.com", "Strong-pass-123")
        course = Course.objects.create(
            category=CourseCategory.objects.create(name="Programming"),
            name="Python",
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
        self.enrollment = Enrollment.objects.create(
            student=StudentProfile.objects.create(user=student), batch=batch
        )
        self.add_url = reverse("admin:payments_payment_add")

    def form_data(self, **extra):
        data = {
            "enrollment": self.enrollment.pk,
            "quote_request": "",
            "amount": "10000",
            "method": "cash",
            "reference_number": "",
            "status": "paid",
            "paid_at_0": "",
            "paid_at_1": "",
            "note": "",
        }
        return {**data, **extra}

    def change_url(self, payment):
        return reverse("admin:payments_payment_change", args=[payment.pk])

    def test_cash_payment_is_recorded_with_receipt_and_admin_name(self):
        self.client.post(self.add_url, self.form_data())
        payment = Payment.objects.get()
        self.assertEqual(payment.recorded_by, self.boss)
        self.assertTrue(payment.receipt_number)
        self.assertEqual(self.enrollment.balance, 30000)

    def test_wrong_payments_are_rejected(self):
        wrong = [
            {"amount": "40001"},
            {"method": "razorpay"},
            {"method": "upi"},
            {"status": "refunded"},
            {"enrollment": ""},
        ]
        for values in wrong:
            with self.subTest(values=values):
                page = self.client.post(self.add_url, self.form_data(**values))
                self.assertEqual(page.status_code, 200)
                self.assertFalse(Payment.objects.exists())

    def test_paid_amount_is_locked_but_refund_works(self):
        self.client.post(self.add_url, self.form_data())
        payment = Payment.objects.get()
        self.client.post(
            self.change_url(payment), {"amount": "1", "status": "pending", "note": ""}
        )
        payment.refresh_from_db()
        self.assertEqual((payment.amount, payment.status), (10000, "paid"))

        self.client.post(self.change_url(payment), {"status": "refunded", "note": ""})
        payment.refresh_from_db()
        self.assertEqual((payment.amount, payment.status), (10000, "refunded"))
        self.assertEqual(self.client.get(self.change_url(payment)).status_code, 200)

    def test_note_can_change_after_a_late_discount(self):
        self.client.post(self.add_url, self.form_data(amount="40000"))
        payment = Payment.objects.get()
        self.enrollment.discount = 5000
        self.enrollment.save()
        page = self.client.post(
            self.change_url(payment), {"status": "paid", "note": "Return 5000"}
        )
        self.assertEqual(page.status_code, 302)
        payment.refresh_from_db()
        self.assertEqual(payment.note, "Return 5000")

    def test_pending_cheque_can_be_marked_paid(self):
        data = self.form_data(method="cheque", reference_number="001", status="pending")
        self.client.post(self.add_url, data)
        payment = Payment.objects.get()
        self.assertEqual(self.enrollment.balance, 40000)
        self.client.post(self.change_url(payment), {**data, "status": "paid"})
        self.assertEqual(self.enrollment.balance, 30000)

    def test_online_payment_is_only_for_viewing(self):
        payment = Payment.objects.create(
            enrollment=self.enrollment, amount=500, method="razorpay"
        )
        self.client.post(
            self.change_url(payment), {"status": "paid", "amount": "9", "note": "Hi"}
        )
        payment.refresh_from_db()
        self.assertEqual((payment.amount, payment.status), (500, "pending"))

    def test_payment_cannot_be_deleted(self):
        payment = Payment.objects.create(
            enrollment=self.enrollment, amount=500, method="cash"
        )
        url = reverse("admin:payments_payment_delete", args=[payment.pk])
        self.assertEqual(self.client.post(url, {"post": "yes"}).status_code, 403)
