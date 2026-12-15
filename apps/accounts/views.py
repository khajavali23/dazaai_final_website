"""Sign up, login, passwords, profiles, home pages and private files."""
from pathlib import Path

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q, Sum
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, TemplateView, UpdateView, View

from apps.core.display import show_badge, show_time, table
from apps.core.files import send_download, send_video
from apps.core.utils import rupees
from apps.placements.models import Application, Interview
from apps.services.models import QuoteRequest
from apps.training.models import ClassSession, Enrollment

from .forms import (
    ClientSignUpForm,
    MyCompanyForm,
    MyStudentForm,
    MyTrainerForm,
    StudentSignUpForm,
)
from .models import StudentProfile, User
from .portal import (
    ClientMixin,
    PortalFormMixin,
    PortalPage,
    StudentMixin,
    TrainerMixin,
)

HOMES = {
    User.Role.ADMIN: "dashboard:home",
    User.Role.STUDENT: "accounts:student_home",
    User.Role.CLIENT: "accounts:client_home",
    User.Role.TRAINER: "training:trainer_home",
}


class HomeView(LoginRequiredMixin, View):
    """After login, send each person to the right dashboard."""

    def get(self, request):
        return redirect(HOMES[request.user.role])


# ---------- Login and sign up ----------


class AuthPageMixin:
    """Pages without a menu: login, sign up and passwords."""

    template_name = "backend/auth.html"
    title = ""
    about = ""
    button = ""
    links = []  # (text, URL name)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(title=self.title, about=self.about, button=self.button)
        context["links"] = [(text, reverse(name)) for text, name in self.links]
        return context


class LoginView(AuthPageMixin, auth_views.LoginView):
    redirect_authenticated_user = True
    title = "Log in"
    button = "Log in"
    links = [
        ("Forgot your password?", "accounts:password_reset"),
        ("New student? Create an account", "accounts:student_signup"),
        ("New company? Create an account", "accounts:client_signup"),
    ]


class LogoutView(auth_views.LogoutView):
    next_page = reverse_lazy("accounts:login")


class ChooseAccountView(AuthPageMixin, TemplateView):
    """The "Get Started" button opens this page."""

    title = "Create an account"
    about = "Who are you?"
    links = [
        ("I am a student, or I want a job", "accounts:student_signup"),
        ("I have a company", "accounts:client_signup"),
        ("Already have an account? Log in", "accounts:login"),
    ]

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:home")
        return super().get(request, *args, **kwargs)


class SignUpView(AuthPageMixin, CreateView):
    success_url = reverse_lazy("accounts:home")
    button = "Create account"
    links = [("Already have an account? Log in", "accounts:login")]
    welcome = ""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(self.request, self.welcome)
        return response


class StudentSignUpView(SignUpView):
    form_class = StudentSignUpForm
    title = "Student account"
    about = "For courses and for jobs. You can apply for jobs without a course."
    welcome = "Welcome! Add your resume and skills in My profile."


class ClientSignUpView(SignUpView):
    form_class = ClientSignUpForm
    title = "Company account"
    about = "Find people for your company, or ask for a website, app or video."
    welcome = "Welcome! Our team will check your company soon."


# ---------- Passwords ----------


class PasswordChangeView(AuthPageMixin, auth_views.PasswordChangeView):
    success_url = reverse_lazy("accounts:home")
    title = "Change password"
    button = "Change password"
    links = [("Go back", "accounts:home")]

    def form_valid(self, form):
        messages.success(self.request, "Your password is changed.")
        return super().form_valid(form)


class PasswordResetView(AuthPageMixin, auth_views.PasswordResetView):
    success_url = reverse_lazy("accounts:password_reset_done")
    email_template_name = "backend/password_reset_email.txt"
    subject_template_name = "backend/password_reset_subject.txt"
    title = "Forgot your password?"
    about = "Enter your email. We will send you a link to make a new password."
    button = "Send link"
    links = [("Back to log in", "accounts:login")]


class PasswordResetDoneView(AuthPageMixin, auth_views.PasswordResetDoneView):
    title = "Check your email"
    about = "If this email has an account, we sent a link to it."
    links = [("Back to log in", "accounts:login")]


class PasswordResetConfirmView(AuthPageMixin, auth_views.PasswordResetConfirmView):
    success_url = reverse_lazy("accounts:password_reset_complete")
    title = "Make a new password"
    button = "Save password"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if not context.get("validlink"):
            context.update(
                title="This link does not work",
                about="It is old or already used. Please ask for a new link.",
                links=[("Get a new link", reverse("accounts:password_reset"))],
            )
        return context


class PasswordResetCompleteView(AuthPageMixin, auth_views.PasswordResetCompleteView):
    title = "Your new password is saved"
    links = [("Log in", "accounts:login")]


# ---------- Student ----------


class StudentHomeView(StudentMixin, PortalPage):
    menu = "accounts:student_home"

    def get_page(self):
        enrollments = self.student.enrollments.holding_seat()
        left = enrollments.with_money().aggregate(total=Sum("left_sum"))["total"] or 0
        applications = self.student.applications.select_related("job__client")
        interviews = Interview.objects.filter(
            application__student=self.student,
            status=Interview.Status.SCHEDULED,
            scheduled_at__gte=timezone.now(),
        ).select_related("application__job__client")
        page = {
            "title": f"Hello, {self.request.user.first_name or 'student'}",
            "summary": [
                ("My courses", enrollments.count()),
                ("Fees left to pay", rupees(left)),
                ("Job applications", applications.count()),
            ],
            "related": [
                table(
                    "My courses",
                    ["Batch", "Status"],
                    [
                        (
                            reverse("training:student_enrollment", args=[item.pk]),
                            [item.batch, show_badge(item)],
                        )
                        for item in enrollments.select_related("batch__course")
                    ],
                    add=("Join a batch", reverse("training:student_batches")),
                    empty="You have not joined a course yet.",
                ),
                table(
                    "Next interviews",
                    ["Job", "Company", "Date"],
                    [
                        (
                            reverse(
                                "placements:student_application",
                                args=[item.application_id],
                            ),
                            [
                                item.application.job.title,
                                item.application.job.client,
                                show_time(item.scheduled_at),
                            ],
                        )
                        for item in interviews
                    ],
                    empty="You have no interviews now.",
                ),
            ],
        }
        if not self.student.resume:
            page["notice"] = (
                "Add your resume. You need it to apply for jobs.",
                "Add resume",
                reverse("accounts:student_profile"),
            )
        return page


class StudentProfileView(StudentMixin, PortalFormMixin, UpdateView):
    menu = "accounts:student_profile"
    form_class = MyStudentForm
    title = "My profile"
    about = "Companies can see this after our team shortlists you for a job."
    done = "Your profile is saved."

    def get_object(self, queryset=None):
        return self.student


# ---------- Company ----------


def approval_notice(company):
    """Message for a company that cannot open jobs yet."""
    if company.is_approved:
        return None
    if company.approval_status == company.ApprovalStatus.REJECTED:
        reason = company.approval_note or "Please contact our team."
        text = f"Your company is not approved. {reason}"
    else:
        text = (
            "Our team is checking your company. You can send hiring requests now. "
            "You can open jobs after approval."
        )
    return text, "Check company profile", reverse("accounts:client_profile")


class ClientHomeView(ClientMixin, PortalPage):
    menu = "accounts:client_home"

    def get_page(self):
        company = self.company
        requests = company.hiring_requests.select_related("service")
        candidates = Application.objects.visible_to_client().filter(job__client=company)
        quotes = company.quote_requests.all()
        waiting = quotes.filter(status=QuoteRequest.Status.QUOTED)
        return {
            "title": company.company_name,
            "notice": approval_notice(company),
            "summary": [
                ("Hiring requests", requests.count()),
                ("Job openings", company.job_openings.count()),
                ("Candidates for you", candidates.count()),
                ("Quotes waiting for your answer", waiting.count()),
            ],
            "related": [
                table(
                    "Latest hiring requests",
                    ["Job", "People", "Status"],
                    [
                        (
                            reverse("staffing:client_request", args=[item.pk]),
                            [item.job_title, item.positions, show_badge(item)],
                        )
                        for item in requests[:5]
                    ],
                    add=("Ask for people", reverse("staffing:client_request_add")),
                    empty="Tell us what kind of people you need.",
                ),
                table(
                    "Latest project quotes",
                    ["Project", "Status"],
                    [
                        (
                            reverse("services:client_quote", args=[item.pk]),
                            [item.project_title, show_badge(item)],
                        )
                        for item in quotes[:5]
                    ],
                    add=("Ask for a quote", reverse("services:client_quote_add")),
                    empty="Need a website, app or video? Ask us for a price.",
                ),
            ],
        }


class ClientProfileView(ClientMixin, PortalFormMixin, UpdateView):
    menu = "accounts:client_profile"
    form_class = MyCompanyForm
    title = "Company profile"
    about = "Our team uses this to check your company."
    done = "Your company profile is saved."

    def get_object(self, queryset=None):
        return self.company


# ---------- Trainer ----------


class TrainerProfileView(TrainerMixin, PortalFormMixin, UpdateView):
    menu = "accounts:trainer_profile"
    form_class = MyTrainerForm
    title = "My profile"
    done = "Your profile is saved."

    def get_object(self, queryset=None):
        return self.trainer


# ---------- Private files ----------


class PrivateFileView(LoginRequiredMixin, View):
    """
    Opens a resume, a quote file or a class video, only for the right people.
    Everybody else gets "not found", so they learn nothing about the file.
    """

    def get(self, request, name):
        # The first folder in the name tells us what the file is.
        find = {
            "resumes": self.find_resume,
            "quote_files": self.find_quote_file,
            "class_videos": self.find_class_file,
            "class_notes": self.find_class_file,
        }.get(name.split("/")[0])
        file, label = find(request.user, name) if find else (None, "")
        if not file or not file.storage.exists(file.name):
            raise Http404
        if name.startswith("class_videos/"):
            # Browsers say what the file is for. A student can only play it in our
            # player, not open the link alone and save it.
            place = request.headers.get("Sec-Fetch-Dest", "video")
            if request.user.is_student and (
                place != "video" or not request.user.student_profile.can_play_videos
            ):
                raise Http404
            return send_video(request, file)
        return send_download(file, f"{label}{Path(name).suffix}")

    def find_resume(self, user, name):
        """Admin, the student, and companies that got this candidate."""
        student = StudentProfile.objects.filter(resume=name).first()
        if not student:
            return None, ""
        allowed = user.is_admin or student.user_id == user.pk
        if not allowed and user.is_client:
            allowed = (
                Application.objects.visible_to_client()
                .filter(student=student, job__client__user=user)
                .exists()
            )
        return student.resume if allowed else None, f"resume-{student.pk}"

    def find_quote_file(self, user, name):
        """Admin, and the company that sent the request."""
        quote = QuoteRequest.objects.filter(attachment=name).first()
        if not quote:
            return None, ""
        allowed = user.is_admin or (quote.client and quote.client.user_id == user.pk)
        return quote.attachment if allowed else None, f"quote-file-{quote.pk}"

    def find_class_file(self, user, name):
        """Admin, the trainer of the batch, and its confirmed students."""
        item = (
            ClassSession.objects.filter(Q(video_file=name) | Q(notes_file=name))
            .select_related("batch__trainer")
            .first()
        )
        if not item:
            return None, ""
        trainer = item.batch.trainer
        allowed = (
            user.is_admin
            or (trainer and trainer.user_id == user.pk)
            or item.batch.enrollments.filter(
                student__user=user, status__in=Enrollment.CAN_SEE_CLASSES
            ).exists()
        )
        file = item.video_file if item.video_file.name == name else item.notes_file
        return file if allowed else None, f"class-notes-{item.pk}"
