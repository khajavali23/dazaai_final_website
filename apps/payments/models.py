from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel


class PaymentQuerySet(models.QuerySet):
    def paid(self):
        """Only money that we really received."""
        return self.filter(status=Payment.Status.PAID)


class Payment(TimeStampedModel):
    """One payment. A student or client can make many small payments."""

    class Method(models.TextChoices):
        RAZORPAY = "razorpay", "Online (Razorpay)"
        CASH = "cash", "Cash"
        UPI = "upi", "UPI"
        BANK = "bank", "Bank Transfer"
        CHEQUE = "cheque", "Cheque"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"
        REFUNDED = "refunded", "Refunded"

    # A payment is for one of these two, never both.
    enrollment = models.ForeignKey(
        "training.Enrollment",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="payments",
    )
    quote_request = models.ForeignKey(
        "services.QuoteRequest",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="payments",
    )

    amount = models.DecimalField(
        "Amount (₹)",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(1)],
    )
    method = models.CharField(max_length=10, choices=Method.choices)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    paid_at = models.DateTimeField(
        null=True, blank=True, help_text="Leave empty to use the current time."
    )
    receipt_number = models.CharField(
        max_length=30, null=True, unique=True, editable=False
    )

    # Offline payments
    reference_number = models.CharField(
        max_length=100,
        blank=True,
        help_text="UPI transaction ID, bank UTR number or cheque number.",
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="recorded_payments",
        help_text="The admin who added this offline payment.",
    )
    note = models.TextField(blank=True, help_text="Only admin can see this.")

    # Online payments
    razorpay_order_id = models.CharField(
        max_length=50, null=True, blank=True, unique=True
    )
    razorpay_payment_id = models.CharField(
        max_length=50, null=True, blank=True, unique=True
    )

    objects = PaymentQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    enrollment__isnull=False, quote_request__isnull=True
                )
                | models.Q(enrollment__isnull=True, quote_request__isnull=False),
                name="payment_for_one_thing",
                violation_error_message=(
                    "Choose an enrolment or a quote request, not both."
                ),
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gte=1),
                name="payment_amount_at_least_1",
                violation_error_message="Amount must be ₹1 or more.",
            ),
            models.CheckConstraint(
                condition=~models.Q(method="razorpay", status__in=["paid", "refunded"])
                | models.Q(razorpay_payment_id__isnull=False),
                name="online_payment_needs_razorpay_id",
                violation_error_message=(
                    "An online payment needs a Razorpay payment ID."
                ),
            ),
        ]

    def __str__(self):
        return f"₹{self.amount} - {self.get_method_display()} ({self.get_status_display()})"

    @property
    def paid_for(self):
        """The enrolment or the quote request."""
        return self.enrollment or self.quote_request

    @property
    def paid_for_name(self):
        """The batch or the project, without the name of the person."""
        if self.enrollment:
            return str(self.enrollment.batch)
        return self.quote_request.project_title

    def clean(self):
        super().clean()
        needs_reference = [self.Method.UPI, self.Method.BANK, self.Method.CHEQUE]
        if self.method in needs_reference and not self.reference_number:
            raise ValidationError(
                {"reference_number": "Add the reference number for this payment."}
            )
        self._check_balance()

    def _check_balance(self):
        """Do not accept more money than the balance."""
        if self.amount is None or self.paid_for is None:
            return
        if self.status not in (self.Status.PENDING, self.Status.PAID):
            return
        saved = type(self).objects.filter(pk=self.pk).first()
        if (
            saved
            and saved.status == self.status
            and saved.enrollment_id == self.enrollment_id
            and saved.quote_request_id == self.quote_request_id
            and self.amount <= saved.amount
        ):
            return  # the money did not change, so there is nothing to check
        already_paid = (
            self.paid_for.payments.paid()
            .exclude(pk=self.pk)
            .aggregate(total=models.Sum("amount"))["total"]
            or 0
        )
        left = self.paid_for.total_fee - already_paid
        if self.amount > left:
            raise ValidationError({"amount": f"Only ₹{max(left, 0)} is left to pay."})

    def save(self, *args, **kwargs):
        if self.status == self.Status.PAID and self.paid_at is None:
            self.paid_at = timezone.now()
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = {*kwargs["update_fields"], "paid_at"}
        super().save(*args, **kwargs)
        self._add_receipt_number()

    def _add_receipt_number(self):
        """Give a receipt number only when the money is received."""
        if self.status != self.Status.PAID or self.receipt_number:
            return
        year = timezone.localtime(self.paid_at).year
        self.receipt_number = f"DZ-{year}-{self.pk:05d}"
        type(self).objects.filter(pk=self.pk).update(receipt_number=self.receipt_number)
