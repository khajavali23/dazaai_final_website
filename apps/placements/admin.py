from django.contrib import admin
from django.db.models import Count
from django.utils import timezone

from .models import Application, Interview, JobOpening, Placement


@admin.register(JobOpening)
class JobOpeningAdmin(admin.ModelAdmin):
    list_display = [
        "title",
        "client",
        "job_type",
        "location",
        "positions",
        "total_applications",
        "last_date",
        "status",
    ]
    list_filter = ["status", "job_type", "work_mode", "industry"]
    search_fields = ["title", "client__company_name", "skills_required", "location"]
    date_hierarchy = "created_at"
    autocomplete_fields = ["client", "hiring_request", "industry"]
    fieldsets = [
        ("Company", {"fields": ["client", "hiring_request", "industry"]}),
        (
            "Job",
            {
                "fields": [
                    "title",
                    "description",
                    "skills_required",
                    "job_type",
                    "work_mode",
                    "location",
                    "positions",
                    ("min_experience", "max_experience"),
                    ("min_salary", "max_salary"),
                ]
            },
        ),
        ("Publish", {"fields": ["last_date", "status"]}),
    ]

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("client")
            .annotate(application_count=Count("applications"))
        )

    @admin.display(description="Applications", ordering="application_count")
    def total_applications(self, job):
        return job.application_count


class InterviewInline(admin.StackedInline):
    """Add interview rounds inside the application page."""

    model = Interview
    extra = 0
    fields = [
        ("round_number", "round_name"),
        ("mode", "scheduled_at"),
        ("meeting_link", "location"),
        "interviewer_name",
        ("status", "result"),
        "feedback",
    ]


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ["student", "job", "status", "created_at"]
    list_filter = ["status", "job__client"]
    search_fields = [
        "student__user__email",
        "student__user__first_name",
        "student__user__last_name",
        "student__user__phone",
        "student__skills",
        "job__title",
        "job__client__company_name",
    ]
    date_hierarchy = "created_at"
    autocomplete_fields = ["student", "job"]
    inlines = [InterviewInline]
    actions = ["shortlist"]

    def get_queryset(self, request):
        return (
            super().get_queryset(request).select_related("student__user", "job__client")
        )

    @admin.action(description="Shortlist selected students", permissions=["change"])
    def shortlist(self, request, queryset):
        """Only new applications change. Others keep their status."""
        count = queryset.filter(status=Application.Status.APPLIED).update(
            status=Application.Status.SHORTLISTED, updated_at=timezone.now()
        )
        self.message_user(request, f"{count} shortlisted.")


@admin.register(Interview)
class InterviewAdmin(admin.ModelAdmin):
    list_display = [
        "application",
        "round_number",
        "round_name",
        "scheduled_at",
        "mode",
        "status",
        "result",
    ]
    list_filter = ["status", "result", "mode"]
    search_fields = [
        "application__student__user__email",
        "application__student__user__first_name",
        "application__student__user__last_name",
        "application__job__title",
    ]
    date_hierarchy = "scheduled_at"
    autocomplete_fields = ["application"]
    list_select_related = ["application__student__user", "application__job"]


@admin.register(Placement)
class PlacementAdmin(admin.ModelAdmin):
    list_display = [
        "student",
        "job",
        "company",
        "salary",
        "offer_date",
        "joining_date",
        "status",
    ]
    list_filter = ["status", "application__job__client"]
    search_fields = [
        "application__student__user__email",
        "application__student__user__first_name",
        "application__student__user__last_name",
        "application__job__title",
        "application__job__client__company_name",
    ]
    date_hierarchy = "offer_date"
    autocomplete_fields = ["application"]
    list_select_related = ["application__student__user", "application__job__client"]

    @admin.display(description="Student")
    def student(self, placement):
        return placement.application.student

    @admin.display(description="Job")
    def job(self, placement):
        return placement.application.job.title

    @admin.display(description="Company")
    def company(self, placement):
        return placement.application.job.client
