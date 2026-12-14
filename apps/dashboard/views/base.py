"""
Shared code for every dashboard section: list, add, edit, delete, show/hide.

How to make a new section:
1. Write a class that uses Section (see training.py).
2. Add it to SECTIONS in urls.py.
3. Add it to MENU in menu.py.
"""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import ProtectedError, Q
from django.forms import modelform_factory
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.generic import CreateView, DeleteView, ListView, UpdateView, View

from apps.accounts.mixins import AdminRequiredMixin

from ..display import page_url
from ..forms import DashboardForm
from ..menu import SUPERUSER_ONLY, build_menu


class DashboardMixin(AdminRequiredMixin):
    """Admin check and menu, for every dashboard page."""

    section = ""

    def test_func(self):
        if self.section in SUPERUSER_ONLY and not self.request.user.is_superuser:
            return False
        return super().test_func()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["menu"] = build_menu(self.section, self.request.user)
        context["section"] = self.section
        context["links"] = [
            {
                "label": "Overview",
                "icon": "home",
                "url": reverse("dashboard:home"),
                "is_current": self.section == "home",
            }
        ]
        context["home_url"] = reverse("dashboard:home")
        context["logout_url"] = reverse("dashboard:logout")
        return context


class Section(DashboardMixin):
    """Settings of one section. Each section changes only what it needs."""

    model = None
    queryset = None
    section = ""  # key, used in URL names. Example: "course"
    title = ""  # Example: "Courses"
    one = ""  # Example: "course"
    about = ""  # one line that explains the page

    # List page
    columns = []  # (heading, field name or function)
    search_fields = []
    filters = []  # field names
    ordering = None  # empty = use the order of the model

    # Add and edit pages
    fields = None  # simple form: only field names
    edit_form = None  # or a form class
    prefill = []  # fields that a link can fill. Example: ?batch=5
    needs = []  # (model, section, message): what must exist before adding
    locks = {}  # {field: model}: lock this row while saving
    page_mixins = {}  # special code for one page. Example: {"add": MyMixin}

    # What admin can do
    can_add = True
    can_delete = True
    can_toggle = False  # Show / Hide button
    actions = {}  # quick buttons, see ClientSection in people.py
    delete_hint = ""

    def get_summary(self, item):
        """Facts above the edit form: list of (label, value)."""
        return []

    def get_related(self, item):
        """Small tables under the edit form. Use display.table()."""
        return []

    def before_save(self, item):
        """Change the item just before it is saved."""

    def after_save(self, item):
        """Run something after the item is saved."""

    def why_not_delete(self, item):
        """Return a message to stop the delete."""
        return ""

    def delete_item(self, item):
        item.delete()

    def get_success_url(self):
        return page_url(self.section, "list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            title=self.title,
            one=self.one,
            about=self.about,
            list_url=page_url(self.section, "list"),
        )
        return context

    def go_back(self):
        """Back to the same search and page, but never to another website."""
        back = self.request.POST.get("next", "")
        hosts = {self.request.get_host()}
        if url_has_allowed_host_and_scheme(back, allowed_hosts=hosts):
            return redirect(back)
        return redirect(self.get_success_url())


class ContentSection(Section):
    """For website content that has a Show / Hide button."""

    can_toggle = True


class ListPage(Section, ListView):
    """Table with search, filters and pages."""

    template_name = "backend/list.html"
    paginate_by = 20

    def get_ordering(self):
        return self.ordering or self.model._meta.ordering

    def get_choices(self, name):
        """Options of one filter, taken from the model."""
        field = self.model._meta.get_field(name)
        if field.is_relation:
            return [(item.pk, str(item)) for item in field.related_model.objects.all()]
        return field.choices

    def get_filters(self):
        filters = [
            (name, self.model._meta.get_field(name).verbose_name, self.get_choices(name))
            for name in self.filters
        ]
        if self.can_toggle:
            shown = [("True", "Shown"), ("False", "Hidden")]
            filters.append(("is_active", "website", shown))
        return filters

    def get_queryset(self):
        queryset = super().get_queryset()
        words = self.request.GET.get("q", "").strip()
        if words:
            query = Q()
            for field in self.search_fields:
                query |= Q(**{f"{field}__icontains": words})
            queryset = queryset.filter(query)

        self.filter_boxes = []
        for name, label, choices in self.get_filters():
            choices = [(str(value), text) for value, text in choices]
            selected = self.request.GET.get(name, "")
            if selected in dict(choices):
                queryset = queryset.filter(**{name: selected})
            self.filter_boxes.append(
                {
                    "name": name,
                    "label": label,
                    "choices": choices,
                    "selected": selected,
                }
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["headings"] = [heading for heading, value in self.columns]
        context["rows"] = [self.make_row(item) for item in context["object_list"]]
        context["filters"] = self.filter_boxes
        context["search"] = self.request.GET.get("q", "")
        context["is_filtered"] = any(self.request.GET.values())
        context["can_toggle"] = self.can_toggle
        context["add_url"] = page_url(self.section, "add") if self.can_add else ""
        return context

    def make_row(self, item):
        cells = [
            value(item) if callable(value) else getattr(item, value)
            for heading, value in self.columns
        ]
        return {
            "item": item,
            "cells": cells,
            "edit_url": page_url(self.section, "edit", item.pk),
            "delete_url": (
                page_url(self.section, "delete", item.pk) if self.can_delete else ""
            ),
            "toggle_url": (
                page_url(self.section, "toggle", item.pk) if self.can_toggle else ""
            ),
            "actions": [
                (action["label"], page_url(self.section, "action", item.pk, key))
                for key, action in self.actions.items()
                if action["show"](item)
            ],
        }


class FormPage(Section):
    template_name = "backend/form.html"

    def get_form_class(self):
        if self.edit_form:
            return self.edit_form
        return modelform_factory(self.model, form=DashboardForm, fields=self.fields)

    def post(self, request, *args, **kwargs):
        """Two people who save at the same moment must wait for each other."""
        with transaction.atomic():
            for field, model in self.locks.items():
                pk = request.POST.get(field, "")
                if pk.isdecimal():
                    model.objects.select_for_update().filter(pk=pk).first()
            return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        self.before_save(form.instance)
        response = super().form_valid(form)
        self.after_save(self.object)
        messages.success(self.request, f"“{self.object}” is saved.")
        return response


class AddPage(FormPage, CreateView):
    def get(self, request, *args, **kwargs):
        for model, section, message in self.needs:
            if not model.objects.exists():
                messages.info(request, message)
                return redirect(page_url(section, "add"))
        return super().get(request, *args, **kwargs)

    def get_initial(self):
        initial = super().get_initial()
        for name in self.prefill:
            if name in self.request.GET:
                initial[name] = self.request.GET[name]
        return initial


class EditPage(FormPage, UpdateView):
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        saved = self.get_object()  # what is saved now, not what admin typed
        context["heading"] = str(saved)
        context["summary"] = self.get_summary(saved)
        context["related"] = self.get_related(saved)
        return context


class DeletePage(Section, DeleteView):
    template_name = "backend/confirm_delete.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["can_toggle"] = self.can_toggle
        return context

    def form_valid(self, form):
        name = str(self.object)
        hint = "You can hide it." if self.can_toggle else self.delete_hint
        problem = self.why_not_delete(self.object)
        if not problem:
            try:
                self.delete_item(self.object)
            except ProtectedError:
                problem = (
                    f"“{name}” is used in other places, so it cannot be deleted. {hint}"
                )
        if problem:
            messages.error(self.request, problem)
        else:
            messages.success(self.request, f"“{name}” is deleted.")
        return redirect(self.get_success_url())


class TogglePage(Section, View):
    """The Show / Hide button."""

    http_method_names = ["post"]

    def post(self, request, pk):
        item = get_object_or_404(self.model, pk=pk)
        item.is_active = not item.is_active
        try:
            item.validate_constraints()
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
            return self.go_back()
        item.save(update_fields=["is_active", "updated_at"])
        state = "shown on" if item.is_active else "hidden from"
        messages.success(request, f"“{item}” is now {state} the website.")
        return self.go_back()


class ActionPage(Section, View):
    """Quick buttons in the list, like Approve."""

    http_method_names = ["post"]

    def post(self, request, pk, action):
        if action not in self.actions:
            raise Http404
        item = get_object_or_404(self.model, pk=pk)
        details = self.actions[action]
        if not details["show"](item):
            messages.error(request, f"“{item}” was already changed.")
            return self.go_back()
        for field, value in details["change"].items():
            setattr(item, field, value)
        item.save(update_fields=[*details["change"], "updated_at"])
        messages.success(request, f"“{item}”: {details['done']}")
        return self.go_back()
