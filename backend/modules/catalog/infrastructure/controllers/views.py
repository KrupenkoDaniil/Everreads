from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render

from ...core.domain.edition import EditionId
from ...core.services.queries import CatalogQueries
from .forms import CatalogYearFilterForm


class CatalogController:
    def __init__(self, queries: CatalogQueries) -> None:
        self.queries = queries

    def index(self, request: HttpRequest) -> HttpResponse:
        query = request.GET.get("q", "").strip()
        year_filter = CatalogYearFilterForm(request.GET)
        active_years = {}
        editions = []
        if year_filter.is_valid():
            active_years = year_filter.cleaned_data
            editions = self.queries.list_editions(
                query, year_from=active_years["from"], year_to=active_years["to"]
            )
        context = {
            "editions": editions,
            "query": query,
            "year_filter": year_filter,
            "active_years": active_years,
        }
        return render(request, "catalog/index.html", context)

    def detail(self, request: HttpRequest, edition_id: int) -> HttpResponse:
        edition = self.queries.get_edition(EditionId(edition_id))
        if edition is None:
            raise Http404("Издание не найдено")
        return render(request, "catalog/detail.html", {"edition": edition})
