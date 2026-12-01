from django.contrib.auth.views import LoginView
from django.db import DatabaseError

from ..forms import AccountLoginForm


class AccountLoginView(LoginView):
    authentication_form = AccountLoginForm
    template_name = "accounts/login.html"
    after_login = None

    def form_valid(self, form):
        response = super().form_valid(form)
        if self.after_login is not None:
            continuation = self.after_login(self.request, response.url)
            if continuation is not None:
                return continuation
        return response

    def post(self, request, *args, **kwargs):
        try:
            return super().post(request, *args, **kwargs)
        except DatabaseError:
            context = self.get_context_data(form=self.get_form_class()(), login_unavailable=True)
            return self.render_to_response(context, status=503)
