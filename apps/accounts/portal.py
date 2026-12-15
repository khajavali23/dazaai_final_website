"""
Shared code for the student, company and trainer pages.
(The admin pages are in apps/dashboard.)
"""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.utils.functional import cached_property
from django.views.generic import TemplateView, View

from .models import ClientProfile, StudentProfile, TrainerProfile, User

# (name, icon, URL name)
MENUS = {
    User.Role.STUDENT: [
        ("Home", "home", "accounts:student_home"),
        ("My courses", "training", "training:student_enrollments"),
        ("My classes", "video", "training:student_classes"),
        ("Join a batch", "people", "training:student_batches"),
        ("Payments", "money", "payments:student_payments"),
        ("Find jobs", "staffing", "placements:student_jobs"),
        ("My applications", "list", "placements:student_applications"),
        ("My profile", "user", "accounts:student_profile"),
    ],
    User.Role.CLIENT: [
        ("Home", "home", "accounts:client_home"),
        ("Hiring requests", "people", "staffing:client_requests"),
        ("Job openings", "staffing", "placements:client_jobs"),
        ("Candidates", "user", "placements:client_candidates"),
        ("Project quotes", "services", "services:client_quotes"),
        ("Company profile", "list", "accounts:client_profile"),
    ],
    User.Role.TRAINER: [
        ("Home", "home", "training:trainer_home"),
        ("My batches", "training", "training:trainer_batches"),
        ("My profile", "user", "accounts:trainer_profile"),
    ],
}


class PortalMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Login check, role check and menu."""

    roles = list(MENUS)
    menu = ""  # URL name of the menu item to mark

    def test_func(self):
        return self.request.user.role in self.roles

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        items = MENUS[self.request.user.role]
        context["links"] = [
            {
                "label": label,
                "icon": icon,
                "url": reverse(name),
                "is_current": name == self.menu,
            }
            for label, icon, name in items
        ]
        context["home_url"] = reverse("accounts:home")
        context["logout_url"] = reverse("accounts:logout")
        return context


class StudentMixin(PortalMixin):
    roles = [User.Role.STUDENT]

    @cached_property
    def student(self):
        return StudentProfile.objects.get_or_create(user=self.request.user)[0]


class ClientMixin(PortalMixin):
    roles = [User.Role.CLIENT]

    @cached_property
    def company(self):
        user = self.request.user
        name = user.get_full_name() or user.email
        return ClientProfile.objects.get_or_create(
            user=user, defaults={"company_name": name}
        )[0]


class TrainerMixin(PortalMixin):
    roles = [User.Role.TRAINER]

    @cached_property
    def trainer(self):
        return TrainerProfile.objects.get_or_create(user=self.request.user)[0]


class PortalPage(PortalMixin, TemplateView):
    """
    A page with facts and tables. Each page writes get_page(), which returns:
    title, about, notice, button, summary, related, search, buttons, back.
    """

    template_name = "backend/portal_page.html"

    def get_page(self):
        raise NotImplementedError

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.get_page())
        return context


class PortalFormMixin(PortalMixin):
    """An add or edit page. Use it with CreateView or UpdateView."""

    template_name = "backend/portal_form.html"
    title = ""
    about = ""
    button = "Save"
    done = "Saved."
    back = ("", "")  # (text, URL name)

    def form_valid(self, form):
        with transaction.atomic():
            response = super().form_valid(form)
        messages.success(self.request, self.done)
        return response

    def get_success_url(self):
        return reverse(self.back[1] or self.menu)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(title=self.title, about=self.about, button=self.button)
        if self.back[1]:
            context["back"] = (self.back[0], reverse(self.back[1]))
        return context


class PortalAction(PortalMixin, View):
    """A button that changes something, like Apply. Only POST is allowed."""

    http_method_names = ["post"]
    next_url = reverse_lazy("accounts:home")

    def run(self):
        """Do the work and return a message. Raise ValidationError to stop."""
        raise NotImplementedError

    def post(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                message = self.run()
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        else:
            messages.success(request, message)
        return redirect(str(self.next_url))
