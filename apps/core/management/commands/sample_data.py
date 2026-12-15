"""
Adds sample students, companies, batches and payments, to see how it all works.

Add:    python manage.py sample_data
Remove: python manage.py sample_data --remove
Jobs:   python manage.py sample_data --jobs    (only more sample jobs)

Only for your own computer. Every sample person has an email that ends with
@sample.example, and nobody can log in with it.
"""
from datetime import time, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import ProtectedError
from django.utils import timezone

from apps.accounts.models import ClientProfile, StudentProfile, TrainerProfile, User
from apps.core.models import Enquiry
from apps.payments.models import Payment
from apps.placements.models import Application, Interview, JobOpening, Placement
from apps.services.models import DigitalService, QuoteRequest
from apps.staffing.models import HiringRequest, Industry, StaffingService
from apps.training.models import (
    Batch,
    ClassRecord,
    ClassSession,
    Course,
    DemoBooking,
    Enrollment,
)

SAMPLE = "@sample.example"
# title, about, skills, place, type, work mode, experience, salary, industry
JOBS = [
    ("Java Developer", "Build the programs that run a bank.", "Java, Spring Boot, SQL",
     "Bengaluru", "permanent", "hybrid", (1, 3), (450000, 800000), "Banking"),
    ("Digital Marketing Executive", "Plan and run ads for our online store.",
     "SEO, Google Ads, Canva", "Hyderabad", "permanent", "office", (0, 2),
     (240000, 400000), "Retail"),
    ("Software Tester", "Test our app and report the problems you find.",
     "Manual Testing, Selenium, SQL", "Chennai", "contract", "hybrid", (1, 4),
     (350000, 600000), "IT"),
    ("Data Analyst Intern", "Learn to turn numbers into simple reports.",
     "Excel, SQL, Power BI", "Hyderabad", "internship", "remote", (0, 1),
     (120000, 180000), "IT"),
    ("Store Manager", "Lead a team of 12 people in our new store.",
     "Team work, Billing, English", "Vijayawada", "permanent", "office", (3, 6),
     (360000, 540000), "Retail"),
    ("UI/UX Designer", "Design screens that people understand at once.",
     "Figma, Wireframes, Research", "Pune", "contract_to_hire", "remote", (2, 5),
     (600000, 900000), "IT"),
    ("Front Office Assistant", "Welcome patients and plan their visits.",
     "English, Telugu, MS Office", "Hyderabad", "temporary", "office", (0, 2),
     (180000, 260000), "Healthcare"),
    ("DevOps Engineer", "Keep our systems fast, safe and always on.",
     "AWS, Docker, Linux", "Bengaluru", "permanent", "remote", (3, 7),
     (900000, 1600000), "Telecom"),
]
PHONE = "0000000000"


class Command(BaseCommand):
    help = "Adds sample data for testing. Use --remove to delete it."

    def add_arguments(self, parser):
        parser.add_argument("--remove", action="store_true", help="Delete sample data")
        parser.add_argument("--jobs", action="store_true", help="Add sample jobs only")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Sample data is not allowed on the live website.")
        try:
            with transaction.atomic():
                if options["remove"]:
                    self.remove()
                elif options["jobs"]:
                    self.add_jobs()
                    self.stdout.write(self.style.SUCCESS("Done. Sample jobs are added."))
                else:
                    self.add()
        except ProtectedError:
            raise CommandError(
                "Nothing was removed. Some real data uses a sample item. "
                "For example, a real student is in a sample batch."
            )

    # ---------- Add ----------

    def person(self, role, first_name, number):
        return User.objects.create_user(
            f"{role}{number}{SAMPLE}",
            first_name=first_name,
            last_name="(Sample)",
            phone=PHONE,
            role=role,
        )

    def add(self):
        if User.objects.filter(email__endswith=SAMPLE).exists():
            raise CommandError("Sample data is already there.")
        needed = [Course, StaffingService, Industry, DigitalService]
        if not all(model.objects.exists() for model in needed):
            raise CommandError("Run this first: python manage.py add_content")

        self.today = timezone.localdate()
        self.now = timezone.now()
        students = self.add_training()
        self.add_staffing(students)
        self.add_services()
        Enquiry.objects.create(
            name="Kiran (Sample)",
            email=f"visitor1{SAMPLE}",
            phone=PHONE,
            division="training",
            message="I want to know about weekend classes.",
        )
        Enquiry.objects.create(
            name="Latha (Sample)",
            email=f"visitor2{SAMPLE}",
            phone=PHONE,
            division="staffing",
            message="Can you find 10 people for our store?",
            status="contacted",
        )
        self.stdout.write(self.style.SUCCESS("Done. Sample data is added."))

    def add_training(self):
        trainers = [
            TrainerProfile.objects.create(
                user=self.person("trainer", name, number),
                specialization=skill,
                experience_years=years,
            )
            for number, (name, skill, years) in enumerate(
                [("Anil", "Python", 8), ("Meena", "Testing", 5)], start=1
            )
        ]
        students = [
            StudentProfile.objects.create(
                user=self.person("student", name, number),
                qualification=qualification,
                skills=skills,
                city=city,
                passing_year=2026,
            )
            for number, (name, qualification, skills, city) in enumerate(
                [
                    ("Ravi", "B.Tech CSE", "Python, Django, SQL", "Hyderabad"),
                    ("Sita", "B.Sc", "Python, HTML, CSS", "Vijayawada"),
                    ("Imran", "MCA", "Manual Testing, SQL", "Hyderabad"),
                    ("Divya", "B.Com", "Excel, English", "Chennai"),
                    ("John", "B.Tech ECE", "Java, SQL", "Bengaluru"),
                ],
                start=1,
            )
        ]

        def batch(course, name, trainer, start, status, fee):
            return Batch.objects.create(
                course=Course.objects.filter(name=course).first()
                or Course.objects.first(),
                name=f"Sample {name}",
                trainer=trainer,
                mode="online",
                start_date=self.today + timedelta(days=start),
                start_time=time(9, 0),
                end_time=time(11, 0),
                days="Monday to Friday",
                capacity=20,
                fee=fee,
                status=status,
            )

        python = batch("Python Full Stack", "Morning", trainers[0], -60, "ongoing", 40000)
        testing = batch("Software Testing", "Morning", trainers[1], 15, "upcoming", 20000)

        def enrol(student, batch, status, discount=0, payments=()):
            enrollment = Enrollment.objects.create(
                student=student, batch=batch, status=status, discount=discount
            )
            for amount, method, state, days_ago in payments:
                Payment.objects.create(
                    enrollment=enrollment,
                    amount=amount,
                    method=method,
                    status=state,
                    reference_number="" if method == "cash" else "SAMPLE",
                    paid_at=(
                        self.now - timedelta(days=days_ago) if state == "paid" else None
                    ),
                )

        enrol(
            students[0],
            python,
            "active",
            discount=5000,
            payments=[(20000, "upi", "paid", 45), (15000, "cash", "paid", 0)],
        )
        enrol(students[1], python, "active", payments=[(10000, "bank", "paid", 0)])
        enrol(students[2], testing, "active", payments=[(5000, "cheque", "pending", 0)])
        enrol(students[3], testing, "pending")

        # Ravi came to both classes. Sita missed the second one.
        for days_ago, title, topics, sita in [
            (3, "Python variables", "Numbers\nText\nVariables", "present"),
            (1, "Python loops", "For loop\nWhile loop\nPractice", "absent"),
        ]:
            lesson = ClassSession.objects.create(
                batch=python,
                title=title,
                topics=topics,
                class_date=self.today - timedelta(days=days_ago),
            )
            for enrollment in python.enrollments.all():
                is_sita = enrollment.student == students[1]
                ClassRecord.objects.create(
                    class_session=lesson,
                    enrollment=enrollment,
                    attendance=sita if is_sita else "present",
                )

        for number, (name, status) in enumerate(
            [("Asha (Sample)", "new"), ("Vikram (Sample)", "scheduled")], start=1
        ):
            DemoBooking.objects.create(
                course=python.course,
                name=name,
                email=f"demo{number}{SAMPLE}",
                phone=PHONE,
                status=status,
                scheduled_at=(
                    self.now + timedelta(days=2) if status == "scheduled" else None
                ),
            )
        return students

    def add_staffing(self, students):
        clients = [
            ClientProfile.objects.create(
                user=self.person("client", name, number),
                company_name=f"{company} (Sample)",
                contact_designation="HR Manager",
                industry=Industry.objects.filter(name=industry).first(),
                approval_status=status,
            )
            for number, (name, company, industry, status) in enumerate(
                [
                    ("Priya", "Sun Software", "IT", "approved"),
                    ("Rahul", "City Stores", "Retail", "approved"),
                    ("Neha", "Care Clinic", "Healthcare", "pending"),
                ],
                start=1,
            )
        ]
        service = StaffingService.objects.first()
        request = HiringRequest.objects.create(
            client=clients[0],
            service=service,
            job_title="Python Developer",
            positions=2,
            description="Build and test web applications.",
            skills_required="Python, Django, SQL",
            location="Hyderabad",
            status="source",
        )
        HiringRequest.objects.create(
            client=clients[1],
            service=service,
            job_title="Store Assistant",
            positions=10,
            description="Help customers in the store.",
            location="Chennai",
        )
        job = JobOpening.objects.create(
            client=clients[0],
            hiring_request=request,
            title="Python Developer",
            description="Build and test web applications.",
            skills_required="Python, Django, SQL",
            location="Hyderabad",
            positions=2,
            min_salary=300000,
            max_salary=500000,
            last_date=self.today + timedelta(days=30),
            status="open",
        )
        statuses = ["selected", "interview", "applied"]
        chosen = [students[4], students[1], students[2]]
        applications = [
            Application.objects.create(job=job, student=student, status=status)
            for student, status in zip(chosen, statuses)
        ]
        Interview.objects.create(
            application=applications[0],
            round_name="Technical",
            scheduled_at=self.now - timedelta(days=5),
            status="completed",
            result="passed",
        )
        Interview.objects.create(
            application=applications[1],
            round_name="Technical",
            scheduled_at=self.now + timedelta(days=3),
        )
        Placement.objects.create(
            application=applications[0],
            salary=400000,
            offer_date=self.today - timedelta(days=2),
            joining_date=self.today,
            status="joined",
        )

        self.add_jobs()

    def add_jobs(self):
        """More open jobs, so the Jobs page has many doors. Safe to run again."""
        client = ClientProfile.objects.filter(
            user__email__endswith=SAMPLE, approval_status="approved"
        ).first()
        if not client:
            raise CommandError("Run this first: python manage.py sample_data")
        for title, about, skills, place, kind, mode, years, pay, industry in JOBS:
            JobOpening.objects.get_or_create(
                client=client,
                title=title,
                defaults={
                    "description": about,
                    "skills_required": skills,
                    "location": place,
                    "job_type": kind,
                    "work_mode": mode,
                    "min_experience": years[0],
                    "max_experience": years[1],
                    "min_salary": pay[0],
                    "max_salary": pay[1],
                    "industry": Industry.objects.filter(name=industry).first(),
                    "last_date": timezone.localdate() + timedelta(days=45),
                    "status": "open",
                },
            )

    def add_services(self):
        service = DigitalService.objects.first()
        for number, (name, title, status, price) in enumerate(
            [
                ("Farah (Sample)", "Website for a bakery", "new", None),
                ("George (Sample)", "Online shop for clothes", "in_progress", 50000),
            ],
            start=1,
        ):
            quote = QuoteRequest.objects.create(
                service=service,
                name=name,
                email=f"quote{number}{SAMPLE}",
                phone=PHONE,
                project_title=title,
                description="This is a sample request.",
                status=status,
                quoted_amount=price,
            )
            if price:
                Payment.objects.create(
                    quote_request=quote, amount=20000, method="cash", status="paid"
                )

    # ---------- Remove ----------

    def remove(self):
        """Delete in this order, because some items protect others."""
        end = SAMPLE
        groups = [
            Payment.objects.filter(enrollment__student__user__email__endswith=end),
            Payment.objects.filter(quote_request__email__endswith=end),
            Placement.objects.filter(application__student__user__email__endswith=end),
            Application.objects.filter(student__user__email__endswith=end),
            JobOpening.objects.filter(client__user__email__endswith=end),
            HiringRequest.objects.filter(client__user__email__endswith=end),
            QuoteRequest.objects.filter(email__endswith=end),
            Enrollment.objects.filter(student__user__email__endswith=end),
            ClassSession.objects.filter(
                batch__name__startswith="Sample ",
                batch__trainer__user__email__endswith=end,
            ),
            Batch.objects.filter(
                name__startswith="Sample ", trainer__user__email__endswith=end
            ),
            DemoBooking.objects.filter(email__endswith=end),
            Enquiry.objects.filter(email__endswith=end),
            User.objects.filter(email__endswith=end),
        ]
        for group in groups:
            group.delete()
        self.stdout.write(self.style.SUCCESS("Done. Sample data is removed."))
