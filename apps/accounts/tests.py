from django.contrib.auth import authenticate, get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from .models import ClientProfile, StudentProfile

User = get_user_model()


class UserModelTests(TestCase):
    def test_new_user_is_a_student_with_no_admin_access(self):
        user = User.objects.create_user("ravi@example.com", "Strong-pass-123")
        self.assertTrue(user.is_student)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_superuser_gets_admin_role(self):
        user = User.objects.create_superuser("boss@example.com", "Strong-pass-123")
        self.assertTrue(user.is_admin)
        self.assertTrue(user.is_staff)

    def test_email_is_required(self):
        with self.assertRaises(ValueError):
            User.objects.create_user("", "Strong-pass-123")

    def test_login_ignores_capital_letters_in_email(self):
        user = User.objects.create_user("Ravi@Example.com", "Strong-pass-123")
        self.assertEqual(user.email, "ravi@example.com")
        found = authenticate(username="RAVI@example.COM", password="Strong-pass-123")
        self.assertEqual(found, user)

    def test_same_email_with_capital_letters_is_rejected(self):
        User.objects.create_user("ravi@example.com", "Strong-pass-123")
        with self.assertRaises(ValidationError) as error:
            User(email="RAVI@example.com", password="x").full_clean()
        self.assertIn("email", error.exception.message_dict)


class ProfileModelTests(TestCase):
    def test_new_company_is_not_approved(self):
        user = User.objects.create_user(
            "hr@example.com", "Strong-pass-123", role=User.Role.CLIENT
        )
        profile = ClientProfile.objects.create(user=user, company_name="ABC Ltd")
        self.assertFalse(profile.is_approved)

    def test_resume_must_be_pdf_or_word_and_small(self):
        user = User.objects.create_user("ravi@example.com", "Strong-pass-123")
        bad_files = [
            SimpleUploadedFile("virus.exe", b"x"),
            SimpleUploadedFile("big.pdf", b"x" * (5 * 1024 * 1024 + 1)),
        ]
        for file in bad_files:
            with self.subTest(file=file.name):
                with self.assertRaises(ValidationError) as error:
                    StudentProfile(user=user, resume=file).full_clean()
                self.assertIn("resume", error.exception.message_dict)

        good = SimpleUploadedFile("cv.pdf", b"x")
        StudentProfile(user=user, resume=good).full_clean()
