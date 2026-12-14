"""Tests for online payment. They never call the real Razorpay."""
import hashlib
import hmac
import json
from decimal import Decimal
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse

from apps.accounts.test_portal import PortalCase
from apps.services.models import QuoteRequest
from apps.training.models import Enrollment

from . import gateway
from .models import Payment

KEYS = {
    "RAZORPAY_KEY_ID": "rzp_test_abc",
    "RAZORPAY_KEY_SECRET": "key-secret",
    "RAZORPAY_WEBHOOK_SECRET": "hook-secret",
}


def sign(text, secret):
    return hmac.new(secret.encode(), text.encode(), hashlib.sha256).hexdigest()


class FakeRazorpay:
    """Answers like api.razorpay.com."""

    def __init__(self):
        self.orders = {}
        self.payments = {}
        self.is_down = False

    def request(self, client, method, path, **options):
        assert options["timeout"], "Every request needs a time limit"
        if self.is_down:
            raise gateway.ServerError("down")
        data = json.loads(options["data"]) if "data" in options else {}
        if method == "post" and path.endswith("/orders"):
            order_id = f"order_{len(self.orders) + 1}"
            self.orders[order_id] = data
            return {"id": order_id}
        if path.endswith("/capture"):
            item = self.payments[path.split("/")[-2]]
            item["status"] = "captured"
            return item
        order_id = path.split("/")[-2]
        items = [p for p in self.payments.values() if p["order_id"] == order_id]
        return {"items": items}

    def pay(self, order_id, **values):
        payment_id = f"pay_{len(self.payments) + 1}"
        self.payments[payment_id] = {
            "id": payment_id, "order_id": order_id, "status": "captured",
            "amount": self.orders[order_id]["amount"], "currency": "INR",
            "amount_refunded": 0, "created_at": 1797000000, **values,
        }
        return self.payments[payment_id]


@override_settings(**KEYS)
class OnlineCase(PortalCase):
    def setUp(self):
        self.razorpay = FakeRazorpay()
        patch = mock.patch(
            "razorpay.Client.request",
            lambda client, method, path, **options: self.razorpay.request(
                client, method, path, **options
            ),
        )
        patch.start()
        self.addCleanup(patch.stop)
        self.item = Enrollment.objects.create(student=self.student, batch=self.batch)
        self.login(self.student)

    def start(self, amount="10000"):
        self.send("payments:pay_course", self.item.pk, data={"amount": amount})
        return Payment.objects.order_by("-pk").first()

    def finish(self, payment, payment_id, signature=None):
        if signature is None:
            signature = sign(f"{payment.razorpay_order_id}|{payment_id}", "key-secret")
        data = {"razorpay_payment_id": payment_id, "razorpay_signature": signature}
        page = self.send("payments:checkout_done", payment.pk, data=data)
        payment.refresh_from_db()
        return page

    def hook(self, entity, event="payment.captured", secret="hook-secret"):
        body = json.dumps({"event": event, "payload": {"payment": {"entity": entity}}})
        return self.client.post(
            reverse("payments:webhook"), body, content_type="application/json",
            headers={"X-Razorpay-Signature": sign(body, secret)},
        )


class PayTests(OnlineCase):
    def test_pay_a_part(self):
        self.assertContains(
            self.open("training:student_enrollment", self.item.pk), "Pay online"
        )
        payment = self.start("10000.50")
        order = self.razorpay.orders[payment.razorpay_order_id]
        self.assertEqual((order["amount"], order["currency"]), (1000050, "INR"))
        page = self.open("payments:checkout", payment.pk)
        self.assertContains(page, "Test mode")
        self.assertNotContains(page, "key-secret")
        self.assertEqual(
            page["Cross-Origin-Opener-Policy"], "same-origin-allow-popups"
        )

        result = self.razorpay.pay(payment.razorpay_order_id)
        page = self.finish(payment, result["id"])
        self.assertContains(page, "Thank you!")
        self.assertContains(page, payment.receipt_number)
        self.assertEqual(payment.status, "paid")
        self.assertEqual(self.item.balance, Decimal("19999.50"))

    def test_amount_must_fit_the_balance(self):
        for amount in ["0", "-5", "30000.01", "abc", "", "NaN", "1.001"]:
            with self.subTest(amount=amount):
                self.assertIsNone(self.start(amount))
        self.assertEqual(self.razorpay.orders, {})

    def test_wrong_signature_is_not_paid(self):
        payment = self.start()
        self.razorpay.pay(payment.razorpay_order_id)
        for signature in ["", "wrong", "₹"]:
            self.finish(payment, "pay_1", signature)
            self.assertEqual(payment.status, "pending")

    def test_result_of_a_cheap_order_cannot_pay_another_order(self):
        cheap = self.start("1")
        big = self.start("20000")
        self.razorpay.pay(cheap.razorpay_order_id)
        good = sign(f"{cheap.razorpay_order_id}|pay_1", "key-secret")
        self.finish(big, "pay_1", good)
        self.assertEqual(big.status, "pending")

    def test_good_signature_without_money_is_not_paid(self):
        payment = self.start()
        self.razorpay.pay(payment.razorpay_order_id, status="failed")
        page = self.finish(payment, "pay_1")
        self.assertContains(page, "do not pay again")
        self.assertEqual(payment.status, "pending")

    def test_authorized_money_is_captured(self):
        payment = self.start()
        self.razorpay.pay(payment.razorpay_order_id, status="authorized")
        self.finish(payment, "pay_1")
        self.assertEqual(payment.status, "paid")
        self.assertEqual(self.razorpay.payments["pay_1"]["status"], "captured")

    def test_same_order_is_used_again_and_double_payment_is_stopped(self):
        first = self.start()
        self.assertEqual(self.start().pk, first.pk)
        self.assertEqual(len(self.razorpay.orders), 1)
        # The person paid, but closed the browser before we saved it.
        self.razorpay.pay(first.razorpay_order_id)
        page = self.send(
            "payments:pay_course", self.item.pk, data={"amount": "5000"}
        )
        self.assertContains(page, "We already received your payment")
        first.refresh_from_db()
        self.assertEqual(first.status, "paid")
        self.assertEqual(len(self.razorpay.orders), 1)

    def test_razorpay_is_down(self):
        self.razorpay.is_down = True
        with self.assertLogs("apps.payments.online", "ERROR"):
            page = self.send(
                "payments:pay_course", self.item.pk, data={"amount": "5000"}
            )
        self.assertContains(page, "Online payment is not working now")
        self.assertFalse(Payment.objects.exists())

    def test_other_people_cannot_use_it(self):
        payment = self.start()
        for person in (self.other_student, self.company):
            self.login(person)
            self.assertIn(
                self.open("payments:pay_course", self.item.pk).status_code, (403, 404)
            )
            for name in ("payments:checkout", "payments:checkout_done"):
                page = self.client.post(reverse(name, args=[payment.pk]))
                self.assertIn(page.status_code, (404, 405))
            self.assertEqual(self.open("payments:checkout", payment.pk).status_code, 404)

    def test_button_is_hidden_when_it_cannot_be_used(self):
        page = ("training:student_enrollment", self.item.pk)
        with override_settings(RAZORPAY_KEY_ID=""):
            self.assertNotContains(self.open(*page), "Pay online")
            self.assertEqual(
                self.open("payments:pay_course", self.item.pk).status_code, 404
            )
        Enrollment.objects.update(status="cancelled")
        self.assertNotContains(self.open(*page), "Pay online")

    def test_pay_for_a_project(self):
        quote = QuoteRequest.objects.create(
            client=self.company, service=self.web, name="A", email="a@x.com",
            phone="9876543210", project_title="Shop", description="B",
            status="quoted", quoted_amount=5000,
        )
        self.login(self.company)
        self.assertEqual(self.open("payments:pay_quote", quote.pk).status_code, 404)
        QuoteRequest.objects.update(status="accepted")
        self.send("payments:pay_quote", quote.pk, data={"amount": "5000"})
        payment = Payment.objects.get()
        self.razorpay.pay(payment.razorpay_order_id)
        self.finish(payment, "pay_1")
        self.assertTrue(quote.is_fully_paid)


class WebhookTests(OnlineCase):
    def test_webhook_saves_the_payment_once(self):
        payment = self.start()
        result = self.razorpay.pay(payment.razorpay_order_id)
        self.client.logout()
        for _ in range(2):
            self.assertEqual(self.hook(result).status_code, 200)
        payment.refresh_from_db()
        self.assertEqual(payment.status, "paid")
        self.assertEqual(self.item.paid_amount, 10000)

    def test_stranger_cannot_call_the_webhook(self):
        payment = self.start()
        result = self.razorpay.pay(payment.razorpay_order_id)
        self.assertEqual(self.hook(result, secret="bad").status_code, 400)
        with override_settings(RAZORPAY_WEBHOOK_SECRET=""):
            self.assertEqual(self.hook(result, secret="").status_code, 400)
        payment.refresh_from_db()
        self.assertEqual(payment.status, "pending")

    def test_failed_try_then_good_try(self):
        payment = self.start()
        bad = self.razorpay.pay(payment.razorpay_order_id, status="failed")
        self.hook(bad, "payment.failed")
        self.hook(self.razorpay.pay(payment.razorpay_order_id))
        payment.refresh_from_db()
        self.assertEqual((payment.status, payment.razorpay_payment_id), ("paid", "pay_2"))

    def test_too_small_amount_is_not_paid(self):
        payment = self.start()
        with self.assertLogs("apps.payments.online", "ERROR"):
            self.hook(self.razorpay.pay(payment.razorpay_order_id, amount=100))
        payment.refresh_from_db()
        self.assertEqual(payment.status, "pending")

    def test_refunds(self):
        payment = self.start()
        result = self.razorpay.pay(payment.razorpay_order_id)
        self.hook(result)
        for _ in range(2):
            self.hook({**result, "amount_refunded": 50000}, "refund.processed")
        payment.refresh_from_db()
        self.assertEqual(payment.status, "paid")
        self.assertEqual(payment.note.count("₹500.00"), 1)
        full = {**result, "amount_refunded": 1000000, "status": "refunded"}
        self.hook(full, "refund.processed")
        self.hook(result)  # an old message that came late
        payment.refresh_from_db()
        self.assertEqual(payment.status, "refunded")
        self.assertEqual(self.item.balance, 30000)

    def test_extra_money_is_saved_with_a_note_for_admin(self):
        payment = self.start("30000")
        Payment.objects.create(
            enrollment=self.item, amount=30000, method="cash", status="paid"
        )
        self.hook(self.razorpay.pay(payment.razorpay_order_id))
        payment.refresh_from_db()
        self.assertEqual(payment.status, "paid")
        self.assertIn("check for a refund", payment.note)

    def test_unknown_order_is_ignored(self):
        self.razorpay.orders["order_x"] = {"amount": 100}
        for order in ("order_x", None):
            result = {**self.razorpay.pay("order_x"), "order_id": order}
            self.assertEqual(self.hook(result).status_code, 200)
        self.assertFalse(Payment.objects.exists())

    def test_check_command(self):
        payment = self.start()
        self.razorpay.pay(payment.razorpay_order_id)
        out = StringIO()
        call_command("check_online_payments", stdout=out)
        self.assertIn("Now paid: 1", out.getvalue())
