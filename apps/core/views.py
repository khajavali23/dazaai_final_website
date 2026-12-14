"""Pages of the public website."""
from django.shortcuts import redirect
from django.templatetags.static import static
from django.views.generic import TemplateView

from .models import HeroSection, MenuItem, SiteSettings


def favicon(request):
    """Browsers ask for /favicon.ico on pages without an icon, like Django admin."""
    return redirect(static("backend/images/favicon.ico"))


class PageView(TemplateView):
    """
    Opening of each page. Home has its own design. The other pages are simple
    for now, and get their real design in a later step.
    """

    page = ""

    def get_template_names(self):
        if self.page == MenuItem.Page.HOME:
            return ["frontend/home.html"]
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
        return context


def split_title(title):
    """Two lines of almost the same length: one above the hands, one below."""
    words = title.split()
    if len(words) < 2:
        return [title]
    halves = [
        (" ".join(words[:cut]), " ".join(words[cut:])) for cut in range(1, len(words))
    ]
    return list(min(halves, key=lambda pair: max(map(len, pair))))
