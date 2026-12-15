from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = "apps.accounts"
    verbose_name = "Users and Profiles"

    def ready(self):
        from . import devices  # noqa: F401  listens for logins
