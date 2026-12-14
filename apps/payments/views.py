"""Payments and receipts for students and companies."""
import json

from django.conf import settings
from django.contrib import messages
from django.db.models import Q
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils.functional import cached_property
from django.views.decorators.csrf import csrf_exempt
from django.views.generic import FormView, TemplateView, View

from apps.accounts.portal import ClientMixin, PortalMixin, PortalPage, StudentMixin
from apps.core.models import SiteSettings
from apps.core.utils import rupees

from . import gateway, online
from .display import payments_table
from .forms import PayOnlineForm
from .models import Payment

TRY_LATER = "Online payment is not working now. No new payment was made. Try later."


class StudentPaymentsView(StudentMixin, PortalPage):
    menu = "payments:student_payments"

    def get_page(self):
        payments = Payment.objects.filter(enrollment__student=self.student)
        return {
            "title": "Payments",
            "about": "Open a receipt to print it or save it as PDF.",
            "related": [payments_table(payments)],
        }


class ReceiptMixin:
    """A simple receipt to print or save as PDF. It is not a GST invoice."""

    template_name = "backend/receipt.html"

    def get_payments(self):
        """Payments that this person is allowed to see."""
        raise NotImplementedError

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payments = self.get_payments().select_related(
            "enrollment__student__user", "enrollment__batch__course", "quote_request"
        )
        payment = get_object_or_404(payments, pk=self.kwargs["pk"])
        if payment.enrollment:
            context["person"] = payment.enrollment.student
        else:
            context["person"] = payment.quote_request.name
        context["payment"] = payment
        context["site"] = SiteSettings.load()
        context["back_url"] = reverse("accounts:home")
        return context


class MyReceiptView(ReceiptMixin, PortalMixin, TemplateView):
    def get_payments(self):
        user = self.request.user
        return Payment.objects.paid().filter(
            Q(enrollment__student__user=user) | Q(quote_request__client__user=user)
        )


# ---------- Pay online ----------


def item_url(payment):
    """The course page or the quote page of this payment."""
    if payment.enrollment_id:
        return reverse("training:student_enrollment", args=[payment.enrollment_id])
    return reverse("services:client_quote", args=[payment.quote_request_id])


class PayView(FormView):
    """Step 1: choose the amount."""

    template_name = "backend/portal_form.html"
    form_class = PayOnlineForm
    back_text = ""
    back_name = ""

    def get_items(self):
        """Things that this person can pay for."""
        raise NotImplementedError

    @cached_property
    def item(self):
        item = get_object_or_404(self.get_items(), pk=self.kwargs["pk"])
        if not online.can_pay(item):
            raise Http404
        return item

    @property
    def back_url(self):
        return reverse(self.back_name, args=[self.kwargs["pk"]])

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "balance": self.item.balance}

    def form_valid(self, form):
        try:
            # Maybe the person already paid, and closed the window too early.
            for payment in online.waiting_payments().filter(
                pk__in=self.item.payments.all()
            ):
                if online.check_payment(payment).status == Payment.Status.PAID:
                    messages.success(
                        self.request,
                        f"We already received your payment of {rupees(payment.amount)}.",
                    )
                    return redirect(self.back_url)
            payment = online.start_payment(self.item, form.cleaned_data["amount"])
        except gateway.PaymentGatewayError:
            online.logger.exception("Razorpay did not start a payment")
            messages.error(self.request, TRY_LATER)
            return redirect(self.back_url)
        return redirect("payments:checkout", pk=payment.pk)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            title="Pay online",
            about=f"{self.get_name()}. Balance: {rupees(self.item.balance)}",
            button="Continue",
            back=(self.back_text, self.back_url),
        )
        return context


class PayCourseView(StudentMixin, PayView):
    menu = "training:student_enrollments"
    back_text = "Back to my course"
    back_name = "training:student_enrollment"

    def get_items(self):
        return self.student.enrollments.select_related("batch__course")

    def get_name(self):
        return str(self.item.batch)


class PayQuoteView(ClientMixin, PayView):
    menu = "services:client_quotes"
    back_text = "Back to the quote"
    back_name = "services:client_quote"

    def get_items(self):
        return self.company.quote_requests.all()

    def get_name(self):
        return self.item.project_title


class MyOnlinePaymentMixin(PortalMixin):
    """Find an online payment of the logged in person."""

    def get_payment(self):
        user = self.request.user
        return get_object_or_404(
            Payment.objects.filter(
                Q(enrollment__student__user=user) | Q(quote_request__client__user=user),
                method=Payment.Method.RAZORPAY,
                razorpay_order_id__isnull=False,
            ),
            pk=self.kwargs["pk"],
        )


class CheckoutView(MyOnlinePaymentMixin, TemplateView):
    """Step 2: the page that opens the Razorpay window."""

    template_name = "backend/checkout.html"

    def get(self, request, *args, **kwargs):
        self.payment = self.get_payment()
        is_waiting = self.payment.status == Payment.Status.PENDING
        if not is_waiting or not online.can_pay(self.payment.paid_for):
            return redirect(item_url(self.payment))
        response = super().get(request, *args, **kwargs)
        # Some banks open in a new window. These let it talk to this page.
        response["Cross-Origin-Opener-Policy"] = "same-origin-allow-popups"
        response["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context["payment"] = self.payment
        context["back_url"] = item_url(self.payment)
        context["is_test_mode"] = gateway.is_test_mode()
        context["options"] = {
            "key": settings.RAZORPAY_KEY_ID,
            "order_id": self.payment.razorpay_order_id,
            "amount": gateway.to_paise(self.payment.amount),
            "currency": gateway.CURRENCY,
            "name": SiteSettings.load().site_name,
            "description": self.payment.paid_for_name[:250],
            "prefill": {
                "name": user.get_full_name(),
                "email": user.email,
                "contact": user.phone,
            },
            "theme": {"color": "#7c2f55"},
        }
        return context


class CheckoutDoneView(MyOnlinePaymentMixin, View):
    """Step 3: the browser sends the result from Razorpay."""

    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        payment = self.get_payment()
        # We use our own order ID, so nobody can send the result of another order.
        is_good = gateway.is_good_signature(
            payment.razorpay_order_id,
            request.POST.get("razorpay_payment_id", ""),
            request.POST.get("razorpay_signature", ""),
        )
        if not is_good:
            messages.error(
                request, "We could not check this payment. Please contact our team."
            )
            return redirect(item_url(payment))
        try:
            payment = online.check_payment(payment)
        except gateway.PaymentGatewayError:
            online.logger.exception("Could not check payment %s", payment.pk)
        if payment.status == Payment.Status.PAID:
            messages.success(
                request, f"Thank you! We received {rupees(payment.amount)}."
            )
        else:
            messages.info(
                request, "We are checking your payment. Please do not pay again."
            )
        return redirect(item_url(payment))


@method_decorator(csrf_exempt, name="dispatch")
class WebhookView(View):
    """
    Razorpay calls this after a payment or a refund, even if the person closed
    the browser. There is no login here: the signature shows it is Razorpay.
    """

    http_method_names = ["post"]

    def post(self, request):
        signature = request.headers.get("X-Razorpay-Signature", "")
        if not gateway.is_good_webhook(request.body, signature):
            return HttpResponseBadRequest("Wrong signature")
        event = json.loads(request.body)
        result = event.get("payload", {}).get("payment", {}).get("entity")
        if result:
            online.save_result(result)
        return HttpResponse("OK")
