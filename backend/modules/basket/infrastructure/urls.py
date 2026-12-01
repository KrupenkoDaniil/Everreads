from django.urls import URLPattern, path

from .controllers.basket_view import BasketView


app_name = "basket"


def build_urlpatterns(view: BasketView) -> list[URLPattern]:
    return [
        path("", view.index, name="index"),
        path("<int:edition_id>/add/", view.add, name="add"),
        path("<int:edition_id>/remove/", view.remove, name="remove"),
    ]
