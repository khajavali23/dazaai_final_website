from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import ClientProfile, StudentProfile
from apps.core.models import HeroSection

from .models import Application, JobOpening
from .website import experience_text, salary_text


class JobTextTests(SimpleTestCase):
    def test_salary_is_in_lakh(self):
        for low, high, text in (
            (350000, 600000, "₹3.5 to 6 lakh a year"),
            (1000000, None, "From ₹10 lakh a year"),
            (None, 225000, "Up to ₹2.25 lakh a year"),
            (500000, 500000, "₹5 lakh a year"),
            (None, None, ""),
        ):
            with self.subTest(text):
                job = JobOpening(min_salary=low, max_salary=high)
                self.assertEqual(salary_text(job), text)

    def test_experience(self):
        for low, high, text in (
            (0, None, "Freshers can apply"), (0, 0, "Freshers"), (2, None, "2+ years"),
            (1, 3, "1 to 3 years"), (4, 4, "4 years"),
        ):
            with self.subTest(text):
                job = JobOpening(min_experience=low, max_experience=high)
                self.assertEqual(experience_text(job), text)


class JobsPageTests(TestCase):
    """The public Jobs page: Open the Door."""

    def setUp(self):
        self.company = ClientProfile.objects.create(
            user=self.make_user("client"), company_name="Secret Company",
            approval_status="approved",
        )

    def make_user(self, role):
        return get_user_model().objects.create_user(f"{role}@x.com", role=role)

    def make_job(self, title="Python Developer", **extra):
        data = {"client": self.company, "description": "Build apps", "status": "open"}
        return JobOpening.objects.create(title=title, **{**data, **extra})

    def test_page_shows_only_open_jobs_and_hides_the_company(self):
        job = self.make_job(skills_required="Python, Django", location="Hyderabad")
        self.make_job("Draft Job", status="draft")
        self.make_job("Late Job", last_date=timezone.localdate() - timedelta(days=1))
        HeroSection.objects.create(division="jobs", title="Find your door")
        page = self.client.get("/jobs/")
        self.assertTemplateUsed(page, "frontend/jobs.html")
        for text in ("Python Developer", "Django", "Hyderabad", "Find your door", "1 open job<",
                     f'id="{job.slug}"', reverse("placements:student_apply", args=[job.slug])):
            self.assertContains(page, text)
        for text in ("Draft Job", "Late Job", "Secret Company", "data-chip"):
            self.assertNotContains(page, text)

    def test_filters_show_only_when_they_help(self):
        self.make_job()
        self.make_job("Tester", job_type="contract")
        page = self.client.get("/jobs/")
        self.assertContains(page, 'data-chip="Contract"')
        self.assertNotContains(page, 'data-chip="Office"')

    def test_apply_button_for_each_person(self):
        job = self.make_job()
        apply_url = reverse("placements:student_apply", args=[job.slug])
        self.client.force_login(self.company.user)
        self.assertNotContains(self.client.get("/jobs/"), apply_url)
        student = StudentProfile.objects.create(user=self.make_user("student"))
        self.client.force_login(student.user)
        self.assertContains(self.client.get("/jobs/"), apply_url)
        Application.objects.create(job=job, student=student)
        page = self.client.get("/jobs/")
        self.assertNotContains(page, apply_url)
        self.assertContains(page, reverse("placements:student_applications"))

    def test_page_opens_without_jobs(self):
        self.assertContains(self.client.get("/jobs/"), "There are no open jobs now.")
