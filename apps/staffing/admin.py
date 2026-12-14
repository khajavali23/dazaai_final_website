from django.contrib import admin

from .models import HiringRequest, Industry, StaffingService


@admin.register(Industry)
class IndustryAdmin(admin.ModelAdmin):
    list_display = ["name", "display_order", "is_active"]
    list_editable = ["display_order", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(StaffingService)
class StaffingServiceAdmin(admin.ModelAdmin):
    list_display = ["name", "short_description", "display_order", "is_active"]
    list_editable = ["display_order", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["name", "short_description"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(HiringRequest)
class HiringRequestAdmin(admin.ModelAdmin):
    list_display = [
        "job_title",
        "client",
        "service",
        "positions",
        "needed_by",
        "status",
        "created_at",
    ]
    list_editable = ["status"]
    list_filter = ["status", "service", "industry", "work_mode"]
    search_fields = ["job_title", "client__company_name", "skills_required", "location"]
    date_hierarchy = "created_at"
    autocomplete_fields = ["client", "service", "industry"]
    list_select_related = ["client", "service"]
    readonly_fields = ["created_at", "updated_at"]
    fieldsets = [
        ("Company", {"fields": ["client", "service", "industry"]}),
        (
            "Job",
            {
                "fields": [
                    "job_title",
                    "positions",
                    "description",
                    "skills_required",
                    "location",
                    "work_mode",
                    ("min_experience", "max_experience"),
                    ("min_salary", "max_salary"),
                    "needed_by",
                ]
            },
        ),
        (
            "Our work",
            {"fields": ["status", "admin_note", "created_at", "updated_at"]},
        ),
    ]
