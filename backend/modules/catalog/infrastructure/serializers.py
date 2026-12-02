"""Translate catalog objects into the explicit JSON contract used by the browser."""

from django.urls import reverse

from ..core.domain.edition import Edition
from .forms import CatalogFilterForm


def edition_data(edition: Edition, author_names: str, *, in_basket: bool, in_library: bool) -> dict:
    return {
        "edition_id": edition.edition_id,
        "title": edition.title,
        "isbn": edition.isbn,
        "author_names": author_names,
        "publication_year": edition.publication_year,
        "genres": edition.genres,
        "publisher": edition.publisher,
        "language": edition.language,
        "page_count": edition.page_count,
        "annotation": edition.annotation,
        "cover_url": edition.cover_url,
        "cover_credit": edition.cover_credit,
        "in_basket": in_basket,
        "in_library": in_library,
        "urls": {
            "detail": reverse("catalog:detail", args=[edition.edition_id]),
            "basket_add": reverse("basket:add", args=[edition.edition_id]),
            "library_add": reverse("library:add", args=[edition.edition_id]),
            "basket": reverse("basket:index"),
            "library": reverse("library:index"),
        },
    }


def filter_data(form: CatalogFilterForm) -> dict:
    return {
        name: {
            "label": field.label,
            "value": form[name].value(),
            "errors": list(form[name].errors),
            "choices": [
                {"value": str(value), "label": str(label)}
                for value, label in getattr(field, "choices", ())
            ],
        }
        for name, field in form.fields.items()
    }
