import logging

from django.contrib.auth.views import LoginView
from django.db import DatabaseError

from .forms import AccountLoginForm


logger = logging.getLogger(__name__)


class AccountLoginView(LoginView):
    authentication_form = AccountLoginForm
    template_name = "accounts/login.html"

    def post(self, request, *args, **kwargs):
        try:
            return super().post(request, *args, **kwargs)
        except DatabaseError:
            logger.exception("Не удалось завершить вход в аккаунт")
            context = self.get_context_data(form=self.get_form_class()(), login_unavailable=True)
            return self.render_to_response(context, status=503)
