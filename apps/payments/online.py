"""
The steps of an online payment.

1. start_payment   -> we make a Razorpay order and a pending Payment
2. the person pays in the Razorpay window
3. save_result     -> we mark the Payment as paid

Step 3 can run from three places: the browser, the webhook and the
check_online_payments command. It is safe to run it many times.
"""
import logging
from datetime import datetime, timedelta, timezone as dt_timezone

from django.db import transaction
from django.utils import timezone

from apps.services.models import QuoteRequest
from apps.training.models import Enrollment

from . import gateway
from .models import Payment

logger = logging.getLogger(__name__)

PAYABLE_QUOTES = [
    QuoteRequest.Status.ACCEPTED,
    QuoteRequest.Status.IN_PROGRESS,
    QuoteRequest.Status.COMPLETED,
]


def can_pay(item):
    """Can the person pay online for this enrolment or quote now?"""
    if isinstance(item, Enrollment):
        is_open = item.status != Enrollment.Status.CANCELLED
    else:
        is_open = item.status in PAYABLE_QUOTES
    return is_open and gateway.is_ready() and item.balance >= 1


def waiting_payments(days=1):
    """Online payments that were started but have no result yet."""
    return Payment.objects.filter(
        method=Payment.Method.RAZORPAY,
        status=Payment.Status.PENDING,
        razorpay_order_id__isnull=False,
        created_at__gte=timezone.now() - timedelta(days=days),
    )


def start_payment(item, amount):
    """Return a pending Payment with a Razorpay order."""
    # Use the same order again, so one person does not pay two orders by mistake.
    old = waiting_payments().filter(amount=amount, pk__in=item.payments.all()).first()
    if old:
        return old

    if isinstance(item, Enrollment):
        field, notes = "enrollment", {"enrolment": item.pk}
    else:
        field, notes = "quote_request", {"quote": item.pk}
    order_id = gateway.create_order(amount, notes)
    return Payment.objects.create(
        **{field: item},
        amount=amount,
        method=Payment.Method.RAZORPAY,
        razorpay_order_id=order_id,
    )


def check_payment(payment):
    """Ask Razorpay if the money came. Returns the latest Payment."""
    result = gateway.get_received_payment(payment.razorpay_order_id)
    return save_result(result) if result else payment


@transaction.atomic
def save_result(result):
    """
    Save what Razorpay says about one payment.
    Only call this with data that came from Razorpay itself.
    """
    order_id = result.get("order_id")
    if not order_id:
        return None
    payment = (
        Payment.objects.select_for_update().filter(razorpay_order_id=order_id).first()
    )
    if not payment:
        return None
    if result["status"] not in ("captured", "refunded"):
        return payment

    # The amount can be more, if the person also paid the Razorpay fee.
    if (
        result["currency"] != gateway.CURRENCY
        or result["amount"] < gateway.to_paise(payment.amount)
    ):
        logger.error("Wrong amount for Razorpay order %s", order_id)
        return payment

    if payment.status in (Payment.Status.PENDING, Payment.Status.FAILED):
        payment.status = Payment.Status.PAID
        payment.razorpay_payment_id = result["id"]
        payment.paid_at = datetime.fromtimestamp(result["created_at"], dt_timezone.utc)
        payment.save()
        # The money is already with us, so we always save it and tell admin.
        item = payment.paid_for
        if item.balance < 0:
            add_note(payment, "Paid more than the balance. Please check for a refund.")
        if item.status == "cancelled":
            add_note(payment, "Paid for a cancelled item. Please check for a refund.")

    refunded = result.get("amount_refunded") or 0
    if payment.status == Payment.Status.PAID and refunded:
        if refunded >= result["amount"]:
            payment.status = Payment.Status.REFUNDED
            payment.save()
        else:
            add_note(
                payment,
                f"Part refund in Razorpay: ₹{refunded / 100:.2f} in total. "
                "The balance here does not include it.",
            )
    return payment


def add_note(payment, text):
    if text not in payment.note:
        payment.note = f"{payment.note}\n{text}".strip()
        payment.save(update_fields=["note", "updated_at"])
