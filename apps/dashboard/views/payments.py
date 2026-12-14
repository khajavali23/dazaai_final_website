"""Money: payments and receipts."""
from django.views.generic import TemplateView

from apps.core.display import badge, choice, day, link, money, show_time
from apps.core.utils import rupees
from apps.payments.models import Payment
from apps.payments.views import ReceiptMixin
from apps.services.models import QuoteRequest
from apps.training.models import Enrollment

from ..display import page_url
from ..forms import PaymentForm
from .base import DashboardMixin, Section

PAID_FOR = ["enrollment__student__user", "enrollment__batch__course", "quote_request"]


class PaymentSection(Section):
    model = Payment
    queryset = Payment.objects.select_related(*PAID_FOR)
    section = "payment"
    title = "Payments"
    one = "payment"
    about = "All money you received. Payments cannot be deleted, only refunded."
    columns = [
        ("Receipt", lambda payment: payment.receipt_number or "No receipt yet"),
        ("Paid for", "paid_for"),
        ("Amount", money("amount")),
        ("Method", choice("method")),
        ("Date", day("paid_at")),
        ("Status", badge()),
    ]
    search_fields = [
        "receipt_number",
        "reference_number",
        "razorpay_payment_id",
        "enrollment__student__user__first_name",
        "enrollment__student__user__last_name",
        "enrollment__student__user__email",
        "quote_request__name",
        "quote_request__project_title",
    ]
    filters = ["status", "method"]
    edit_form = PaymentForm
    prefill = ["enrollment", "quote_request"]
    locks = {"enrollment": Enrollment, "quote_request": QuoteRequest}
    can_delete = False

    def before_save(self, payment):
        if not payment.pk:
            payment.recorded_by = self.request.user

    def get_summary(self, payment):
        facts = [
            ("Paid for", payment.paid_for),
            ("Amount", rupees(payment.amount)),
            ("Method", payment.get_method_display()),
            ("Status", payment.get_status_display()),
            ("Date", show_time(payment.paid_at)),
            ("Reference number", payment.reference_number or "-"),
            ("Recorded by", payment.recorded_by or "-"),
        ]
        if payment.razorpay_order_id:
            facts.append(("Razorpay order", payment.razorpay_order_id))
            facts.append(("Razorpay payment", payment.razorpay_payment_id or "-"))
        if payment.status == Payment.Status.PAID:
            url = page_url("payment", "receipt", payment.pk)
            facts.append(("Receipt", link(url, f"Open {payment.receipt_number}")))
        return facts


class ReceiptView(ReceiptMixin, DashboardMixin, TemplateView):
    section = "payment"

    def get_payments(self):
        return Payment.objects.paid()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["back_url"] = page_url("payment", "edit", self.kwargs["pk"])
        return context
