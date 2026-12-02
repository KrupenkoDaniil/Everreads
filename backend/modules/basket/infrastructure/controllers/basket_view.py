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

from ...core.services.basket_service import BasketService


class BasketView:
    pending_edition_key = "basket_pending_edition"
    pending_catalog_query_key = "basket_pending_catalog_query"

    def __init__(self, service: BasketService) -> None:
        self.service = service

    @method_decorator(require_safe)
    @method_decorator(login_required)
    def index(self, request: HttpRequest) -> HttpResponse:
        try:
            items = self.service.get_items(AccountId(request.user.pk))
        except DatabaseError:
            return render(request, "basket/index.html", {"basket_error": "Не удалось загрузить корзину."}, status=503)
        return render(request, "basket/index.html", {"items": items})

    @method_decorator(require_POST)
    def add(self, request: HttpRequest, edition_id: int) -> HttpResponse:
        catalog_query = request.POST.get("catalog_query")
        respond_with_json = request.get_preferred_type(("text/html", "application/json")) == "application/json"
        if not request.user.is_authenticated:
            request.session[self.pending_edition_key] = edition_id
            request.session[self.pending_catalog_query_key] = catalog_query
            login_redirect = redirect_to_login(self._resume_url(edition_id))
            if respond_with_json:
                return JsonResponse({"login_url": login_redirect.url}, status=401)
            return login_redirect
        return self._add_to_basket(request, edition_id, catalog_query, respond_with_json=respond_with_json)

    def resume_after_login(self, request: HttpRequest, redirect_url: str) -> HttpResponse | None:
        edition_id = request.session.pop(self.pending_edition_key, None)
        catalog_query = request.session.pop(self.pending_catalog_query_key, None)
        if edition_id is None or redirect_url != self._resume_url(edition_id):
            return None
        return self._add_to_basket(request, edition_id, catalog_query)

    @staticmethod
    def _resume_url(edition_id: int) -> str:
        return reverse("basket:index", query={"add": edition_id})

    def _add_to_basket(
        self, request: HttpRequest, edition_id: int, catalog_query: str | None, *, respond_with_json: bool = False
    ) -> HttpResponse:
        account_id = AccountId(request.user.pk)
        try:
            found = self.service.add_edition(account_id, EditionId(edition_id))
            if found and respond_with_json:
                return JsonResponse({"basket_count": self.service.count(account_id)})
        except DatabaseError:
            error = "Не удалось подтвердить добавление в корзину. Попробуйте ещё раз."
            if respond_with_json:
                return JsonResponse({"error": error}, status=503)
            messages.error(request, error)
        else:
            if not found:
                if respond_with_json:
                    return JsonResponse({"error": "Издание не найдено."}, status=404)
                raise Http404("Издание не найдено")
        if catalog_query is not None:
            return redirect(reverse("catalog:index", query=QueryDict(catalog_query)))
        return redirect("catalog:detail", edition_id=edition_id)

    @method_decorator(require_POST)
    def remove(self, request: HttpRequest, edition_id: int) -> HttpResponse:
        if not request.user.is_authenticated:
            return redirect_to_login(reverse("basket:index"))
        try:
            self.service.remove_edition(AccountId(request.user.pk), EditionId(edition_id))
        except DatabaseError:
            return render(request, "basket/index.html", {
                "basket_error": "Не удалось подтвердить удаление из корзины.",
                "retry_edition_id": edition_id,
            }, status=503)
        return redirect("basket:index")
