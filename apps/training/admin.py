from django.contrib import admin

from apps.core.utils import rupees

from .models import (
    Batch,
    ClassSession,
    Course,
    CourseCategory,
    CourseModule,
    DemoBooking,
    Enrollment,
    TrainingService,
)


@admin.register(CourseCategory)
class CourseCategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "display_order", "is_active"]
    list_editable = ["display_order", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ["name"]}


class CourseModuleInline(admin.StackedInline):
    """Write the syllabus inside the course page."""

    model = CourseModule
    extra = 1
    fields = [("title", "display_order", "is_active"), "topics"]


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "category",
        "duration",
        "mode",
        "fee",
        "is_featured",
        "display_order",
        "is_active",
    ]
    list_editable = ["fee", "is_featured", "display_order", "is_active"]
    list_filter = ["category", "mode", "is_featured", "is_active"]
    search_fields = ["name", "short_description"]
    prepopulated_fields = {"slug": ["name"]}
    list_select_related = ["category"]
    inlines = [CourseModuleInline]


@admin.register(TrainingService)
class TrainingServiceAdmin(admin.ModelAdmin):
    list_display = ["name", "short_description", "display_order", "is_active"]
    list_editable = ["display_order", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["name", "short_description"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "course",
        "trainer",
        "mode",
        "start_date",
        "seats",
        "status",
    ]
    list_filter = ["status", "mode", "course"]
    search_fields = ["name", "course__name"]
    date_hierarchy = "start_date"
    autocomplete_fields = ["course", "trainer"]

    def get_queryset(self, request):
        """Count the seats in the same query, so the list page stays fast."""
        return (
            super()
            .get_queryset(request)
            .select_related("course", "trainer__user")
            .with_seats()
        )

    @admin.display(description="Seats filled", ordering="seats_taken")
    def seats(self, batch):
        return f"{batch.seats_taken} / {batch.capacity}"


@admin.register(ClassSession)
class ClassSessionAdmin(admin.ModelAdmin):
    list_display = ["title", "batch", "class_date", "video"]
    list_filter = ["batch__course"]
    search_fields = ["title", "topics", "batch__name"]
    date_hierarchy = "class_date"
    autocomplete_fields = ["batch"]
    list_select_related = ["batch__course"]

    @admin.display(description="Video", boolean=True)
    def video(self, item):
        return item.has_video


@admin.register(DemoBooking)
class DemoBookingAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "phone",
        "course",
        "preferred_mode",
        "preferred_date",
        "scheduled_at",
        "status",
    ]
    list_editable = ["status"]
    list_filter = ["status", "course", "preferred_mode"]
    search_fields = ["name", "email", "phone"]
    date_hierarchy = "created_at"
    autocomplete_fields = ["course", "student"]
    list_select_related = ["course"]


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ["student", "batch", "status", "total", "paid", "left_to_pay"]
    list_filter = ["status", "batch__course"]
    search_fields = [
        "student__user__email",
        "student__user__first_name",
        "student__user__last_name",
        "student__user__phone",
        "batch__name",
        "certificate_number",
    ]
    date_hierarchy = "created_at"
    autocomplete_fields = ["student", "batch"]
    readonly_fields = ["total", "paid", "left_to_pay", "created_at"]
    fieldsets = [
        (None, {"fields": ["student", "batch", "status"]}),
        (
            "Money",
            {"fields": ["fee", "discount", "total", "paid", "left_to_pay"]},
        ),
        ("Certificate", {"fields": ["completed_on", "certificate_number"]}),
        ("Our work", {"fields": ["admin_note", "created_at"]}),
    ]

    def get_queryset(self, request):
        """Add up the payments in the same query, so the list page stays fast."""
        return (
            super()
            .get_queryset(request)
            .select_related("student__user", "batch__course")
            .with_money()
        )

    # These show "-" on the add page, because nothing is saved yet.

    @admin.display(description="Total after discount")
    def total(self, enrollment):
        return rupees(enrollment.total_fee) if enrollment.pk else "-"

    @admin.display(description="Paid", ordering="paid_sum")
    def paid(self, enrollment):
        return rupees(enrollment.paid_sum) if enrollment.pk else "-"

    @admin.display(description="Balance", ordering="left_sum")
    def left_to_pay(self, enrollment):
        return rupees(enrollment.left_sum) if enrollment.pk else "-"
