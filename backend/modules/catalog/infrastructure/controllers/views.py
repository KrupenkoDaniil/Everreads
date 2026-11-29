import logging

from django.db import DatabaseError
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render

from ...core.domain.author import AuthorId
from ...core.domain.edition import EditionId, Genre
from ...core.services.queries import CatalogQueries
from .forms import CatalogFilterForm


logger = logging.getLogger(__name__)


class CatalogController:
    def __init__(self, queries: CatalogQueries) -> None:
        self.queries = queries

    def index(self, request: HttpRequest) -> HttpResponse:
        query = request.GET.get("q", "").strip()
        try:
            authors = self.queries.list_authors()
            catalog_filter = CatalogFilterForm(
                request.GET,
                authors=authors,
                publishers=self.queries.list_publishers(),
                genres=self.queries.list_genres(),
                languages=self.queries.list_languages(),
            )
            active_filters = {}
            editions = []
            if catalog_filter.is_valid():
                active_filters = catalog_filter.cleaned_data
                editions = self.queries.list_editions(
                    query,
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
            return self._render_unavailable(request, "Не удалось загрузить каталог.")

        author_names_by_id = {author.author_id: author.name for author in authors}
        context = {
            "editions": editions,
            "editions_with_authors": [
                (edition, self._format_author_names(edition.author_ids, author_names_by_id))
                for edition in editions
            ],
            "query": query,
            "catalog_filter": catalog_filter,
            "active_filters": active_filters,
            "has_filters": any(field != "sort" for field in catalog_filter.changed_data),
        }
        return render(request, "catalog/index.html", context)

    def detail(self, request: HttpRequest, edition_id: int) -> HttpResponse:
        try:
            edition = self.queries.get_edition(EditionId(edition_id))
            if edition is None:
                raise Http404("Издание не найдено")
            authors = self.queries.list_authors(author_ids=edition.author_ids)
        except DatabaseError:
            return self._render_unavailable(request, "Не удалось загрузить карточку издания.")

        author_names_by_id = {author.author_id: author.name for author in authors}
        context = {
            "edition": edition,
            "author_names": self._format_author_names(edition.author_ids, author_names_by_id),
        }
        return render(request, "catalog/detail.html", context)

    @staticmethod
    def _render_unavailable(request: HttpRequest, message: str) -> HttpResponse:
        logger.exception(message)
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
