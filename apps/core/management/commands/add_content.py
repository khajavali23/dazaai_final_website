"""
Adds the starting content of Dzaaai: departments, services, courses and steps.

Run: python manage.py add_content

It is safe to run again. It adds only what is missing, and never changes
something that admin already edited.
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.core.models import Division, Feature, HeroSection, ProcessStep
from apps.services.models import DigitalService, ServiceCategory
from apps.staffing.models import Industry, StaffingService
from apps.training.models import Course, CourseCategory, TrainingService

INDUSTRIES = [
    "IT",
    "Banking",
    "Healthcare",
    "Manufacturing",
    "Retail",
    "Telecom",
    "BPO",
    "Education",
    "Logistics",
    "Real Estate",
]

STAFFING_SERVICES = [
    ("Permanent Staffing", "Full-time people for your company."),
    ("Contract Staffing", "Skilled people for a fixed time."),
    ("Contract-to-Hire", "Work with a person first, then hire them."),
    ("Temporary / Seasonal Staffing", "Extra people for busy months."),
    ("IT Staffing", "Developers, testers, cloud and support people."),
    ("Non-IT Staffing", "People for sales, HR, finance, operations and more."),
    ("Executive Search", "Senior managers and leaders."),
    ("Bulk Hiring", "Many people in a short time."),
    ("RPO", "We run your hiring work for you."),
    ("Payroll & Compliance", "Salary and legal work for your staff."),
    ("Training & Upskilling", "New skills for the people in your company."),
    ("Remote / Offshore Staffing", "People who work for you from other places."),
]

# category: [(course, short description)]
COURSES = {
    "Programming": [
        ("Full Stack Java", "Build complete web applications with Java."),
        ("Python Full Stack", "Build complete web applications with Python."),
    ],
    "Data": [
        ("Data Science & AI/ML", "Learn to find answers in data and build AI models."),
        ("Data Analytics", "Turn data into clear reports and decisions."),
    ],
    "Cloud & DevOps": [
        ("Cloud", "Run applications on cloud platforms."),
        ("DevOps", "Build, test and release software automatically."),
    ],
    "Testing & Security": [
        ("Software Testing", "Find problems in software before users do."),
        ("Cyber Security", "Protect computers, networks and data."),
    ],
    "Business Software": [
        ("Salesforce & SAP", "Work with software that big companies use."),
    ],
    "Design & Marketing": [
        ("UI/UX", "Design apps and websites that are easy to use."),
        ("Digital Marketing", "Promote a business online."),
    ],
    "Professional Skills": [
        ("HR & Soft Skills", "Learn HR work, speaking and teamwork."),
    ],
}

TRAINING_SERVICES = [
    ("Online & Classroom Training", "Learn from home or in our classroom."),
    ("Corporate Training", "Training for the staff of a company."),
    ("Campus Training", "Training for college students."),
    ("Internship & Live Projects", "Practise on real projects."),
    ("Resume & Mock Interviews", "Prepare your resume and practise interviews."),
    ("Placement Assistance", "Help to find a job after your course."),
]

DIGITAL_SERVICES = {
    "Web Development": [
        ("Business Website", "A website for your company."),
        ("E-commerce Website", "Sell your products online."),
    ],
    "App Development": [
        ("Mobile App", "An app for your customers or your team."),
    ],
    "Video Creation": [
        ("Promotional Video", "A short video about your business."),
    ],
}

STEPS = {
    Division.MAIN: [
        ("Train", "Learn a skill with our trainers."),
        ("Certify", "Finish the course and get your certificate."),
        ("Place", "Meet companies that need your skill."),
        ("Grow", "Build your career."),
    ],
    Division.STAFFING: [
        ("Understand", "We learn what kind of people you need."),
        ("Source", "We search for the right people."),
        ("Screen", "We check their skills and experience."),
        ("Submit", "We send you the best candidates."),
        ("Onboard", "We help the selected people to join."),
    ],
    Division.TRAINING: [
        ("Free Demo", "Try a class before you pay."),
        ("Enrol", "Choose a batch and join."),
        ("Learn", "Study with a trainer."),
        ("Build Projects", "Practise on real projects."),
        ("Get Placed", "Apply for jobs with our help."),
    ],
    Division.SERVICES: [
        ("Request", "Tell us what you need."),
        ("Quote", "We send you a price."),
        ("Build", "We do the work."),
        ("Deliver", "You get the finished project."),
    ],
}

FEATURES = [
    ("Training and jobs together", "Learn a skill, then apply to our client companies."),
    ("Try before you join", "Every course starts with a free demo."),
    ("One team for your business", "Staff, training, websites, apps and videos."),
]

HEROES = [
    (Division.MAIN, "Train. Certify. Place. Grow.", "Staffing, training and digital services from one team."),
    (Division.STAFFING, "Find the right people for your company", "From one person to bulk hiring."),
    (Division.TRAINING, "Learn a skill and start your career", "Online and classroom courses with placement help."),
    (Division.SERVICES, "Websites, apps and videos for your business", "Tell us your idea and get a quote."),
    (Division.JOBS, "Open the door to your next job", "Make your profile once. Then apply to every job."),
    (Division.ABOUT, "We help people and companies grow", "The next chapter is yours"),
    (Division.CONTACT, "Let's talk", "Write us a letter"),
]


class Command(BaseCommand):
    help = "Adds the starting content: services, industries, courses and steps."

    @transaction.atomic
    def handle(self, *args, **options):
        self.added = 0

        for order, name in enumerate(INDUSTRIES, start=1):
            self.add(Industry, {"name": name}, display_order=order)
        self.add_list(StaffingService, STAFFING_SERVICES)
        self.add_list(TrainingService, TRAINING_SERVICES)

        # Hidden until admin adds the real fee and duration.
        for order, (name, courses) in enumerate(COURSES.items(), start=1):
            category = self.add(CourseCategory, {"name": name}, display_order=order)
            self.add_list(
                Course,
                courses,
                category=category,
                duration="Not added yet",
                fee=0,
                is_active=False,
            )

        # Hidden until admin checks the services and adds prices.
        for order, (name, services) in enumerate(DIGITAL_SERVICES.items(), start=1):
            category = self.add(ServiceCategory, {"name": name}, display_order=order)
            self.add_list(DigitalService, services, category=category, is_active=False)

        for division, steps in STEPS.items():
            for order, (title, text) in enumerate(steps, start=1):
                self.add(
                    ProcessStep,
                    {"division": division, "title": title},
                    description=text,
                    display_order=order,
                )
        for order, (title, text) in enumerate(FEATURES, start=1):
            self.add(Feature, {"title": title}, description=text, display_order=order)
        for division, title, text in HEROES:
            if not HeroSection.objects.filter(division=division).exists():
                self.add(HeroSection, {"division": division}, title=title, subtitle=text)

        self.stdout.write(self.style.SUCCESS(f"Done. {self.added} items added."))

    def add(self, model, find, **values):
        """Add one item, only if it is not there."""
        item, is_new = model.objects.get_or_create(**find, defaults=values)
        self.added += is_new
        return item

    def add_list(self, model, items, **values):
        for order, (name, text) in enumerate(items, start=1):
            self.add(
                model,
                {"name": name},
                short_description=text,
                display_order=order,
                **values,
            )
