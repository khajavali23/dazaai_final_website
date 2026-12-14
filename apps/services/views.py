"""Project quote pages for companies."""
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView

from apps.accounts.portal import (
    ClientMixin,
    PortalAction,
    PortalFormMixin,
    PortalPage,
)
from apps.core.display import file_link, show_badge, show_day, table
from apps.core.utils import rupees
from apps.payments import online
from apps.payments.display import payments_table

from .forms import ClientQuoteForm
from .models import QuoteRequest


class ClientQuotesView(ClientMixin, PortalPage):
    menu = "services:client_quotes"

    def get_page(self):
        quotes = self.company.quote_requests.select_related("service")
        return {
            "title": "Project quotes",
            "about": "Ask for a price for a website, app, video and more.",
            "button": ("Ask for a quote", reverse("services:client_quote_add")),
            "related": [
                table(
                    "Quotes",
                    ["Project", "Service", "Price", "Sent on", "Status"],
                    [
                        (
                            reverse("services:client_quote", args=[item.pk]),
                            [
                                item.project_title,
                                item.service,
                                rupees(item.quoted_amount)
                                if item.quoted_amount
                                else "Waiting",
                                show_day(item.created_at),
                                show_badge(item),
                            ],
                        )
                        for item in quotes
                    ],
                    empty="You have not asked for a quote yet.",
                )
            ],
        }


class ClientQuoteAddView(ClientMixin, PortalFormMixin, CreateView):
    menu = "services:client_quotes"
    form_class = ClientQuoteForm
    back = ("Back to project quotes", "services:client_quotes")
    title = "Ask for a quote"
    button = "Send request"
    done = "Your request is sent. We will send you a price soon."

    def get_form_kwargs(self):
        user = self.request.user
        kwargs = super().get_form_kwargs()
        kwargs["instance"] = QuoteRequest(
            client=self.company,
            company_name=self.company.company_name,
            name=(user.get_full_name() or self.company.company_name)[:100],
            email=user.email,
            phone=user.phone,
        )
        return kwargs


class ClientQuoteView(ClientMixin, PortalPage):
    menu = "services:client_quotes"

    def get_page(self):
        quote = get_object_or_404(
            self.company.quote_requests.select_related("service"), pk=self.kwargs["pk"]
        )
        summary = [
            ("Status", show_badge(quote)),
            ("Service", quote.service),
            ("Needed by", show_day(quote.needed_by)),
            ("Your file", file_link(quote.attachment, "Download")),
            ("What you need", quote.description),
        ]
        page = {
            "title": quote.project_title,
            "back": ("Back to project quotes", reverse("services:client_quotes")),
            "summary": summary,
            "related": [],
        }
        # Admin can type a price early. The company sees it only after it is sent.
        if quote.status in (QuoteRequest.Status.NEW, QuoteRequest.Status.REVIEWING):
            return page

        if quote.quoted_amount:
            summary += [
                ("Our price", rupees(quote.quoted_amount)),
                ("Message from us", quote.quote_message or "-"),
                ("Paid", rupees(quote.paid_amount)),
                ("Balance", rupees(quote.balance)),
            ]
            page["related"] = [payments_table(quote.payments.all())]
        if online.can_pay(quote):
            url = reverse("payments:pay_quote", args=[quote.pk])
            page["button"] = ("Pay online", url)
        if quote.status == QuoteRequest.Status.QUOTED:
            url = "services:client_quote_answer"
            page["buttons"] = [
                ("Accept this price", reverse(url, args=[quote.pk, "accept"]), ""),
                (
                    "Say no",
                    reverse(url, args=[quote.pk, "reject"]),
                    "button-light",
                ),
            ]
        return page


class ClientQuoteAnswerView(ClientMixin, PortalAction):
    next_url = reverse_lazy("services:client_quotes")

    def run(self):
        quote = get_object_or_404(
            self.company.quote_requests.select_for_update(of=("self",)),
            pk=self.kwargs["pk"],
        )
        if quote.status != QuoteRequest.Status.QUOTED:
            raise ValidationError("This quote is already answered.")
        if self.kwargs["answer"] == "accept":
            quote.status = QuoteRequest.Status.ACCEPTED
            message = "Thank you! Our team will contact you to start the work."
        else:
            quote.status = QuoteRequest.Status.REJECTED
            message = "You said no to this price."
        quote.save(update_fields=["status", "updated_at"])
        return message
