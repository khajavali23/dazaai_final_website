"""
Asks Razorpay about online payments that are still pending.

Run: python manage.py check_online_payments

Use it if a person paid but the payment is still "Pending" in the dashboard.
"""
from django.core.management.base import BaseCommand, CommandError

from apps.payments import gateway, online


class Command(BaseCommand):
    help = "Checks pending online payments with Razorpay."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=3, help="How many days back")

    def handle(self, *args, **options):
        if not gateway.is_ready():
            raise CommandError("Add the Razorpay keys in .env first.")
        checked = paid = problems = 0
        for payment in online.waiting_payments(options["days"]):
            checked += 1
            try:
                paid += online.check_payment(payment).status == "paid"
            except gateway.PaymentGatewayError as error:
                problems += 1
                self.stderr.write(f"Payment {payment.pk}: {error}")
        self.stdout.write(f"Checked {checked}. Now paid: {paid}. Problems: {problems}.")
