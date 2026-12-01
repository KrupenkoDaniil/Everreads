from django.urls import URLPattern, path

from .controllers.library_view import LibraryView


app_name = "library"


def build_urlpatterns(view: LibraryView) -> list[URLPattern]:
    return [
        path("", view.index, name="index"),
        path("<int:edition_id>/add/", view.add, name="add"),
        path("<int:entry_id>/remove/", view.remove, name="remove"),
    ]
