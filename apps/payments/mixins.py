"""Shared money code for things that people pay for."""
from decimal import Decimal

from django.db.models import Sum


class PayableMixin:
    """
    Adds paid amount and balance to a model.
    The model needs a total_fee and payments with related_name="payments".
    """

    @property
    def paid_amount(self):
        total = self.payments.paid().aggregate(total=Sum("amount"))["total"]
        return total or Decimal("0")

    @property
    def balance(self):
        return self.total_fee - self.paid_amount

    @property
    def is_fully_paid(self):
        return self.balance <= 0
