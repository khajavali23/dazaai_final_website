"""Payment table for students and companies."""
from django.urls import reverse

from apps.core.display import link, show_badge, show_day, table
from apps.core.utils import rupees

from .models import Payment


def receipt_link(payment):
    if payment.status != Payment.Status.PAID:
        return "-"
    url = reverse("payments:receipt", args=[payment.pk])
    return link(url, payment.receipt_number)


def payments_table(payments):
    # Hide online payments that the person started but did not finish.
    payments = payments.exclude(
        method=Payment.Method.RAZORPAY, status=Payment.Status.PENDING
    )
    return table(
        "Payments",
        ["Paid for", "Amount", "Method", "Date", "Receipt", "Status"],
        [
            (
                "",
                [
                    payment.paid_for_name,
                    rupees(payment.amount),
                    payment.get_method_display(),
                    show_day(payment.paid_at),
                    receipt_link(payment),
                    show_badge(payment),
                ],
            )
            for payment in payments.select_related(
                "enrollment__batch__course", "quote_request"
            )
        ],
        empty="No payments yet.",
    )
