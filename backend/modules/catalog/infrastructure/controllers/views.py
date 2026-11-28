from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from ...core.services.queries import list_editions
from ..db.repositoriesImpl import DjangoEditionRepository


def index(request: HttpRequest) -> HttpResponse:
    editions = list_editions(DjangoEditionRepository())
    return render(request, "catalog/index.html", {"editions": editions})
