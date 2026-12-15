"""Opens every dashboard page with data, and checks the main rules."""
from datetime import date, time

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import ClientProfile, StudentProfile, TrainerProfile
from apps.core.models import (
    Enquiry,
    Feature,
    HeroSection,
    MenuItem,
    ProcessStep,
    SiteSettings,
    Stat,
    Subscriber,
)
from apps.payments.models import Payment
from apps.placements.models import Application, Interview, JobOpening, Placement
from apps.services.models import (
    DigitalService,
    PortfolioItem,
    QuoteRequest,
    ServiceCategory,
)
from apps.staffing.models import HiringRequest, Industry, StaffingService
from apps.training.models import (
    Batch,
    ClassSession,
    Course,
    CourseCategory,
    DemoBooking,
    Enrollment,
    TrainingService,
)

from .menu import MENU
from .urls import SECTIONS

User = get_user_model()
PASSWORD = "Strong-pass-123"


def url(name, *args):
    return reverse(f"dashboard:{name}", args=args)


class SectionsTestCase(TestCase):
    """One row in every table."""

    @classmethod
    def setUpTestData(cls):
        def user(email, role):
            return User.objects.create_user(email, PASSWORD, role=role, first_name="Ravi")

        cls.boss = User.objects.create_superuser("boss@x.com", PASSWORD)
        student = StudentProfile.objects.create(user=user("s@x.com", "student"))
        trainer = TrainerProfile.objects.create(user=user("t@x.com", "trainer"))
        client = ClientProfile.objects.create(
            user=user("c@x.com", "client"),
            company_name="ABC Ltd",
            approval_status="approved",
        )
        category = CourseCategory.objects.create(name="Programming")
        course = Course.objects.create(
            category=category, name="Python", duration="6 months", fee=40000
        )
        batch = Batch.objects.create(
            course=course,
            trainer=trainer,
            name="Morning",
            mode="online",
            start_date=date(2027, 1, 4),
            start_time=time(9, 0),
            end_time=time(11, 0),
            days="Monday to Friday",
        )
        enrollment = Enrollment.objects.create(student=student, batch=batch)
        staffing_service = StaffingService.objects.create(name="Permanent")
        hiring = HiringRequest.objects.create(
            client=client, service=staffing_service, job_title="Tester", description="x"
        )
        job = JobOpening.objects.create(
            client=client, title="Tester", description="x", status="open"
        )
        application = Application.objects.create(
            job=job, student=student, status="selected"
        )
        service_category = ServiceCategory.objects.create(name="Web")
        service = DigitalService.objects.create(
            category=service_category, name="Website"
        )
        person = {"name": "Sita", "email": "v@x.com", "phone": "9876543210"}
        cls.items = {
            "category": category,
            "course": course,
            "batch": batch,
            "class": ClassSession.objects.create(
                batch=batch, title="Loops", topics="For loop"
            ),
            "demo": DemoBooking.objects.create(course=course, **person),
            "enrollment": enrollment,
            "training_service": TrainingService.objects.create(name="Corporate"),
            "staffing_service": staffing_service,
            "industry": Industry.objects.create(name="Banking"),
            "hiring": hiring,
            "job": job,
            "application": application,
            "interview": Interview.objects.create(
                application=application, scheduled_at=timezone.now()
            ),
            "placement": Placement.objects.create(application=application),
            "service_category": service_category,
            "service": service,
            "portfolio": PortfolioItem.objects.create(service=service, name="Shop"),
            "quote": QuoteRequest.objects.create(
                service=service,
                project_title="Shop",
                description="x",
                quoted_amount=25000,
                status="quoted",
                **person,
            ),
            "student": student,
            "client": client,
            "trainer": trainer,
            "admin": cls.boss,
            "payment": Payment.objects.create(
                enrollment=enrollment, amount=10000, method="cash", status="paid"
            ),
            "enquiry": Enquiry.objects.create(message="Hello", **person),
            "subscriber": Subscriber.objects.create(email="n@x.com"),
            "menu_item": MenuItem.objects.get(page="staffing"),
            "hero": HeroSection.objects.create(division="main", title="Welcome"),
            "stat": Stat.objects.create(value="10", label="Students"),
            "feature": Feature.objects.create(title="Good trainers"),
            "process": ProcessStep.objects.create(division="staffing", title="Source"),
        }

    def setUp(self):
        self.client.force_login(self.boss)

    def form_data(self, name, *args, query=""):
        """What the browser sends when admin opens a form and clicks Save."""
        form = self.client.get(url(name, *args) + query).context["form"]
        data = {}
        for field in form:
            value = field.value()
            if value is None or value is False or field.widget_type == "clearablefile":
                continue
            data[field.name] = field.field.widget.format_value(value)
            if isinstance(data[field.name], list):
                data[field.name] = data[field.name][0]
            if field.widget_type == "checkbox":
                data[field.name] = "on"
        return {key: value for key, value in data.items() if value is not None}


class AllPagesTests(SectionsTestCase):
    def test_every_section_has_test_data_and_a_menu_link(self):
        keys = {section.section for text, section in SECTIONS}
        self.assertEqual(keys, set(self.items))
        in_menu = {key for title, icon, links in MENU for label, key in links}
        self.assertEqual(in_menu, keys | {"settings"})

    def test_every_page_opens(self):
        for text, section in SECTIONS:
            key, pk = section.section, self.items[section.section].pk
            pages = [url(f"{key}_list"), url(f"{key}_edit", pk)]
            pages.append(url(f"{key}_list") + "?q=zzz")
            if section.can_add:
                pages.append(url(f"{key}_add"))
            if section.can_delete:
                pages.append(url(f"{key}_delete", pk))
            for page in pages:
                with self.subTest(page=page):
                    self.assertEqual(self.client.get(page).status_code, 200)
            rows = self.client.get(url(f"{key}_list")).context["rows"]
            self.assertTrue(rows, key)

    def test_every_filter_works(self):
        for text, section in SECTIONS:
            page = url(f"{section.section}_list")
            for box in self.client.get(page).context["filters"]:
                for value, label in box["choices"]:
                    with self.subTest(page=page, filter=box["name"], value=value):
                        found = self.client.get(page, {box["name"]: value})
                        self.assertEqual(found.status_code, 200)

    def test_every_form_saves_without_changes(self):
        for text, section in SECTIONS:
            key, pk = section.section, self.items[section.section].pk
            if key == "course":
                continue  # has modules, tested in test_training.py
            with self.subTest(section=key):
                data = self.form_data(f"{key}_edit", pk)
                page = self.client.post(url(f"{key}_edit", pk), data)
                errors = page.context["form"].errors if page.context else ""
                self.assertEqual(page.status_code, 302, errors)

    def test_only_admin_can_open_or_change_anything(self):
        for role in ["student", "client", "trainer"]:
            self.client.force_login(User.objects.filter(role=role).first())
            for pattern in self.all_urls():
                with self.subTest(role=role, page=pattern):
                    self.assertEqual(self.client.get(pattern).status_code, 403)
                    self.assertEqual(self.client.post(pattern).status_code, 403)
        self.client.logout()
        for pattern in self.all_urls():
            with self.subTest(page=pattern):
                self.assertEqual(self.client.post(pattern).status_code, 302)
                self.assertIn("login", self.client.post(pattern).url)

    def all_urls(self):
        urls = [
            url("settings_list"),
            url("payment_receipt", self.items["payment"].pk),
        ]
        for text, section in SECTIONS:
            key, pk = section.section, self.items[section.section].pk
            urls += [url(f"{key}_list"), url(f"{key}_edit", pk)]
            urls += [url(f"{key}_add")] if section.can_add else []
            urls += [url(f"{key}_delete", pk)] if section.can_delete else []
            urls += [url(f"{key}_toggle", pk)] if section.can_toggle else []
            urls += [url(f"{key}_action", pk, name) for name in section.actions]
        return urls


class RulesTests(SectionsTestCase):
    def test_enrol_from_a_batch_link(self):
        user = User.objects.create_user("new@x.com", PASSWORD)
        student = StudentProfile.objects.create(user=user)
        batch = self.items["batch"]
        data = self.form_data("enrollment_add", query=f"?batch={batch.pk}")
        self.assertEqual(str(data["batch"]), str(batch.pk))
        self.client.post(url("enrollment_add"), {**data, "student": student.pk})
        self.assertEqual(student.enrollments.get().fee, 40000)

    def test_full_batch_is_rejected(self):
        Batch.objects.update(capacity=1)
        user = User.objects.create_user("new@x.com", PASSWORD)
        student = StudentProfile.objects.create(user=user)
        data = {
            "student": student.pk,
            "batch": self.items["batch"].pk,
            "discount": 0,
            "status": "active",
        }
        page = self.client.post(url("enrollment_add"), data)
        self.assertContains(page, "This batch is full.")

    def test_record_payment_and_open_receipt(self):
        data = {
            "enrollment": self.items["enrollment"].pk,
            "amount": "5000",
            "method": "upi",
            "reference_number": "UPI123",
            "status": "paid",
        }
        self.client.post(url("payment_add"), data)
        payment = Payment.objects.get(reference_number="UPI123")
        self.assertEqual(payment.recorded_by, self.boss)
        receipt = self.client.get(url("payment_receipt", payment.pk))
        for text in [payment.receipt_number, "₹5,000.00", "₹25,000.00", "UPI123"]:
            self.assertContains(receipt, text)

        page = self.client.post(url("payment_add"), {**data, "amount": "25001"})
        self.assertContains(page, "is left to pay")

    def test_paid_payment_is_locked(self):
        payment = self.items["payment"]
        self.client.post(
            url("payment_edit", payment.pk), {"status": "refunded", "amount": "1"}
        )
        payment.refresh_from_db()
        self.assertEqual((payment.amount, payment.status), (10000, "refunded"))
        page = self.client.get(url("payment_receipt", payment.pk))
        self.assertEqual(page.status_code, 404)

    def test_online_payment_note_can_change_when_the_fee_is_fully_paid(self):
        enrollment = self.items["enrollment"]
        online = Payment.objects.create(
            enrollment=enrollment, amount=40000, method="razorpay"
        )
        page = self.client.post(
            url("payment_edit", online.pk), {"note": "Not used", "status": "paid"}
        )
        self.assertEqual(page.status_code, 302)
        online.refresh_from_db()
        self.assertEqual((online.note, online.status), ("Not used", "pending"))

    def test_add_student_makes_a_login(self):
        data = {
            "first_name": "Sita",
            "email": "Sita@X.com",
            "password": PASSWORD,
            "can_log_in": "on",
            "experience_years": "0",
        }
        for wrong in [{"password": ""}, {"password": "123"}, {"email": "S@x.com"}]:
            with self.subTest(wrong=wrong):
                page = self.client.post(url("student_add"), {**data, **wrong})
                self.assertIn(next(iter(wrong)), page.context["form"].errors)
        self.client.post(url("student_add"), data)
        user = User.objects.get(email="sita@x.com")
        self.assertTrue(user.is_student and user.check_password(PASSWORD))
        self.assertFalse(user.is_staff or user.is_superuser)

        # Empty password keeps the old one. The login can be stopped.
        pk = user.student_profile.pk
        self.client.post(
            url("student_edit", pk), {**data, "password": "", "can_log_in": ""}
        )
        user.refresh_from_db()
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.is_active)

        self.client.post(url("student_delete", pk))
        self.assertFalse(User.objects.filter(pk=user.pk).exists())

    def test_student_with_enrolment_is_not_deleted(self):
        pk = self.items["student"].pk
        page = self.client.post(url("student_delete", pk), follow=True)
        self.assertContains(page, "cannot be deleted")
        self.assertTrue(User.objects.filter(student_profile=pk).exists())

    def test_approve_company_only_when_needed(self):
        company = self.items["client"]
        ClientProfile.objects.update(approval_status="pending")
        self.client.post(url("client_action", company.pk, "approve"))
        company.refresh_from_db()
        self.assertTrue(company.is_approved)
        self.client.post(url("client_action", company.pk, "reject"))
        company.refresh_from_db()
        self.assertTrue(company.is_approved)
        page = self.client.post(url("client_action", company.pk, "wrong"))
        self.assertEqual(page.status_code, 404)

    def test_hidden_banner_cannot_be_shown_if_another_is_active(self):
        hidden = HeroSection.objects.create(
            division="main", title="New", is_active=False
        )
        page = self.client.post(url("hero_toggle", hidden.pk), follow=True)
        self.assertContains(page, "already has an active hero")
        hidden.refresh_from_db()
        self.assertFalse(hidden.is_active)

    def test_admin_cannot_change_a_visitor_message(self):
        enquiry = self.items["enquiry"]
        data = {"status": "closed", "message": "Changed"}
        self.client.post(url("enquiry_edit", enquiry.pk), data)
        enquiry.refresh_from_db()
        self.assertEqual((enquiry.status, enquiry.message), ("closed", "Hello"))

    def test_visitor_message_is_shown_safely(self):
        enquiry = Enquiry.objects.create(
            name="<b>x</b>", email="a@x.com", message="<script>alert(1)</script>"
        )
        for page in [url("enquiry_list"), url("enquiry_edit", enquiry.pk)]:
            html = self.client.get(page).content.decode()
            self.assertNotIn("<script>alert(1)", html)
            self.assertNotIn("<b>x</b>", html)

    def test_site_settings_save(self):
        data = self.form_data("settings_list")
        page = self.client.post(
            url("settings_list"), {**data, "phone": "9876543210"}, follow=True
        )
        self.assertContains(page, "is saved")
        self.assertEqual(SiteSettings.load().phone, "9876543210")

    def test_placement_list_has_only_free_selected_candidates(self):
        choices = self.client.get(url("placement_add")).context["form"]["application"]
        self.assertFalse(choices.field.queryset.exists())


class AdminAccountsTests(SectionsTestCase):
    def add_admin(self):
        data = {
            "first_name": "Asha",
            "email": "asha@x.com",
            "password": PASSWORD,
            "is_active": "on",
        }
        self.client.post(url("admin_add"), data)
        return User.objects.get(email="asha@x.com")

    def test_new_admin_can_use_dashboard_but_not_the_admins_page(self):
        asha = self.add_admin()
        self.assertTrue(asha.is_admin)
        self.assertFalse(asha.is_superuser or asha.is_staff)
        self.client.force_login(asha)
        home = self.client.get(url("home"))
        self.assertEqual(home.status_code, 200)
        self.assertNotContains(home, url("admin_list"))
        for page in [
            url("admin_list"),
            url("admin_add"),
            url("admin_edit", self.boss.pk),
            url("admin_delete", self.boss.pk),
        ]:
            self.assertEqual(self.client.get(page).status_code, 403)
            self.assertEqual(self.client.post(page).status_code, 403)

    def test_main_admin_cannot_lock_or_delete_self(self):
        data = {"email": "boss@x.com", "password": "New-strong-pass-9"}
        self.client.post(url("admin_edit", self.boss.pk), data)
        self.boss.refresh_from_db()
        self.assertTrue(self.boss.is_active and self.boss.is_superuser)
        self.assertTrue(self.boss.check_password("New-strong-pass-9"))
        self.assertEqual(self.client.get(url("home")).status_code, 200)

        page = self.client.post(url("admin_delete", self.boss.pk), follow=True)
        self.assertContains(page, "cannot delete your own account")
