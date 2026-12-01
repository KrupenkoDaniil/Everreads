from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LogoutView
from django.urls import path
from django.views.generic import TemplateView

from .controllers.password_reset_view import AccountPasswordResetConfirmView, AccountPasswordResetView
from .controllers.registration_view import RegistrationView, confirm_registration


app_name = "accounts"


def build_urlpatterns(login_view):
    return [
        path("login/", login_view, name="login"),
        path("logout/", LogoutView.as_view(), name="logout"),
        path("register/", RegistrationView.as_view(), name="register"),
        path(
            "register/sent/",
            TemplateView.as_view(template_name="accounts/registration_sent.html"),
            name="registration_sent",
        ),
        path("register/confirm/<slug:proof>/", confirm_registration, name="confirm_registration"),
        path("password-reset/", AccountPasswordResetView.as_view(), name="password_reset"),
        path(
            "password-reset/sent/",
            TemplateView.as_view(template_name="accounts/password_reset_sent.html"),
            name="password_reset_sent",
        ),
        path(
            "password-reset/<slug:uidb64>/<slug:token>/",
            AccountPasswordResetConfirmView.as_view(),
            name="password_reset_confirm",
        ),
        path("settings/", login_required(TemplateView.as_view(template_name="accounts/settings.html")), name="settings"),
    ]
