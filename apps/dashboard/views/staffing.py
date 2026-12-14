"""Staffing Company: services, industries, hiring requests, jobs and placements."""
from django.db.models import Count

from apps.accounts.models import ClientProfile, StudentProfile
from apps.core.display import (
    badge,
    choice,
    day,
    file_link,
    link,
    moment,
    show_badge,
    show_time,
    table,
)
from apps.placements.models import Application, Interview, JobOpening, Placement
from apps.staffing.models import HiringRequest, Industry, StaffingService

from ..display import add_link, page_url
from ..forms import PlacementForm
from .base import ContentSection, Section

STUDENT_SEARCH = [
    "student__user__first_name",
    "student__user__last_name",
    "student__user__email",
    "student__user__phone",
]


class StaffingServiceSection(ContentSection):
    model = StaffingService
    section = "staffing_service"
    title = "Staffing services"
    one = "staffing service"
    about = "What companies can ask for, like Permanent, Contract or Bulk Hiring."
    columns = [
        ("Name", "name"),
        ("Short description", "short_description"),
        ("Order", "display_order"),
    ]
    search_fields = ["name", "short_description"]
    fields = [
        "name",
        "short_description",
        "description",
        "icon",
        "image",
        "display_order",
        "is_active",
    ]


class IndustrySection(ContentSection):
    model = Industry
    section = "industry"
    title = "Industries"
    one = "industry"
    about = "Industries you serve, like IT, Banking or Healthcare."
    columns = [("Name", "name"), ("Order", "display_order")]
    search_fields = ["name"]
    fields = ["name", "description", "icon", "display_order", "is_active"]


class HiringSection(Section):
    model = HiringRequest
    queryset = HiringRequest.objects.select_related("client", "service")
    section = "hiring"
    title = "Hiring requests"
    one = "hiring request"
    about = "Companies ask you to find people. Move each one step by step."
    columns = [
        ("Job", "job_title"),
        ("Company", "client"),
        ("Service", "service"),
        ("People", "positions"),
        ("Needed by", day("needed_by")),
        ("Status", badge()),
    ]
    search_fields = ["job_title", "client__company_name", "skills_required", "location"]
    filters = ["status", "service"]
    fields = [
        "client",
        "service",
        "industry",
        "job_title",
        "positions",
        "description",
        "skills_required",
        "location",
        "work_mode",
        "min_experience",
        "max_experience",
        "min_salary",
        "max_salary",
        "needed_by",
        "status",
        "admin_note",
    ]
    prefill = ["client"]
    needs = [
        (ClientProfile, "client", "Add a company first. Then add its request."),
        (StaffingService, "staffing_service", "Add a staffing service first."),
    ]

    def get_related(self, request):
        return [
            table(
                "Job openings for this request",
                ["Job", "Location", "Status"],
                [
                    (
                        page_url("job", "edit", job.pk),
                        [job.title, job.location, show_badge(job)],
                    )
                    for job in request.job_openings.all()
                ],
                add=(
                    "Add a job opening",
                    add_link("job", client=request.client_id, hiring_request=request.pk),
                ),
            )
        ]


class JobSection(Section):
    model = JobOpening
    queryset = JobOpening.objects.select_related("client").annotate(
        application_count=Count("applications")
    )
    section = "job"
    title = "Job openings"
    one = "job opening"
    about = "Jobs that students can apply for. Only approved companies can open a job."
    columns = [
        ("Job", "title"),
        ("Company", "client"),
        ("Type", choice("job_type")),
        ("Applications", "application_count"),
        ("Last date", day("last_date")),
        ("Status", badge()),
    ]
    search_fields = ["title", "client__company_name", "skills_required", "location"]
    filters = ["status", "job_type"]
    fields = [
        "client",
        "hiring_request",
        "industry",
        "title",
        "description",
        "skills_required",
        "job_type",
        "work_mode",
        "location",
        "positions",
        "min_experience",
        "max_experience",
        "min_salary",
        "max_salary",
        "last_date",
        "status",
    ]
    prefill = ["client", "hiring_request"]
    needs = [(ClientProfile, "client", "Add a company first. Then add its job.")]
    delete_hint = "You can change its status to Closed."

    def get_related(self, job):
        applications = job.applications.select_related("student__user")
        return [
            table(
                "Applications",
                ["Student", "Phone", "Status"],
                [
                    (
                        page_url("application", "edit", item.pk),
                        [item.student, item.student.user.phone, show_badge(item)],
                    )
                    for item in applications
                ],
                add=("Add an application", add_link("application", job=job.pk)),
            )
        ]


class ApplicationSection(Section):
    model = Application
    queryset = Application.objects.select_related("student__user", "job__client")
    section = "application"
    title = "Applications"
    one = "application"
    about = "Students who applied for jobs. Companies see only shortlisted students."
    columns = [
        ("Student", "student"),
        ("Job", lambda item: item.job.title),
        ("Company", lambda item: item.job.client),
        ("Applied on", day("created_at")),
        ("Status", badge()),
    ]
    search_fields = [
        *STUDENT_SEARCH,
        "student__skills",
        "job__title",
        "job__client__company_name",
    ]
    filters = ["status"]
    fields = ["student", "job", "cover_note", "status", "admin_note"]
    prefill = ["student", "job"]
    needs = [
        (JobOpening, "job", "Add a job opening first."),
        (StudentProfile, "student", "Add a student first."),
    ]
    actions = {
        "shortlist": {
            "label": "Shortlist",
            "show": lambda item: item.status == Application.Status.APPLIED,
            "change": {"status": Application.Status.SHORTLISTED},
            "done": "shortlisted. The company can see this student now.",
        },
        "reject": {
            "label": "Reject",
            "show": lambda item: item.status == Application.Status.APPLIED,
            "change": {"status": Application.Status.REJECTED},
            "done": "rejected.",
        },
    }

    def get_summary(self, application):
        student = application.student
        return [
            ("Student", link(page_url("student", "edit", student.pk), student)),
            ("Phone", student.user.phone or "-"),
            ("Skills", student.skills or "-"),
            ("Resume", file_link(student.resume, "Open resume")),
        ]

    def get_related(self, application):
        tables = [
            table(
                "Interviews",
                ["Round", "Date", "Result", "Status"],
                [
                    (
                        page_url("interview", "edit", item.pk),
                        [
                            f"Round {item.round_number} {item.round_name}",
                            show_time(item.scheduled_at),
                            item.get_result_display(),
                            show_badge(item),
                        ],
                    )
                    for item in application.interviews.all()
                ],
                add=("Add an interview", add_link("interview", application=application.pk)),
            )
        ]
        placement = Placement.objects.filter(application=application).first()
        if placement:
            rows = [
                (
                    page_url("placement", "edit", placement.pk),
                    [application.job.client, show_badge(placement)],
                )
            ]
            tables.append(table("Placement", ["Company", "Status"], rows))
        elif application.status == Application.Status.SELECTED:
            add = ("Add the placement", add_link("placement", application=application.pk))
            tables.append(table("Placement", ["Company", "Status"], [], add=add))
        return tables


class InterviewSection(Section):
    model = Interview
    queryset = Interview.objects.select_related(
        "application__student__user", "application__job__client"
    )
    section = "interview"
    title = "Interviews"
    one = "interview"
    about = "Interview dates, results and feedback. The newest date is first."
    ordering = ["-scheduled_at"]
    columns = [
        ("Student", lambda item: item.application.student),
        ("Job", lambda item: item.application.job.title),
        ("Company", lambda item: item.application.job.client),
        ("Round", "round_number"),
        ("Date", moment("scheduled_at")),
        ("Result", badge("result")),
        ("Status", badge()),
    ]
    search_fields = [f"application__{name}" for name in STUDENT_SEARCH] + [
        "application__job__title",
        "application__job__client__company_name",
    ]
    filters = ["status", "result"]
    fields = [
        "application",
        "round_number",
        "round_name",
        "mode",
        "scheduled_at",
        "meeting_link",
        "location",
        "interviewer_name",
        "status",
        "result",
        "feedback",
    ]
    prefill = ["application"]
    needs = [(Application, "application", "Add an application first.")]


class PlacementSection(Section):
    model = Placement
    queryset = Placement.objects.select_related(
        "application__student__user", "application__job__client"
    )
    section = "placement"
    title = "Placements"
    one = "placement"
    about = "Students who got a job. Mark the application as Selected first."
    columns = [
        ("Student", lambda item: item.application.student),
        ("Job", lambda item: item.application.job.title),
        ("Company", lambda item: item.application.job.client),
        ("Offer", day("offer_date")),
        ("Joining", day("joining_date")),
        ("Status", badge()),
    ]
    search_fields = [f"application__{name}" for name in STUDENT_SEARCH] + [
        "application__job__title",
        "application__job__client__company_name",
    ]
    filters = ["status"]
    edit_form = PlacementForm
    prefill = ["application"]
