from django.urls import URLPattern, path

from .controllers.catalog_view import CatalogView

app_name = "catalog"


def build_urlpatterns(view: CatalogView) -> list[URLPattern]:
    return [
        path("", view.index, name="index"),
        path("<int:edition_id>/", view.detail, name="detail"),
    ]
