from collections.abc import Callable

from django.db import DatabaseError
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils.decorators import method_decorator
from django.views.decorators.vary import vary_on_headers

from modules.accounts.core.domain.account import AccountId

from ...core.domain.author import AuthorId
from ...core.domain.edition import EditionId, Genre
from ...core.services.catalog_service import CatalogService
from ..forms import CatalogFilterForm


_RESULTS_MEDIA_TYPE = "text/vnd.everreads.catalog-results+html"


class CatalogView:
    def __init__(
        self,
        service: CatalogService,
        *,
        basket_contains: Callable[[AccountId, EditionId], bool],
        basket_edition_ids: Callable[[AccountId], tuple[EditionId, ...]],
        library_contains: Callable[[AccountId, EditionId], bool],
        library_edition_ids: Callable[[AccountId], tuple[EditionId, ...]],
    ) -> None:
        self.service = service
        self.basket_contains = basket_contains
        self.basket_edition_ids = basket_edition_ids
        self.library_contains = library_contains
        self.library_edition_ids = library_edition_ids

    @method_decorator(vary_on_headers("Accept"))
    def index(self, request: HttpRequest) -> HttpResponse:
        query = request.GET.get("q", "").strip()
        fragment = request.get_preferred_type(("text/html", _RESULTS_MEDIA_TYPE)) == _RESULTS_MEDIA_TYPE
        try:
            page_number = max(1, int(request.GET.get("page", "1")))
        except ValueError:
            page_number = 1

        try:
            authors = self.service.list_authors()
            catalog_filter = CatalogFilterForm(
                request.GET,
                authors=authors,
                publishers=self.service.list_publishers(),
                genres=self.service.list_genres(),
                languages=self.service.list_languages(),
            )
            active_filters = {}
            page = None
            if catalog_filter.is_valid():
                active_filters = catalog_filter.cleaned_data
                page = self.service.list_editions(
                    query,
                    page=page_number,
                    year_from=active_filters["from"],
                    year_to=active_filters["to"],
                    author_ids=tuple(AuthorId(value) for value in active_filters["author"]),
                    isbn=active_filters["isbn"],
                    publishers=tuple(active_filters["publisher"]),
                    genres=tuple(Genre(value) for value in active_filters["genre"]),
                    languages=tuple(active_filters["language"]),
                    order=active_filters["sort"],
                )
        except DatabaseError:
            if fragment:
                return HttpResponse(status=503)
            return self._render_unavailable(request, "Не удалось загрузить каталог.")

        editions = page.editions if page else []
        author_names_by_id = {author.author_id: author.name for author in authors}
        context = {
            "editions": editions,
            "page": page,
            "editions_with_authors": [
                (edition, self._format_author_names(edition.author_ids, author_names_by_id))
                for edition in editions
            ],
            "query": query,
            "basket_edition_ids": set(),
            "library_edition_ids": set(),
            "catalog_filter": catalog_filter,
            "active_filters": active_filters,
            "has_filters": any(field != "sort" for field in catalog_filter.changed_data),
        }
        if editions and request.user.is_authenticated:
            account_id = AccountId(request.user.pk)
            try:
                context["basket_edition_ids"] = set(self.basket_edition_ids(account_id))
            except DatabaseError:
                context["basket_unavailable"] = True
            try:
                context["library_edition_ids"] = set(self.library_edition_ids(account_id))
            except DatabaseError:
                context["library_unavailable"] = True
        if fragment:
            return render(request, "catalog/_results.html", context, content_type=_RESULTS_MEDIA_TYPE)
        return render(request, "catalog/index.html", context)

    def detail(self, request: HttpRequest, edition_id: int) -> HttpResponse:
        try:
            edition = self.service.get_edition(EditionId(edition_id))
            if edition is None:
                raise Http404("Издание не найдено")
            authors = self.service.list_authors(author_ids=edition.author_ids)
        except DatabaseError:
            return self._render_unavailable(request, "Не удалось загрузить карточку издания.")

        author_names_by_id = {author.author_id: author.name for author in authors}
        context = {
            "edition": edition,
            "author_names": self._format_author_names(edition.author_ids, author_names_by_id),
        }
        if request.user.is_authenticated:
            account_id = AccountId(request.user.pk)
            try:
                context["in_basket"] = self.basket_contains(account_id, edition.edition_id)
            except DatabaseError:
                context["basket_unavailable"] = True
            try:
                context["in_library"] = self.library_contains(account_id, edition.edition_id)
            except DatabaseError:
                context["library_unavailable"] = True
        return render(request, "catalog/detail.html", context)

    @staticmethod
    def _render_unavailable(request: HttpRequest, message: str) -> HttpResponse:
        return render(
            request,
            "catalog/unavailable.html",
            {"message": message, "retry_url": request.get_full_path()},
            status=503,
        )

    @staticmethod
    def _format_author_names(author_ids: tuple[AuthorId, ...], author_names_by_id: dict[AuthorId, str]) -> str:
        return ", ".join(
            author_names_by_id[author_id]
            for author_id in author_ids
            if author_id in author_names_by_id
        )
