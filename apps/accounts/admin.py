from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.utils import timezone

from .forms import UserAdminAddForm, UserAdminChangeForm
from .models import ClientProfile, StudentProfile, TrainerProfile, User


class StudentProfileInline(admin.StackedInline):
    model = StudentProfile
    can_delete = False


class ClientProfileInline(admin.StackedInline):
    model = ClientProfile
    can_delete = False


class TrainerProfileInline(admin.StackedInline):
    model = TrainerProfile
    can_delete = False


PROFILE_INLINES = {
    User.Role.STUDENT: StudentProfileInline,
    User.Role.CLIENT: ClientProfileInline,
    User.Role.TRAINER: TrainerProfileInline,
}


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    form = UserAdminChangeForm
    add_form = UserAdminAddForm

    list_display = [
        "email",
        "first_name",
        "last_name",
        "phone",
        "role",
        "is_active",
        "date_joined",
    ]
    list_filter = ["role", "is_active", "is_staff", "date_joined"]
    search_fields = ["email", "first_name", "last_name", "phone"]
    ordering = ["-date_joined"]
    readonly_fields = ["last_login", "date_joined"]

    fieldsets = [
        (None, {"fields": ["email", "password"]}),
        ("Person", {"fields": ["first_name", "last_name", "phone", "role"]}),
        (
            "Access",
            {
                "fields": [
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ]
            },
        ),
        ("Dates", {"fields": ["last_login", "date_joined"]}),
    ]
    add_fieldsets = [
        (
            None,
            {
                "classes": ["wide"],
                "fields": [
                    "email",
                    "first_name",
                    "last_name",
                    "phone",
                    "role",
                    "usable_password",
                    "password1",
                    "password2",
                ],
            },
        ),
    ]

    def get_inlines(self, request, obj):
        """Show only the profile that matches the role."""
        if obj and obj.role in PROFILE_INLINES:
            return [PROFILE_INLINES[obj.role]]
        return []

    # Only a superuser can give admin power or touch another superuser.

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if not request.user.is_superuser:
            fields += ["role", "is_staff", "is_superuser", "groups", "user_permissions"]
        return fields

    def has_change_permission(self, request, obj=None):
        if obj and obj.is_superuser and not request.user.is_superuser:
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj and obj.is_superuser and not request.user.is_superuser:
            return False
        return super().has_delete_permission(request, obj)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = [
        "__str__",
        "user",
        "qualification",
        "passing_year",
        "experience_years",
        "city",
        "is_open_to_work",
    ]
    list_filter = ["is_open_to_work", "passing_year"]
    search_fields = [
        "user__email",
        "user__first_name",
        "user__last_name",
        "user__phone",
        "skills",
        "city",
    ]
    autocomplete_fields = ["user"]
    list_select_related = ["user"]


@admin.register(ClientProfile)
class ClientProfileAdmin(admin.ModelAdmin):
    list_display = [
        "company_name",
        "user",
        "industry",
        "city",
        "approval_status",
        "created_at",
    ]
    list_filter = ["approval_status", "industry", "company_size"]
    search_fields = ["company_name", "user__email", "user__phone", "city", "gst_number"]
    autocomplete_fields = ["user"]
    list_select_related = ["user", "industry"]
    actions = ["approve_companies", "reject_companies"]

    @admin.action(description="Approve selected companies", permissions=["change"])
    def approve_companies(self, request, queryset):
        count = queryset.update(
            approval_status=ClientProfile.ApprovalStatus.APPROVED,
            approval_note="",
            updated_at=timezone.now(),
        )
        self.message_user(request, f"{count} approved.")

    @admin.action(description="Reject selected companies", permissions=["change"])
    def reject_companies(self, request, queryset):
        count = queryset.update(
            approval_status=ClientProfile.ApprovalStatus.REJECTED,
            updated_at=timezone.now(),
        )
        self.message_user(request, f"{count} rejected.")


@admin.register(TrainerProfile)
class TrainerProfileAdmin(admin.ModelAdmin):
    list_display = ["__str__", "user", "specialization", "experience_years"]
    search_fields = [
        "user__email",
        "user__first_name",
        "user__last_name",
        "specialization",
    ]
    autocomplete_fields = ["user"]
    list_select_related = ["user"]
