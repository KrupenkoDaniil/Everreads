from django.contrib.auth.views import LoginView
from django.db import DatabaseError

from ..forms import AccountLoginForm


class AccountLoginView(LoginView):
    authentication_form = AccountLoginForm
    template_name = "accounts/login.html"

    def post(self, request, *args, **kwargs):
        try:
            return super().post(request, *args, **kwargs)
        except DatabaseError:
            context = self.get_context_data(form=self.get_form_class()(), login_unavailable=True)
            return self.render_to_response(context, status=503)
