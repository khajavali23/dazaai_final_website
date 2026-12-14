"""Tests for sign up, login, and the student, company and trainer pages."""
import re
from datetime import time, timedelta
from unittest import mock

from django.core import mail
from django.core.files.storage import InMemoryStorage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.payments.models import Payment
from apps.placements.models import Application, Interview, JobOpening
from apps.services.models import DigitalService, QuoteRequest, ServiceCategory
from apps.staffing.models import HiringRequest, StaffingService
from apps.training.models import Batch, Course, CourseCategory, Enrollment

from .models import ClientProfile, StudentProfile, TrainerProfile, User
from .portal import MENUS

PASSWORD = "Gold-Hands-27"
SIGN_UP = {
    "first_name": "Asha",
    "last_name": "Rao",
    "email": "Asha@X.com",
    "phone": "9876543210",
    "password1": PASSWORD,
    "password2": PASSWORD,
}


class SignUpTests(TestCase):
    def test_student_sign_up(self):
        page = self.client.post(
            reverse("accounts:student_signup"), SIGN_UP, follow=True
        )
        self.assertContains(page, "Hello, Asha")
        user = User.objects.get()
        self.assertEqual((user.email, user.role), ("asha@x.com", "student"))
        self.assertTrue(StudentProfile.objects.filter(user=user).exists())

    def test_visitor_cannot_make_an_admin_account(self):
        data = {**SIGN_UP, "role": "admin", "is_staff": "on", "is_superuser": "on"}
        self.client.post(reverse("accounts:student_signup"), data)
        user = User.objects.get()
        self.assertEqual(user.role, "student")
        self.assertFalse(user.is_staff or user.is_superuser)

    def test_company_cannot_approve_itself(self):
        data = {**SIGN_UP, "company_name": "Sun", "approval_status": "approved"}
        self.client.post(reverse("accounts:client_signup"), data)
        company = ClientProfile.objects.get()
        self.assertEqual(company.approval_status, "pending")
        self.client.post(
            reverse("accounts:client_profile"),
            {
                "company_name": "Sun 2",
                "first_name": "Asha",
                "phone": "9876543210",
                "approval_status": "approved",
            },
        )
        company.refresh_from_db()
        self.assertEqual(company.company_name, "Sun 2")
        self.assertEqual(company.approval_status, "pending")

    def test_same_email_in_other_letters_is_not_allowed(self):
        User.objects.create_user("asha@x.com", PASSWORD)
        page = self.client.post(reverse("accounts:student_signup"), SIGN_UP)
        self.assertContains(page, "already exists")
        self.assertEqual(User.objects.count(), 1)


class LoginTests(TestCase):
    def test_each_role_goes_to_its_own_page(self):
        homes = {
            "admin": "dashboard:home",
            "student": "accounts:student_home",
            "client": "accounts:client_home",
            "trainer": "training:trainer_batches",
        }
        for role, home in homes.items():
            with self.subTest(role=role):
                User.objects.create_user(f"{role}@x.com", PASSWORD, role=role)
                page = self.client.post(
                    reverse("accounts:login"),
                    {"username": f"{role}@x.com", "password": PASSWORD},
                    follow=True,
                )
                self.assertRedirects(page, reverse(home))
                self.client.logout()

    def test_login_does_not_go_to_another_website(self):
        User.objects.create_user("s@x.com", PASSWORD)
        page = self.client.post(
            reverse("accounts:login"),
            {"username": "s@x.com", "password": PASSWORD, "next": "https://bad.com/"},
        )
        self.assertEqual(page.url, reverse("accounts:home"))

    def test_password_reset(self):
        User.objects.create_user("s@x.com", PASSWORD)
        url = reverse("accounts:password_reset")
        unknown = self.client.post(url, {"email": "nobody@x.com"}, follow=True)
        self.assertEqual(len(mail.outbox), 0)
        known = self.client.post(url, {"email": "s@x.com"}, follow=True)
        self.assertEqual(unknown.content, known.content)

        link = re.search(r"http://testserver(\S+)", mail.outbox[0].body).group(1)
        page = self.client.get(link, follow=True)
        new = {"new_password1": "New-Gold-99", "new_password2": "New-Gold-99"}
        self.client.post(page.request["PATH_INFO"], new)
        self.assertTrue(self.client.login(username="s@x.com", password="New-Gold-99"))
        self.client.logout()
        self.assertContains(self.client.get(link, follow=True), "does not work")


class PortalCase(TestCase):
    """Two students, two companies and two trainers."""

    @classmethod
    def setUpTestData(cls):
        def person(role, number):
            return User.objects.create_user(
                f"{role}{number}@x.com", first_name=f"{role}{number}",
                phone="9876543210", role=role,
            )

        cls.student, cls.other_student = (
            StudentProfile.objects.create(user=person("student", n)) for n in (1, 2)
        )
        cls.company, cls.other_company = (
            ClientProfile.objects.create(
                user=person("client", n), company_name=f"Company {n}",
                approval_status="approved",
            )
            for n in (1, 2)
        )
        cls.trainer, cls.other_trainer = (
            TrainerProfile.objects.create(user=person("trainer", n)) for n in (1, 2)
        )
        cls.boss = User.objects.create_user("boss@x.com", role="admin")

        cls.course = Course.objects.create(
            category=CourseCategory.objects.create(name="Data"), name="Python",
            short_description="Learn", duration="3 months", fee=30000, mode="both",
        )
        cls.batch = Batch.objects.create(
            course=cls.course, name="Morning", trainer=cls.trainer, mode="online",
            start_date=timezone.localdate() + timedelta(days=9),
            start_time=time(9), end_time=time(11), days="Monday to Friday",
            capacity=1, meeting_link="https://meet.example/secret",
        )
        cls.job = JobOpening.objects.create(
            client=cls.company, title="Developer", description="Work", status="open"
        )
        cls.hiring_service = StaffingService.objects.create(
            name="IT", short_description="People"
        )
        cls.web = DigitalService.objects.create(
            category=ServiceCategory.objects.create(name="Web"), name="Website",
            short_description="Site",
        )

    def open(self, name, *args):
        return self.client.get(reverse(name, args=args))

    def send(self, name, *args, data=None):
        return self.client.post(reverse(name, args=args), data or {}, follow=True)

    def login(self, profile):
        self.client.force_login(getattr(profile, "user", profile))


class AccessTests(PortalCase):
    def test_every_menu_page_is_only_for_its_role(self):
        people = {
            "student": self.student, "client": self.company, "trainer": self.trainer,
            "admin": self.boss,
        }
        for owner, items in MENUS.items():
            for _, _, name in items:
                self.client.logout()
                page = self.open(name)
                self.assertRedirects(
                    page, f"{reverse('accounts:login')}?next={reverse(name)}"
                )
                for role, person in people.items():
                    with self.subTest(page=name, role=role):
                        self.login(person)
                        expected = 200 if role == owner else 403
                        self.assertEqual(self.open(name).status_code, expected)

    def test_portal_people_cannot_open_the_admin_dashboard(self):
        for person in (self.student, self.company, self.trainer):
            self.login(person)
            self.assertEqual(self.open("dashboard:home").status_code, 403)


class StudentTests(PortalCase):
    def setUp(self):
        self.login(self.student)

    def test_join_a_batch(self):
        self.assertContains(
            self.open("training:student_batch", self.batch.pk), "Join this batch"
        )
        data = {"fee": "1", "discount": "29999", "status": "active"}
        self.send("training:student_join", self.batch.pk, data=data)
        item = Enrollment.objects.get()
        self.assertEqual(
            (item.student, item.status, item.fee, item.discount),
            (self.student, "pending", 30000, 0),
        )

        again = self.send("training:student_join", self.batch.pk)
        self.assertContains(again, "already in this batch")
        self.login(self.other_student)
        full = self.send("training:student_join", self.batch.pk)
        self.assertContains(full, "This batch is full.")
        self.assertEqual(Enrollment.objects.count(), 1)

    def test_cannot_join_a_hidden_or_started_batch(self):
        for model, values in [(Course, {"is_active": False}), (Batch, {"status": "ongoing"})]:
            Course.objects.update(is_active=True)
            model.objects.update(**values)
            self.assertEqual(
                self.open("training:student_batch", self.batch.pk).status_code, 404
            )
            self.send("training:student_join", self.batch.pk)
        self.assertFalse(Enrollment.objects.exists())

    def test_class_link_is_only_for_confirmed_students(self):
        item = Enrollment.objects.create(student=self.student, batch=self.batch)
        page = self.open("training:student_enrollment", item.pk)
        self.assertNotContains(page, "meet.example")
        Enrollment.objects.update(status="active")
        page = self.open("training:student_enrollment", item.pk)
        self.assertContains(page, "meet.example")

    def test_cannot_open_things_of_another_student(self):
        item = Enrollment.objects.create(student=self.other_student, batch=self.batch)
        payment = Payment.objects.create(
            enrollment=item, amount=500, method="cash", status="paid"
        )
        application = Application.objects.create(
            job=self.job, student=self.other_student
        )
        pages = [
            ("training:student_enrollment", item.pk),
            ("payments:receipt", payment.pk),
            ("placements:student_application", application.pk),
        ]
        for name, pk in pages:
            with self.subTest(page=name):
                self.login(self.student)
                self.assertEqual(self.open(name, pk).status_code, 404)
                self.login(self.other_student)
                self.assertEqual(self.open(name, pk).status_code, 200)
        self.login(self.student)
        page = self.send("placements:student_withdraw", application.pk)
        self.assertEqual(page.status_code, 404)

    def test_apply_needs_a_resume_and_works_once(self):
        page = self.send("placements:student_apply", self.job.slug)
        self.assertContains(page, "Add your resume first")
        StudentProfile.objects.filter(pk=self.student.pk).update(resume="resumes/a.pdf")
        data = {"cover_note": "Hello", "status": "selected"}
        for _ in range(2):
            self.send("placements:student_apply", self.job.slug, data=data)
        item = Application.objects.get()
        self.assertEqual((item.student, item.status), (self.student, "applied"))

        self.send("placements:student_withdraw", item.pk)
        item.refresh_from_db()
        self.assertEqual(item.status, "withdrawn")

    def test_only_open_jobs_of_approved_companies_are_shown(self):
        self.assertContains(self.open("placements:student_jobs"), "Developer")
        ClientProfile.objects.update(approval_status="pending")
        self.assertNotContains(self.open("placements:student_jobs"), "Developer")
        for name in ("placements:student_job", "placements:student_apply"):
            self.assertEqual(self.open(name, self.job.slug).status_code, 404)

    def test_student_never_sees_feedback_or_admin_notes(self):
        item = Application.objects.create(
            job=self.job, student=self.student, status="interview",
            admin_note="SECRET-NOTE",
        )
        Interview.objects.create(
            application=item, scheduled_at=timezone.now(), feedback="SECRET-FEEDBACK"
        )
        page = self.open("placements:student_application", item.pk)
        self.assertContains(page, "Round 1")
        self.assertNotContains(page, "SECRET")


class CompanyTests(PortalCase):
    def setUp(self):
        self.login(self.company)

    def job_data(self, **values):
        return {
            "title": "Tester", "description": "Test", "job_type": "permanent",
            "work_mode": "office", "positions": 1, "min_experience": 0,
            "status": "open", **values,
        }

    def test_only_an_approved_company_can_open_a_job(self):
        ClientProfile.objects.update(approval_status="pending")
        self.send("placements:client_job_add", data=self.job_data())
        self.assertFalse(JobOpening.objects.filter(title="Tester").exists())
        self.send("placements:client_job_add", data=self.job_data(status="draft"))
        self.assertTrue(JobOpening.objects.filter(title="Tester").exists())

        ClientProfile.objects.update(approval_status="approved")
        data = self.job_data(title="Tester 2", client=self.other_company.pk)
        self.send("placements:client_job_add", data=data)
        self.assertEqual(
            JobOpening.objects.open().get(title="Tester 2").client, self.company
        )

    def test_waiting_company_can_send_a_hiring_request(self):
        ClientProfile.objects.update(approval_status="pending")
        data = {
            "service": self.hiring_service.pk, "job_title": "Tester", "positions": 3,
            "description": "Test", "work_mode": "office", "min_experience": 0,
            "status": "completed",
        }
        self.send("staffing:client_request_add", data=data)
        item = HiringRequest.objects.get()
        self.assertEqual((item.client, item.status), (self.company, "new"))
        self.assertContains(self.open("staffing:client_request", item.pk), "Tester")

    def test_company_sees_only_candidates_we_chose(self):
        item = Application.objects.create(job=self.job, student=self.student)
        page = ("placements:client_candidate", item.pk)
        self.assertEqual(self.open(*page).status_code, 404)
        Application.objects.update(status="shortlisted")
        shown = self.open(*page)
        self.assertContains(shown, "student1")
        self.assertNotContains(shown, "student1@x.com")
        self.assertNotContains(shown, "9876543210")
        ClientProfile.objects.filter(pk=self.company.pk).update(
            approval_status="rejected"
        )
        self.assertEqual(self.open(*page).status_code, 404)

    def test_quote_answer(self):
        data = {
            "service": self.web.pk, "project_title": "Shop", "description": "Sell",
            "phone": "9876543210", "quoted_amount": "1", "status": "accepted",
        }
        self.send("services:client_quote_add", data=data)
        quote = QuoteRequest.objects.get()
        self.assertEqual(
            (quote.client, quote.status, quote.quoted_amount),
            (self.company, "new", None),
        )

        QuoteRequest.objects.update(quoted_amount=77000)
        page = ("services:client_quote", quote.pk)
        self.assertNotContains(self.open(*page), "77,000")
        self.send("services:client_quote_answer", quote.pk, "accept")
        quote.refresh_from_db()
        self.assertEqual(quote.status, "new")

        QuoteRequest.objects.update(status="quoted")
        self.assertContains(self.open(*page), "77,000")
        self.send("services:client_quote_answer", quote.pk, "accept")
        self.send("services:client_quote_answer", quote.pk, "reject")
        quote.refresh_from_db()
        self.assertEqual(quote.status, "accepted")

    def test_cannot_open_things_of_another_company(self):
        request = HiringRequest.objects.create(
            client=self.company, service=self.hiring_service, job_title="A",
            description="B",
        )
        quote = QuoteRequest.objects.create(
            client=self.company, service=self.web, name="A", email="a@x.com",
            phone="9876543210", project_title="Shop", description="B",
            status="quoted", quoted_amount=5000,
        )
        item = Application.objects.create(
            job=self.job, student=self.student, status="selected"
        )
        pages = [
            ("staffing:client_request", request.pk),
            ("services:client_quote", quote.pk),
            ("placements:client_job_edit", self.job.pk),
            ("placements:client_candidate", item.pk),
        ]
        for name, pk in pages:
            with self.subTest(page=name):
                self.login(self.company)
                self.assertEqual(self.open(name, pk).status_code, 200)
                self.login(self.other_company)
                self.assertEqual(self.open(name, pk).status_code, 404)
        self.send("services:client_quote_answer", quote.pk, "accept")
        quote.refresh_from_db()
        self.assertEqual(quote.status, "quoted")


class TrainerTests(PortalCase):
    def test_trainer_sees_only_own_batches_and_no_money(self):
        Enrollment.objects.create(student=self.student, batch=self.batch)
        self.login(self.trainer)
        page = self.open("training:trainer_batch", self.batch.pk)
        self.assertContains(page, "student1")
        self.assertNotContains(page, "30,000")
        self.login(self.other_trainer)
        self.assertEqual(
            self.open("training:trainer_batch", self.batch.pk).status_code, 404
        )


class PrivateFileTests(PortalCase):
    def setUp(self):
        for model, field in [(StudentProfile, "resume"), (QuoteRequest, "attachment")]:
            patch = mock.patch.object(
                model._meta.get_field(field), "storage",
                InMemoryStorage(base_url="/files/"),
            )
            patch.start()
            self.addCleanup(patch.stop)

    def who_can_open(self, url):
        people = {
            "visitor": None, "owner student": self.student,
            "other student": self.other_student, "company": self.company,
            "other company": self.other_company, "trainer": self.trainer,
            "admin": self.boss,
        }
        allowed = set()
        for name, person in people.items():
            self.client.logout()
            if person:
                self.login(person)
            if self.client.get(url).status_code == 200:
                allowed.add(name)
        return allowed

    def test_resume(self):
        self.login(self.student)
        data = {
            "first_name": "Ravi", "phone": "9876543210", "experience_years": 0,
            "resume": SimpleUploadedFile("cv.pdf", b"%PDF-1.4 test"),
        }
        self.send("accounts:student_profile", data=data)
        self.student.refresh_from_db()
        self.assertEqual(self.student.user.first_name, "Ravi")
        url = self.student.resume.url
        self.assertTrue(url.startswith("/files/resumes/"))

        item = Application.objects.create(job=self.job, student=self.student)
        self.assertEqual(self.who_can_open(url), {"owner student", "admin"})
        item.status = "shortlisted"
        item.save()
        self.assertEqual(self.who_can_open(url), {"owner student", "admin", "company"})

    def test_quote_file(self):
        quote = QuoteRequest.objects.create(
            client=self.company, service=self.web, name="A", email="a@x.com",
            phone="9876543210", project_title="Shop", description="B",
            attachment=SimpleUploadedFile("plan.pdf", b"%PDF-1.4 test"),
        )
        self.assertEqual(self.who_can_open(quote.attachment.url), {"company", "admin"})

    def test_unknown_file(self):
        self.login(self.boss)
        for url in ["/files/resumes/no.pdf", "/files/../.env", "/files/%2e%2e/.env"]:
            self.assertEqual(self.client.get(url).status_code, 404)
