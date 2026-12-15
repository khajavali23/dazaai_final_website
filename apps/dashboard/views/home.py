"""Overview page: money, counts, new work and the start guide."""
from decimal import Decimal

from django.db.models import F, Sum
from django.urls import reverse
from django.utils import timezone
from django.views.generic import TemplateView

from apps.accounts.models import ClientProfile, StudentProfile
from apps.core.models import Division, Enquiry, ProcessStep, SiteSettings
from apps.payments.models import Payment
from apps.placements.models import JobOpening, Placement
from apps.services.models import DigitalService, QuoteRequest
from apps.staffing.models import HiringRequest, StaffingService
from apps.training.models import Batch, Course, CourseCategory, DemoBooking, Enrollment

from .base import DashboardMixin


def add_up(queryset, expression):
    """Sum of a column. Gives 0 when there are no rows."""
    return queryset.aggregate(total=Sum(expression))["total"] or Decimal("0")


class HomeView(DashboardMixin, TemplateView):
    """First page of the dashboard: main numbers and new work."""

    template_name = "backend/home.html"
    section = "home"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["money"] = self.get_money()
        context["divisions"] = self.get_divisions()
        context["tasks"] = self.get_tasks()
        context["waiting"] = sum(task["count"] for task in context["tasks"])
        context["steps"] = self.get_steps()
        context["steps_done"] = sum(step["done"] for step in context["steps"])
        context["recent_payments"] = Payment.objects.paid().select_related(
            "enrollment__student__user", "enrollment__batch__course", "quote_request"
        ).order_by("-paid_at")[:5]
        context["recent_enrollments"] = Enrollment.objects.select_related(
            "student__user", "batch__course"
        )[:5]
        return context

    def get_money(self):
        month_start = timezone.localtime().replace(
            day=1, hour=0, minute=0, second=0, microsecond=0
        )
        paid = Payment.objects.paid()
        enrollments = Enrollment.objects.holding_seat()
        total_fees = add_up(enrollments, F("fee") - F("discount"))
        fees_paid = add_up(paid.filter(enrollment__in=enrollments), "amount")
        return {
            "this_month": add_up(paid.filter(paid_at__gte=month_start), "amount"),
            "fees_left": total_fees - fees_paid,
        }

    def get_divisions(self):
        """One card for each part of the business."""
        # The steps come from Website > How we work.
        steps = {division: [] for division in Division}
        for step in ProcessStep.objects.active():
            steps[step.division].append(step.title)
        return [
            {
                "title": "Training Institute",
                "icon": "training",
                "flow": steps[Division.TRAINING],
                "numbers": [
                    ("Students", StudentProfile.objects.count()),
                    (
                        "Active enrolments",
                        Enrollment.objects.filter(
                            status=Enrollment.Status.ACTIVE
                        ).count(),
                    ),
                    (
                        "Upcoming batches",
                        Batch.objects.filter(status=Batch.Status.UPCOMING).count(),
                    ),
                ],
            },
            {
                "title": "Staffing Company",
                "icon": "staffing",
                "flow": steps[Division.STAFFING],
                "numbers": [
                    (
                        "Approved companies",
                        ClientProfile.objects.filter(
                            approval_status=ClientProfile.ApprovalStatus.APPROVED
                        ).count(),
                    ),
                    ("Open jobs", JobOpening.objects.open().count()),
                    (
                        "People who joined a job",
                        Placement.objects.filter(
                            status=Placement.Status.JOINED
                        ).count(),
                    ),
                ],
            },
            {
                "title": "Digital Services",
                "icon": "services",
                "flow": steps[Division.SERVICES],
                "numbers": [
                    (
                        "Services on website",
                        DigitalService.objects.active().count(),
                    ),
                    (
                        "Projects in progress",
                        QuoteRequest.objects.filter(
                            status=QuoteRequest.Status.IN_PROGRESS
                        ).count(),
                    ),
                    (
                        "Projects completed",
                        QuoteRequest.objects.filter(
                            status=QuoteRequest.Status.COMPLETED
                        ).count(),
                    ),
                ],
            },
        ]

    def get_tasks(self):
        """New things that wait for admin."""
        tasks = [
            (
                "Students with locked videos",
                StudentProfile.objects.filter(videos_locked=True),
                "dashboard:student_list",
                "videos_locked=True",
            ),
            (
                "Companies to approve",
                ClientProfile.objects.filter(
                    approval_status=ClientProfile.ApprovalStatus.PENDING
                ),
                "dashboard:client_list",
                "approval_status=pending",
            ),
            (
                "New enquiries",
                Enquiry.objects.filter(status=Enquiry.Status.NEW),
                "dashboard:enquiry_list",
                "status=new",
            ),
            (
                "New demo bookings",
                DemoBooking.objects.filter(status=DemoBooking.Status.NEW),
                "dashboard:demo_list",
                "status=new",
            ),
            (
                "New hiring requests",
                HiringRequest.objects.filter(status=HiringRequest.Status.NEW),
                "dashboard:hiring_list",
                "status=new",
            ),
            (
                "New quote requests",
                QuoteRequest.objects.filter(status=QuoteRequest.Status.NEW),
                "dashboard:quote_list",
                "status=new",
            ),
        ]
        return [
            {
                "label": label,
                "count": queryset.count(),
                "url": f"{reverse(url_name)}?{filters}",
            }
            for label, queryset, url_name, filters in tasks
        ]

    def get_steps(self):
        """Guide for a new admin. It disappears when every step is done."""
        site = SiteSettings.load()
        steps = [
            (
                "Add your phone and email",
                "Visitors see these on every page.",
                "dashboard:settings_list",
                bool(site.phone and site.email),
            ),
            (
                "Add a course category",
                "A group of courses, like Programming.",
                "dashboard:category_add",
                CourseCategory.objects.exists(),
            ),
            (
                "Add a course",
                "Name, fee, duration and syllabus.",
                "dashboard:course_add",
                Course.objects.exists(),
            ),
            (
                "Add a batch",
                "Dates, time, trainer and seats for a course.",
                "dashboard:batch_add",
                Batch.objects.exists(),
            ),
            (
                "Add a staffing service",
                "What companies can ask for, like Bulk Hiring.",
                "dashboard:staffing_service_add",
                StaffingService.objects.exists(),
            ),
            (
                "Add a digital service",
                "What you build for clients, like a website.",
                "dashboard:service_add",
                DigitalService.objects.exists(),
            ),
        ]
        if all(done for *rest, done in steps):
            return []
        return [
            {"label": label, "about": about, "url": reverse(url_name), "done": done}
            for label, about, url_name, done in steps
        ]
