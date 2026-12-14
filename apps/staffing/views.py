"""Hiring request pages for companies."""
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.generic import CreateView

from apps.accounts.portal import ClientMixin, PortalFormMixin, PortalPage
from apps.core.display import show_badge, show_day, table

from .forms import ClientHiringForm
from .models import HiringRequest


class ClientRequestsView(ClientMixin, PortalPage):
    menu = "staffing:client_requests"

    def get_page(self):
        requests = self.company.hiring_requests.select_related("service")
        return {
            "title": "Hiring requests",
            "about": "Tell us who you need. Our team finds the people for you.",
            "button": ("Ask for people", reverse("staffing:client_request_add")),
            "related": [
                table(
                    "Requests",
                    ["Job", "Service", "People", "Sent on", "Status"],
                    [
                        (
                            reverse("staffing:client_request", args=[item.pk]),
                            [
                                item.job_title,
                                item.service,
                                item.positions,
                                show_day(item.created_at),
                                show_badge(item),
                            ],
                        )
                        for item in requests
                    ],
                    empty="You have not sent a request yet.",
                )
            ],
        }


class ClientRequestAddView(ClientMixin, PortalFormMixin, CreateView):
    menu = "staffing:client_requests"
    form_class = ClientHiringForm
    back = ("Back to hiring requests", "staffing:client_requests")
    title = "Ask for people"
    button = "Send request"
    done = "Your request is sent. Our team will contact you."

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["instance"] = HiringRequest(client=self.company)
        return kwargs


class ClientRequestView(ClientMixin, PortalPage):
    menu = "staffing:client_requests"

    def get_page(self):
        item = get_object_or_404(
            self.company.hiring_requests.select_related("service", "industry"),
            pk=self.kwargs["pk"],
        )
        return {
            "title": item.job_title,
            "about": "To change this request, please contact our team.",
            "back": ("Back to hiring requests", reverse("staffing:client_requests")),
            "summary": [
                ("Status", show_badge(item)),
                ("Service", item.service),
                ("People", item.positions),
                ("Place", item.location or "-"),
                ("Work", item.get_work_mode_display()),
                ("Needed by", show_day(item.needed_by)),
                ("Skills", item.skills_required or "-"),
                ("About the work", item.description),
            ],
        }
