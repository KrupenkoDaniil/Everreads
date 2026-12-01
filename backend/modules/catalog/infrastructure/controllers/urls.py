from django.urls import URLPattern, path

from .catalog_view import CatalogController

app_name = "catalog"


def build_urlpatterns(controller: CatalogController) -> list[URLPattern]:
    return [
        path("", controller.index, name="index"),
        path("<int:edition_id>/", controller.detail, name="detail"),
    ]
