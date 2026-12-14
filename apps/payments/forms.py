"""Forms for offline and online payments."""
from django import forms

from apps.core.utils import rupees

from .models import Payment

Method = Payment.Method
Status = Payment.Status

# Which status admin can choose next, for offline payments.
NEXT_STATUSES = {
    None: [Status.PENDING, Status.PAID],  # new payment
    Status.PENDING: [Status.PENDING, Status.PAID, Status.FAILED],
    Status.PAID: [Status.PAID, Status.REFUNDED],
}


class OfflinePaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "method" in self.fields:
            self.fields["method"].choices = [
                choice for choice in Method.choices if choice[0] != Method.RAZORPAY
            ]
        if "status" in self.fields:
            current = self.instance.status if self.instance.pk else None
            self.fields["status"].choices = [
                (status.value, status.label) for status in NEXT_STATUSES[current]
            ]


class PayOnlineForm(forms.Form):
    """The person can pay everything, or only a part."""

    amount = forms.DecimalField(
        label="How much do you want to pay now? (₹)",
        min_value=1,
        max_digits=10,
        decimal_places=2,
    )

    def __init__(self, *args, balance, **kwargs):
        super().__init__(*args, **kwargs)
        self.balance = balance
        self.fields["amount"].initial = balance
        self.fields["amount"].help_text = f"You can pay a part of {rupees(balance)}."

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount > self.balance:
            raise forms.ValidationError(f"Only {rupees(self.balance)} is left to pay.")
        return amount
