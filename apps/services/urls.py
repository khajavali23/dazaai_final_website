from django.urls import path, re_path

from . import views

app_name = "services"

urlpatterns = [
    path("company/quotes/", views.ClientQuotesView.as_view(), name="client_quotes"),
    path(
        "company/quotes/add/",
        views.ClientQuoteAddView.as_view(),
        name="client_quote_add",
    ),
    path(
        "company/quotes/<int:pk>/",
        views.ClientQuoteView.as_view(),
        name="client_quote",
    ),
    re_path(
        r"^company/quotes/(?P<pk>[0-9]+)/(?P<answer>accept|reject)/$",
        views.ClientQuoteAnswerView.as_view(),
        name="client_quote_answer",
    ),
]
