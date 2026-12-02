from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.db import DatabaseError
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse, QueryDict
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST, require_safe

from modules.accounts.core.domain.account import AccountId
from modules.catalog.core.domain.edition import EditionId

from ...core.services.library_service import LibraryService


class LibraryView:
    pending_add_key = "library_pending_add"

    def __init__(self, service: LibraryService) -> None:
        self.service = service

    @method_decorator(require_safe)
    @method_decorator(login_required)
    def index(self, request: HttpRequest) -> HttpResponse:
        try:
            entries = self.service.list_entries(AccountId(request.user.pk))
        except DatabaseError:
            return render(request, "library/index.html", {"library_unavailable": True}, status=503)
        return render(request, "library/index.html", {"entries": entries})

    @method_decorator(require_POST)
    def add(self, request: HttpRequest, edition_id: int) -> HttpResponse:
        catalog_query = request.POST.get("catalog_query")
        respond_with_json = request.get_preferred_type(("text/html", "application/json")) == "application/json"
        if not request.user.is_authenticated:
            request.session[self.pending_add_key] = (edition_id, catalog_query)
            login_redirect = redirect_to_login(self._resume_url(edition_id))
            if respond_with_json:
                return JsonResponse({"login_url": login_redirect.url}, status=401)
            return login_redirect
        return self._add_to_library(request, edition_id, catalog_query, respond_with_json=respond_with_json)

    @method_decorator(require_POST)
    def remove(self, request: HttpRequest, entry_id: int) -> HttpResponse:
        if not request.user.is_authenticated:
            return redirect_to_login(reverse("library:index"))
        try:
            self.service.remove_entry(AccountId(request.user.pk), entry_id)
        except DatabaseError:
            messages.error(request, "Не удалось убрать книгу из библиотеки. Попробуйте ещё раз.")
        return redirect("library:index")

    def resume_after_login(self, request: HttpRequest, redirect_url: str) -> HttpResponse | None:
        pending_add = request.session.pop(self.pending_add_key, None)
        if pending_add is None:
            return None
        edition_id, catalog_query = pending_add
        if redirect_url != self._resume_url(edition_id):
            return None
        return self._add_to_library(request, edition_id, catalog_query)

    @staticmethod
    def _resume_url(edition_id: int) -> str:
        return reverse("library:index", query={"add": edition_id})

    def _add_to_library(
        self, request: HttpRequest, edition_id: int, catalog_query: str | None, *, respond_with_json: bool = False
    ) -> HttpResponse:
        try:
            found = self.service.add_edition(AccountId(request.user.pk), EditionId(edition_id))
        except DatabaseError:
            error = "Не удалось добавить книгу в библиотеку. Попробуйте ещё раз."
            if respond_with_json:
                return JsonResponse({"error": error}, status=503)
            messages.error(request, error)
        else:
            if not found:
                if respond_with_json:
                    return JsonResponse({"error": "Издание не найдено."}, status=404)
                raise Http404("Издание не найдено")
            if respond_with_json:
                return JsonResponse({"added": True})
        if catalog_query is not None:
            return redirect(reverse("catalog:index", query=QueryDict(catalog_query)))
        return redirect("catalog:detail", edition_id=edition_id)
