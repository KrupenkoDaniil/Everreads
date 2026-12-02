from django.conf import settings
from django.contrib import messages
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.views import INTERNAL_RESET_SESSION_TOKEN, PasswordResetConfirmView
from django.db import DatabaseError
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.views.decorators.cache import never_cache
from django.views.generic import FormView

from ...core.domain.account import AccountId
from ...core.services.password_reset_service import request_password_reset, reset_password
from ..db.password_reset_impl import DjangoPasswordResetCandidate, DjangoPasswordResetRepository
from ..mail import send_password_reset


@method_decorator(never_cache, name="dispatch")
class AccountPasswordResetView(FormView):
    form_class = PasswordResetForm
    template_name = "accounts/password_reset.html"
    success_url = reverse_lazy("accounts:password_reset_sent")

    def form_valid(self, form):
        try:
            if not settings.ACCOUNT_EMAIL_ENABLED:
                raise OSError("Account email is disabled.")
            request_password_reset(
                form.cleaned_data["email"],
                repository=DjangoPasswordResetRepository(),
                send_link=self._send_link, # define a method to send the reset link
            )
        except (OSError, DatabaseError):
            form.add_error(None, "Не удалось отправить ссылку. Попробуйте ещё раз.")
            return self.render_to_response(self.get_context_data(form=form), status=503)
        return super().form_valid(form)

    def _send_link(self, email: str, account_id: AccountId, proof: str) -> None:
        path = reverse(
            "accounts:password_reset_confirm",
            kwargs={"uidb64": urlsafe_base64_encode(force_bytes(account_id)), "token": proof},
        )
        send_password_reset(email, self.request.build_absolute_uri(path))


class AccountPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:login")

    def get_user(self, uidb64):
        user = super().get_user(uidb64)
        if user is not None and user.is_active and user.has_usable_password():
            return user
        return None

    def form_valid(self, form):
        proof = self.request.session[INTERNAL_RESET_SESSION_TOKEN]
        try:
            changed = reset_password(DjangoPasswordResetCandidate(self.user), proof, form.cleaned_data["new_password1"])
        except DatabaseError:
            form.add_error(None, "Не удалось сохранить новый пароль. Попробуйте ещё раз.")
            return self.render_to_response(self.get_context_data(form=form), status=503)

        if not changed:
            self.validlink = False
            return self.render_to_response(self.get_context_data(form=None))

        del self.request.session[INTERNAL_RESET_SESSION_TOKEN]
        messages.success(self.request, "Пароль изменён. Войдите с новым паролем.")
        return redirect(self.get_success_url())
