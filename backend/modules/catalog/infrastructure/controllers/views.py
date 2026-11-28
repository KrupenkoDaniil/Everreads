from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render

from ...core.domain.author import AuthorId
from ...core.domain.edition import EditionId, Genre
from ...core.services.queries import CatalogQueries
from .forms import CatalogFilterForm


class CatalogController:
    def __init__(self, queries: CatalogQueries) -> None:
        self.queries = queries

    def index(self, request: HttpRequest) -> HttpResponse:
        query = request.GET.get("q", "").strip()
        catalog_filter = CatalogFilterForm(
            request.GET,
            authors=self.queries.list_authors(),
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
        context = {
            "editions": editions,
            "query": query,
            "catalog_filter": catalog_filter,
            "active_filters": active_filters,
            "has_filters": any(field != "sort" for field in catalog_filter.changed_data),
        }
        return render(request, "catalog/index.html", context)

    def detail(self, request: HttpRequest, edition_id: int) -> HttpResponse:
        edition = self.queries.get_edition(EditionId(edition_id))
        if edition is None:
            raise Http404("Издание не найдено")
        return render(request, "catalog/detail.html", {"edition": edition})
