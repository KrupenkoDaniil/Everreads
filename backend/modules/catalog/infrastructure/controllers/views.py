from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render

from ...core.domain.edition import EditionId
from ...core.services.queries import CatalogQueries


class CatalogController:
    def __init__(self, queries: CatalogQueries) -> None:
        self.queries = queries

    def index(self, request: HttpRequest) -> HttpResponse:
        query = request.GET.get("q", "").strip()
        editions = self.queries.list_editions(query)
        return render(request, "catalog/index.html", {"editions": editions, "query": query})

    def detail(self, request: HttpRequest, edition_id: int) -> HttpResponse:
        edition = self.queries.get_edition(EditionId(edition_id))
        if edition is None:
            raise Http404("Издание не найдено")
        return render(request, "catalog/detail.html", {"edition": edition})
