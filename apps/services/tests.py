from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models import ProtectedError
from django.test import TestCase

from .models import DigitalService, QuoteRequest, ServiceCategory


class ServicesTestCase(TestCase):
    def setUp(self):
        self.category = ServiceCategory.objects.create(name="Web Development")
        self.service = DigitalService.objects.create(
            category=self.category, name="Business Website"
        )

    def make_quote(self, **extra):
        data = {
            "service": self.service,
            "name": "Ravi",
            "email": "ravi@example.com",
            "phone": "9876543210",
            "project_title": "Shop website",
            "description": "I need an online shop",
        }
        return QuoteRequest(**{**data, **extra})


class DigitalServiceTests(ServicesTestCase):
    def test_price_is_optional_but_not_negative(self):
        self.service.full_clean()
        self.service.starting_price = -1
        with self.assertRaises(ValidationError):
            self.service.full_clean()

    def test_used_category_cannot_be_deleted(self):
        with self.assertRaises(ProtectedError):
            self.category.delete()


class QuoteRequestTests(ServicesTestCase):
    def test_visitor_can_ask_without_login(self):
        quote = self.make_quote()
        quote.full_clean()
        quote.save()
        self.assertIsNone(quote.client)
        self.assertEqual(quote.status, QuoteRequest.Status.NEW)

    def test_price_is_needed_before_quote_is_sent(self):
        for status in ["quoted", "accepted", "in_progress", "completed"]:
            with self.subTest(status=status):
                with self.assertRaises(ValidationError):
                    self.make_quote(status=status).full_clean()
                self.make_quote(status=status, quoted_amount=25000).full_clean()

    def test_bad_attachment_is_rejected(self):
        file = SimpleUploadedFile("virus.exe", b"x")
        with self.assertRaises(ValidationError) as error:
            self.make_quote(attachment=file).full_clean()
        self.assertIn("attachment", error.exception.message_dict)
