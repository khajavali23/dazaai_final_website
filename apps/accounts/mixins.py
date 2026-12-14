"""Role checks for views, such as student only or client only."""
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy


class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Only admins can open the page.
    Visitors go to the login page. Other roles get a 403 error.
    """

    login_url = reverse_lazy("dashboard:login")

    def test_func(self):
        return self.request.user.is_admin
