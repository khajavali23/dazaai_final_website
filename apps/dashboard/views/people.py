"""People: students, companies, trainers and admins."""
from django.contrib.auth import update_session_auth_hash
from django.db.models import Count

from apps.accounts.models import ClientProfile, StudentProfile, TrainerProfile, User
from apps.core.display import badge, day, show_badge, show_day, show_time, table
from apps.core.utils import rupees
from apps.training.display import show_strikes

from ..display import add_link, page_url
from ..forms import AdminUserForm, ClientForm, StudentForm, TrainerForm
from .base import Section

USER_SEARCH = [
    "user__first_name",
    "user__last_name",
    "user__email",
    "user__phone",
]


def email(profile):
    return profile.user.email


def phone(profile):
    return profile.user.phone


def can_log_in(profile):
    return "Yes" if profile.user.is_active else "No"


class PersonSection(Section):
    """A person has a login (User) and a profile. We delete both together."""

    delete_hint = "Open it and untick “Can log in”."

    def delete_item(self, profile):
        profile.user.delete()


class StudentSection(PersonSection):
    model = StudentProfile
    queryset = StudentProfile.objects.select_related("user")
    section = "student"
    title = "Students"
    one = "student"
    about = "Students and outside candidates. They use the same kind of account."
    columns = [
        ("Name", str),
        ("Email", email),
        ("Phone", phone),
        ("Qualification", "qualification"),
        ("Joined", day("created_at")),
        ("Can log in", can_log_in),
        ("Recording tries", show_strikes),
    ]
    search_fields = [*USER_SEARCH, "skills", "city"]
    filters = ["videos_locked"]
    edit_form = StudentForm
    actions = {
        "open_videos": {
            "label": "Open videos",
            "show": lambda student: student.videos_locked,
            "change": {"videos_locked": False, "video_strikes": 0},
            "done": "can watch the class videos again.",
        },
    }

    def get_summary(self, student):
        promise = student.video_promise_at
        return [
            ("Promised not to share videos", show_time(promise) if promise else "Not yet"),
            ("Recording tries", show_strikes(student)),
        ]

    def get_related(self, student):
        enrollments = student.enrollments.select_related("batch__course").with_money()
        applications = student.applications.select_related("job__client")
        return [
            table(
                "Courses",
                ["Batch", "Balance", "Status"],
                [
                    (
                        page_url("enrollment", "edit", item.pk),
                        [item.batch, rupees(item.left_sum), show_badge(item)],
                    )
                    for item in enrollments
                ],
                add=("Enrol in a batch", add_link("enrollment", student=student.pk)),
            ),
            table(
                "Job applications",
                ["Job", "Company", "Status"],
                [
                    (
                        page_url("application", "edit", item.pk),
                        [item.job.title, item.job.client, show_badge(item)],
                    )
                    for item in applications
                ],
                add=("Add an application", add_link("application", student=student.pk)),
            ),
        ]


Approval = ClientProfile.ApprovalStatus


class ClientSection(PersonSection):
    model = ClientProfile
    queryset = ClientProfile.objects.select_related("user", "industry")
    section = "client"
    title = "Companies"
    one = "company"
    about = "Check each new company, then approve it. After that it can open jobs."
    columns = [
        ("Company", "company_name"),
        ("Person", lambda client: client.user.get_full_name()),
        ("Email", email),
        ("Phone", phone),
        ("Industry", "industry"),
        ("Approval", badge("approval_status")),
    ]
    search_fields = ["company_name", "city", *USER_SEARCH]
    filters = ["approval_status", "industry"]
    edit_form = ClientForm
    actions = {
        "approve": {
            "label": "Approve",
            "show": lambda client: not client.is_approved,
            "change": {"approval_status": Approval.APPROVED, "approval_note": ""},
            "done": "approved. It can open jobs now.",
        },
        "reject": {
            "label": "Reject",
            "show": lambda client: client.approval_status == Approval.PENDING,
            "change": {"approval_status": Approval.REJECTED},
            "done": "rejected.",
        },
    }

    def get_related(self, client):
        return [
            table(
                "Hiring requests",
                ["Job", "People", "Status"],
                [
                    (
                        page_url("hiring", "edit", item.pk),
                        [item.job_title, item.positions, show_badge(item)],
                    )
                    for item in client.hiring_requests.all()
                ],
                add=("Add a hiring request", add_link("hiring", client=client.pk)),
            ),
            table(
                "Job openings",
                ["Job", "Last date", "Status"],
                [
                    (
                        page_url("job", "edit", item.pk),
                        [item.title, show_day(item.last_date), show_badge(item)],
                    )
                    for item in client.job_openings.all()
                ],
                add=("Add a job opening", add_link("job", client=client.pk)),
            ),
        ]


class TrainerSection(PersonSection):
    model = TrainerProfile
    queryset = TrainerProfile.objects.select_related("user").annotate(
        batch_count=Count("batches")
    )
    section = "trainer"
    title = "Trainers"
    one = "trainer"
    about = "People who teach your batches."
    columns = [
        ("Name", str),
        ("Email", email),
        ("Phone", phone),
        ("Teaches", "specialization"),
        ("Batches", "batch_count"),
        ("Can log in", can_log_in),
    ]
    search_fields = [*USER_SEARCH, "specialization"]
    edit_form = TrainerForm

    def get_related(self, trainer):
        return [
            table(
                "Batches",
                ["Batch", "Starts", "Status"],
                [
                    (
                        page_url("batch", "edit", item.pk),
                        [item, show_day(item.start_date), show_badge(item)],
                    )
                    for item in trainer.batches.select_related("course")
                ],
            )
        ]


class AdminSection(Section):
    """Only a superuser can open this section (see SUPERUSER_ONLY in menu.py)."""

    model = User
    queryset = User.objects.filter(role=User.Role.ADMIN)
    section = "admin"
    title = "Admins"
    one = "admin"
    about = "People who can use this dashboard. Only the main admin sees this page."
    columns = [
        ("Email", "email"),
        ("Name", lambda user: user.get_full_name() or "-"),
        ("Phone", "phone"),
        ("Main admin", lambda user: "Yes" if user.is_superuser else "No"),
        ("Can log in", lambda user: "Yes" if user.is_active else "No"),
    ]
    search_fields = ["email", "first_name", "last_name", "phone"]
    edit_form = AdminUserForm
    delete_hint = "Open it and untick “Can log in”."

    def before_save(self, user):
        if user == self.request.user:
            user.is_active = True  # never lock yourself out

    def after_save(self, user):
        if user == self.request.user:
            update_session_auth_hash(self.request, user)  # stay logged in

    def why_not_delete(self, user):
        if user == self.request.user:
            return "You cannot delete your own account."
        return ""
