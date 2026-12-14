"""
All code that talks to Razorpay. Other files never use the razorpay package.

Razorpay counts money in paise: ₹1 = 100 paise.
"""
import razorpay
from django.conf import settings
from razorpay.errors import (
    BadRequestError,
    GatewayError,
    ServerError,
    SignatureVerificationError,
)
from requests import RequestException

CURRENCY = "INR"
TIMEOUT = 10  # seconds


class PaymentGatewayError(Exception):
    """Razorpay did not answer, or it said no."""


def is_ready():
    """True when the keys are in .env."""
    return bool(settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET)


def is_test_mode():
    return settings.RAZORPAY_KEY_ID.startswith("rzp_test_")


def to_paise(amount):
    return int(amount * 100)


def _client():
    return razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )


def _call(function, *args):
    """Run one Razorpay request and turn every problem into one error."""
    try:
        return function(*args, timeout=TIMEOUT)
    except (BadRequestError, GatewayError, ServerError, RequestException) as error:
        raise PaymentGatewayError(str(error)) from error


def create_order(amount, notes):
    """Tell Razorpay how much the person will pay. Returns the order ID."""
    data = {
        "amount": to_paise(amount),
        "currency": CURRENCY,
        "payment_capture": True,
        "notes": notes,
    }
    return _call(_client().order.create, data)["id"]


def get_received_payment(order_id):
    """
    The payment that gave us the money for this order, or None.
    An order can have many failed payments, but only one good payment.
    """
    client = _client()
    for item in _call(client.order.payments, order_id, {})["items"]:
        if item["status"] == "authorized":
            # The bank said yes, but Razorpay did not take the money yet.
            data = {"currency": item["currency"]}
            item = _call(client.payment.capture, item["id"], item["amount"], data)
        if item["status"] in ("captured", "refunded"):
            return item
    return None


def is_good_signature(order_id, payment_id, signature):
    """Check that Razorpay, and not a stranger, sent this result."""
    try:
        return _client().utility.verify_payment_signature(
            {
                "razorpay_order_id": order_id,
                "razorpay_payment_id": payment_id,
                "razorpay_signature": signature,
            }
        )
    except (SignatureVerificationError, TypeError):
        return False


def is_good_webhook(body, signature):
    """Check a message that Razorpay sent to our server."""
    secret = settings.RAZORPAY_WEBHOOK_SECRET
    if not secret:
        return False
    try:
        return _client().utility.verify_webhook_signature(
            body.decode(), signature, secret
        )
    except (SignatureVerificationError, TypeError, UnicodeDecodeError):
        return False
