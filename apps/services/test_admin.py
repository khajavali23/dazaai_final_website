from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.payments.models import Payment

from .models import DigitalService, QuoteRequest, ServiceCategory


class QuoteRequestAdminTests(TestCase):
    def setUp(self):
        boss = get_user_model().objects.create_superuser(
            "boss@example.com", "Strong-pass-123"
        )
        self.client.force_login(boss)
        service = DigitalService.objects.create(
            category=ServiceCategory.objects.create(name="Web"), name="Website"
        )
        self.data = {
            "service": service.pk,
            "name": "Ravi",
            "email": "ravi@example.com",
            "phone": "9876543210",
            "project_title": "Shop",
            "description": "Online shop",
        }
        self.quote = QuoteRequest.objects.create(
            **{**self.data, "service": service}
        )
        self.url = reverse("admin:services_quoterequest_change", args=[self.quote.pk])

    def test_quote_needs_a_price_before_it_is_sent(self):
        page = self.client.post(self.url, {**self.data, "status": "quoted"})
        self.assertContains(page, "Add our price before you use this status.")

        self.client.post(
            self.url, {**self.data, "status": "quoted", "quoted_amount": "25000"}
        )
        self.quote.refresh_from_db()
        self.assertEqual(self.quote.status, "quoted")

    def test_quote_page_shows_balance(self):
        self.quote.quoted_amount = 25000
        self.quote.save()
        Payment.objects.create(
            quote_request=self.quote, amount=10000, method="cash", status="paid"
        )
        self.assertContains(self.client.get(self.url), "₹15,000.00")
