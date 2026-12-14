"""Job pages for students, and job and candidate pages for companies."""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, UpdateView

from apps.accounts.portal import (
    ClientMixin,
    PortalAction,
    PortalFormMixin,
    PortalPage,
    StudentMixin,
)
from apps.accounts.views import approval_notice
from apps.core.display import file_link, link, show_badge, show_day, show_time, table

from .forms import ApplyForm, ClientJobForm
from .models import Application, JobOpening

Status = Application.Status

# A student can withdraw only in these steps.
CAN_WITHDRAW = [Status.APPLIED, Status.SHORTLISTED, Status.INTERVIEW]


def salary(job):
    if job.min_salary and job.max_salary:
        return f"₹{job.min_salary:,} to ₹{job.max_salary:,} per year"
    if job.min_salary:
        return f"From ₹{job.min_salary:,} per year"
    if job.max_salary:
        return f"Up to ₹{job.max_salary:,} per year"
    return "Not shown"


def experience(job):
    if job.max_experience is None:
        return f"{job.min_experience} years or more"
    return f"{job.min_experience} to {job.max_experience} years"


def job_facts(job):
    return [
        ("Company", job.client),
        ("Place", job.location or "Not shown"),
        ("Work", job.get_work_mode_display()),
        ("Type", job.get_job_type_display()),
        ("Experience", experience(job)),
        ("Salary", salary(job)),
        ("People needed", job.positions),
        ("Last date", show_day(job.last_date)),
        ("Skills", job.skills_required or "-"),
        ("About the job", job.description),
    ]


# ---------- Student ----------


class StudentJobsView(StudentMixin, PortalPage):
    menu = "placements:student_jobs"

    def get_page(self):
        words = self.request.GET.get("q", "").strip()
        jobs = JobOpening.objects.open().select_related("client")
        if words:
            jobs = jobs.filter(
                Q(title__icontains=words)
                | Q(skills_required__icontains=words)
                | Q(location__icontains=words)
                | Q(client__company_name__icontains=words)
            )
        applied = set(self.student.applications.values_list("job_id", flat=True))
        empty = "No job matches your search." if words else "There are no open jobs now."
        return {
            "title": "Find jobs",
            "about": "Search by job, skill, place or company.",
            "search": {"value": words},
            "related": [
                table(
                    "Open jobs",
                    ["Job", "Company", "Place", "Last date", ""],
                    [
                        (
                            reverse("placements:student_job", args=[job.slug]),
                            [
                                job.title,
                                job.client,
                                job.location or "-",
                                show_day(job.last_date),
                                "Applied" if job.pk in applied else "",
                            ],
                        )
                        for job in jobs
                    ],
                    empty=empty,
                )
            ],
        }


class StudentJobView(StudentMixin, PortalPage):
    menu = "placements:student_jobs"

    def get_page(self):
        job = get_object_or_404(
            JobOpening.objects.open().select_related("client"),
            slug=self.kwargs["slug"],
        )
        page = {
            "title": job.title,
            "back": ("Back to jobs", reverse("placements:student_jobs")),
            "summary": job_facts(job),
        }
        application = self.student.applications.filter(job=job).first()
        if application:
            page["notice"] = (
                "You already applied for this job.",
                "See my application",
                reverse("placements:student_application", args=[application.pk]),
            )
        else:
            page["button"] = (
                "Apply for this job",
                reverse("placements:student_apply", args=[job.slug]),
            )
        return page


class StudentApplyView(StudentMixin, PortalFormMixin, CreateView):
    menu = "placements:student_jobs"
    form_class = ApplyForm
    back = ("Back to jobs", "placements:student_jobs")
    about = "We will send your profile and resume with this application."
    button = "Send application"
    done = "Your application is sent. Our team will check it."

    def dispatch(self, request, *args, **kwargs):
        # The login and role are checked in super(). So we check the rest only
        # for a student.
        if request.user.is_authenticated and request.user.is_student:
            self.job = get_object_or_404(
                JobOpening.objects.open(), slug=self.kwargs["slug"]
            )
            if self.student.applications.filter(job=self.job).exists():
                messages.info(request, "You already applied for this job.")
                return redirect("placements:student_applications")
            if not self.student.resume:
                messages.info(request, "Add your resume first. Then you can apply.")
                return redirect("accounts:student_profile")
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["instance"] = Application(job=self.job, student=self.student)
        return kwargs

    def get_success_url(self):
        return reverse("placements:student_applications")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = f"Apply: {self.job.title}"
        return context


class StudentApplicationsView(StudentMixin, PortalPage):
    menu = "placements:student_applications"

    def get_page(self):
        applications = self.student.applications.select_related("job__client")
        return {
            "title": "My applications",
            "button": ("Find jobs", reverse("placements:student_jobs")),
            "related": [
                table(
                    "Applications",
                    ["Job", "Company", "Applied on", "Status"],
                    [
                        (
                            reverse("placements:student_application", args=[item.pk]),
                            [
                                item.job.title,
                                item.job.client,
                                show_day(item.created_at),
                                show_badge(item),
                            ],
                        )
                        for item in applications
                    ],
                    empty="You have not applied for a job yet.",
                )
            ],
        }


def interviews_table(application, for_company):
    """The student never sees the feedback."""
    headings = ["Round", "Date", "How", "Where", "Status", "Result"]
    if for_company:
        headings.append("Feedback")
    rows = []
    for item in application.interviews.all():
        where = item.location or "-"
        if item.meeting_link:
            where = link(item.meeting_link, "Open meeting")
        cells = [
            f"Round {item.round_number} {item.round_name}",
            show_time(item.scheduled_at),
            item.get_mode_display(),
            where,
            show_badge(item),
            item.get_result_display(),
        ]
        if for_company:
            cells.append(item.feedback or "-")
        rows.append(("", cells))
    return table("Interviews", headings, rows, empty="No interviews yet.")


class StudentApplicationView(StudentMixin, PortalPage):
    menu = "placements:student_applications"

    def get_page(self):
        application = get_object_or_404(
            self.student.applications.select_related("job__client"),
            pk=self.kwargs["pk"],
        )
        page = {
            "title": application.job.title,
            "back": (
                "Back to my applications",
                reverse("placements:student_applications"),
            ),
            "summary": [
                ("Status", show_badge(application)),
                ("Applied on", show_day(application.created_at)),
                *job_facts(application.job),
            ],
            "related": [interviews_table(application, for_company=False)],
        }
        if application.status in CAN_WITHDRAW:
            url = reverse("placements:student_withdraw", args=[application.pk])
            page["buttons"] = [("Withdraw application", url, "button-danger")]
        return page


class StudentWithdrawView(StudentMixin, PortalAction):
    next_url = reverse_lazy("placements:student_applications")

    def run(self):
        application = get_object_or_404(
            self.student.applications.select_for_update(), pk=self.kwargs["pk"]
        )
        if application.status not in CAN_WITHDRAW:
            raise ValidationError("You cannot withdraw this application now.")
        application.status = Status.WITHDRAWN
        application.save(update_fields=["status", "updated_at"])
        return "Your application is withdrawn."


# ---------- Company: jobs ----------


class ClientJobsView(ClientMixin, PortalPage):
    menu = "placements:client_jobs"

    def get_page(self):
        jobs = self.company.job_openings.annotate(total=Count("applications"))
        return {
            "title": "Job openings",
            "about": "Our team checks every person before you see them.",
            "notice": approval_notice(self.company),
            "button": ("Add a job", reverse("placements:client_job_add")),
            "related": [
                table(
                    "Jobs",
                    ["Job", "Last date", "People who applied", "Status"],
                    [
                        (
                            reverse("placements:client_job_edit", args=[job.pk]),
                            [
                                job.title,
                                show_day(job.last_date),
                                job.total,
                                show_badge(job),
                            ],
                        )
                        for job in jobs.order_by("-created_at")
                    ],
                    empty="You have not added a job yet.",
                )
            ],
        }


class ClientJobAddView(ClientMixin, PortalFormMixin, CreateView):
    menu = "placements:client_jobs"
    form_class = ClientJobForm
    back = ("Back to job openings", "placements:client_jobs")
    title = "Add a job"
    about = "Choose Open when students can apply. Choose Draft to finish it later."
    button = "Save job"
    done = "Your job is saved."

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["instance"] = JobOpening(client=self.company)
        return kwargs


class ClientJobEditView(ClientMixin, PortalFormMixin, UpdateView):
    menu = "placements:client_jobs"
    form_class = ClientJobForm
    back = ("Back to job openings", "placements:client_jobs")
    title = "Edit job"
    button = "Save job"
    done = "Your job is saved."

    def get_queryset(self):
        return self.company.job_openings.all()


# ---------- Company: candidates ----------


class ClientCandidateMixin(ClientMixin):
    menu = "placements:client_candidates"

    def get_candidates(self):
        return (
            Application.objects.visible_to_client()
            .filter(job__client=self.company)
            .select_related("student__user", "job")
        )


class ClientCandidatesView(ClientCandidateMixin, PortalPage):
    def get_page(self):
        return {
            "title": "Candidates",
            "about": "People that our team checked and chose for your jobs.",
            "notice": approval_notice(self.company),
            "related": [
                table(
                    "Candidates",
                    ["Name", "Job", "Experience", "Status"],
                    [
                        (
                            reverse("placements:client_candidate", args=[item.pk]),
                            [
                                item.student,
                                item.job.title,
                                f"{item.student.experience_years} years",
                                show_badge(item),
                            ],
                        )
                        for item in self.get_candidates()
                    ],
                    empty="No candidates yet. Our team is working on it.",
                )
            ],
        }


class ClientCandidateView(ClientCandidateMixin, PortalPage):
    def get_page(self):
        application = get_object_or_404(self.get_candidates(), pk=self.kwargs["pk"])
        student = application.student
        courses = student.enrollments.filter(status="completed").select_related(
            "batch__course"
        )
        return {
            "title": str(student),
            "about": "To meet this person, please contact our team.",
            "back": ("Back to candidates", reverse("placements:client_candidates")),
            "summary": [
                ("Job", application.job.title),
                ("Status", show_badge(application)),
                ("Qualification", student.qualification or "-"),
                ("Experience", f"{student.experience_years} years"),
                ("City", student.city or "-"),
                ("Skills", student.skills or "-"),
                (
                    "Courses finished with us",
                    ", ".join(str(item.batch.course) for item in courses) or "-",
                ),
                ("Resume", file_link(student.resume, "Download resume")),
                ("Note from the candidate", application.cover_note or "-"),
            ],
            "related": [interviews_table(application, for_company=True)],
        }
