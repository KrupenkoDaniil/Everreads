from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import DatabaseError
from django.shortcuts import redirect
from django.views.generic import FormView

from ..isbn_form import IsbnRequestForm


class IsbnRequestView(LoginRequiredMixin, FormView):
    form_class = IsbnRequestForm
    template_name = "catalog/isbn_request.html"
    service = None
    requests = None

    def form_valid(self, form):
        isbn = form.cleaned_data["isbn"]
        try:
            edition_id = self.service.request_edition(isbn, self.request.user.pk, self.requests)
        except DatabaseError:
            form.add_error(None, "Не удалось завершить запрос. Попробуйте ещё раз.")
            return self.render_to_response(self.get_context_data(form=form), status=503)

        if edition_id is not None:
            messages.info(self.request, "Это издание уже есть в каталоге.")
            return redirect("catalog:detail", edition_id=edition_id)

        return redirect("catalog:index")
