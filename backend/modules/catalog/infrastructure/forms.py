import re
from collections.abc import Iterable
from typing import Any

from django import forms
from django.http import QueryDict

from ..core.catalog_sort import CatalogSort
from ..core.domain.author import Author
from ..core.domain.edition import Genre

"""
Form Model description for filtering catalog. HTML form sends data from browser, this class sets what values form expects and how to validate them. 
It is used in the controller to validate the data from the request and then pass it to the catalog service for filtering.
"""


class CatalogFilterForm(forms.Form):
    def __init__(
        self,
        data: QueryDict | None = None,
        *,
        authors: Iterable[Author],
        publishers: Iterable[str],
        genres: Iterable[Genre],
        languages: Iterable[str],
    ) -> None:
        super().__init__(data)
        self.fields["from"] = forms.IntegerField(label="От", required=False)
        self.fields["to"] = forms.IntegerField(label="До", required=False)
        self.fields["author"] = forms.TypedMultipleChoiceField(
            label="Авторы",
            choices=[(author.author_id, author.name) for author in authors],
            coerce=int,
            required=False,
            widget=forms.CheckboxSelectMultiple,
        )
        self.fields["isbn"] = forms.CharField(label="ISBN", required=False)
        self.fields["publisher"] = forms.MultipleChoiceField(
            label="Издательство",
            choices=[(publisher, publisher) for publisher in publishers],
            required=False,
            widget=forms.CheckboxSelectMultiple,
        )
        self.fields["genre"] = forms.MultipleChoiceField(
            label="Жанры",
            choices=[(genre, genre) for genre in genres],
            required=False,
            widget=forms.CheckboxSelectMultiple,
        )
        self.fields["language"] = forms.MultipleChoiceField(
            label="Язык издания",
            choices=[(language, language) for language in languages],
            required=False,
            widget=forms.CheckboxSelectMultiple,
        )
        self.fields["sort"] = forms.TypedChoiceField(
            label="Сортировка",
            label_suffix="",
            widget=forms.Select(attrs={"form": "catalog-filters"}),
            choices=[
                (CatalogSort.TITLE_ASC, "Название А–Я"),
                (CatalogSort.TITLE_DESC, "Название Я–А"),
                (CatalogSort.YEAR_DESC, "Сначала новые"),
                (CatalogSort.YEAR_ASC, "Сначала ранние"),
            ],
            coerce=CatalogSort,
            initial=CatalogSort.TITLE_ASC,
            empty_value=CatalogSort.TITLE_ASC,
            required=False,
        )

    def clean_isbn(self) -> str:
        return re.sub(r"[-\s]", "", self.cleaned_data["isbn"])

    def clean(self) -> dict[str, Any]:
        values = super().clean()
        year_from = values.get("from")
        year_to = values.get("to")
        if year_from is not None and year_to is not None and year_from > year_to:
            self.add_error("to", "Начальный год должен быть не позже конечного.")
        return values
