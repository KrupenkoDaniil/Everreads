from collections.abc import Callable

from django.http import HttpResponse
from django.urls import URLPattern, path

from .controllers.catalog_view import CatalogView

app_name = "catalog"


def build_urlpatterns(
    view: CatalogView,
    isbn_request_view: Callable[..., HttpResponse],
) -> list[URLPattern]:
    return [
        path("", view.index, name="index"),
        path("isbn/", isbn_request_view, name="isbn_request"),
        path("<int:edition_id>/", view.detail, name="detail"),
    ]
