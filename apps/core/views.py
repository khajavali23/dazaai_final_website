"""Pages of the public website."""
from django.contrib import messages
from django.http import Http404, JsonResponse
from django.shortcuts import redirect
from django.templatetags.static import static
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.generic import FormView, TemplateView
from django.views.generic.edit import FormMixin

from apps.placements.website import website_jobs
from apps.services.models import DigitalService
from apps.staffing.models import Industry, StaffingService
from apps.training.models import Course, TrainingService

from .context_processors import DEPARTMENTS
from .forms import ContactForm, NewsletterForm
from .models import Division, Feature, HeroSection, MenuItem, ProcessStep, SiteSettings, Stat


def favicon(request):
    """Browsers ask for /favicon.ico on pages without an icon, like Django admin."""
    return redirect(static("backend/images/favicon.ico"))


class PageView(TemplateView):
    """
    Opening of each page. Every page has its own design.
    The other pages are simple for now, and get their real design in a later step.
    """

    page = ""

    def get_template_names(self):
        if self.page == MenuItem.Page.HOME:
            return ["frontend/home.html"]
        if self.page in (*DEPARTMENTS, MenuItem.Page.JOBS, MenuItem.Page.ABOUT):
            return [f"frontend/{self.page}.html"]
        return ["frontend/page.html"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        division = "main" if self.page == MenuItem.Page.HOME else self.page
        hero = HeroSection.objects.active().filter(division=division).first()
        context["page"] = self.page
        context["hero"] = hero
        context["menu_item"] = MenuItem.objects.filter(page=self.page).first()
        if self.page == MenuItem.Page.HOME:
            title = hero.title if hero else SiteSettings.load().site_name
            context["title_lines"] = split_title(title)
            # The big letters use these numbers to fit the screen.
            context["longest_line"] = max(map(len, context["title_lines"]))
            context["longest_word"] = max(map(len, title.split()))
        if self.page == MenuItem.Page.STAFFING:
            context["services"] = StaffingService.objects.active()
            context["industries"] = Industry.objects.active()
        if self.page == MenuItem.Page.TRAINING:
            context["courses"] = (
                Course.objects.active()
                .filter(category__is_active=True)
                .select_related("category")
                .order_by("category__display_order", "category_id", "display_order", "id")
            )
            context["training_services"] = TrainingService.objects.active()
        if self.page == MenuItem.Page.SERVICES:
            context["services"] = (
                DigitalService.objects.active()
                .filter(category__is_active=True)
                .select_related("category")
                .order_by("category__display_order", "category_id", "display_order", "id")
            )
        if self.page == MenuItem.Page.JOBS:
            context.update(website_jobs(self.request.user))
        if self.page == MenuItem.Page.ABOUT:
            # The story of the whole company, so most of it is the main content.
            main = Division.MAIN
            division = main
            context["main_hero"] = HeroSection.objects.active().filter(division=main).first()
            context["features"] = Feature.objects.active().filter(division=main)
            context["stats"] = Stat.objects.active().filter(division=main)
        context["steps"] = ProcessStep.objects.active().filter(division=division)
        return context


class ContactView(FormMixin, PageView):
    """
    The Contact page and its letter. The page sends the letter in the background
    and gets JSON. Without JavaScript, the page opens again with the answer.
    """

    page = MenuItem.Page.CONTACT
    form_class = ContactForm
    success_url = reverse_lazy("core:contact")
    thanks = "Thank you. Your letter is here. We will write back to you."

    def get_template_names(self):
        return ["frontend/contact.html"]

    def get_initial(self):
        initial = super().get_initial()
        user = self.request.user
        if user.is_authenticated:
            initial.update(name=user.get_full_name(), email=user.email, phone=user.phone)
        return initial

    def post(self, request, *args, **kwargs):
        form = self.get_form()
        wants_json = request.headers.get("Accept") == "application/json"
        if form.is_valid():
            form.save()
            if wants_json:
                return JsonResponse({"ok": True, "text": self.thanks})
            messages.success(request, self.thanks)
            return redirect(self.get_success_url())
        if wants_json:
            errors = {name: texts[0] for name, texts in form.errors.items()}
            return JsonResponse({"ok": False, "errors": errors}, status=400)
        return self.render_to_response(self.get_context_data(form=form), status=400)


class LegalView(TemplateView):
    """Privacy policy and Terms. The page opens only when admin has written the text."""

    template_name = "frontend/legal.html"
    title = ""
    field = ""

    def get_context_data(self, **kwargs):
        text = getattr(SiteSettings.load(), self.field)
        if not text.strip():
            raise Http404
        return super().get_context_data(title=self.title, text=text, **kwargs)


class NewsletterView(FormView):
    """
    Saves an email from the footer. The page sends it in the background and gets
    JSON. Without JavaScript, the person comes back to the same page.
    """

    form_class = NewsletterForm
    http_method_names = ["post"]

    def form_valid(self, form):
        form.save()
        return self.answer(True, SiteSettings.load().newsletter_thanks)

    def form_invalid(self, form):
        errors = form.errors.get("email") or ["Please try again."]
        return self.answer(False, errors[0])

    def answer(self, is_ok, text):
        if self.request.headers.get("Accept") == "application/json":
            return JsonResponse({"ok": is_ok, "text": text}, status=200 if is_ok else 400)
        add = messages.success if is_ok else messages.error
        add(self.request, text)
        back = self.request.POST.get("next", "")
        hosts = {self.request.get_host()}
        if not url_has_allowed_host_and_scheme(back, allowed_hosts=hosts):
            back = "core:home"
        return redirect(back)


def split_title(title):
    """Two lines of almost the same length: one above the hands, one below."""
    words = title.split()
    if len(words) < 2:
        return [title]
    halves = [
        (" ".join(words[:cut]), " ".join(words[cut:])) for cut in range(1, len(words))
    ]
    return list(min(halves, key=lambda pair: max(map(len, pair))))
