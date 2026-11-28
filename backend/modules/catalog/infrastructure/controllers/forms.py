from django import forms
from django.http import QueryDict

"""
Form Model description for filtering catalog. HTML form sends data from browser, this class sets what values form expects and how to validate them. 
It is used in the controller to validate the data from the request and then pass it to the repository for filtering.
"""

class CatalogYearFilterForm(forms.Form):
    def __init__(self, data: QueryDict | None = None) -> None:
        super().__init__(data)
        self.fields["from"] = forms.IntegerField(label="От", required=False)
        self.fields["to"] = forms.IntegerField(label="До", required=False)

    def clean(self) -> dict[str, int | None]:
        values = super().clean()
        year_from = values.get("from")
        year_to = values.get("to")
        if year_from is not None and year_to is not None and year_from > year_to:
            self.add_error("to", "Начальный год должен быть не позже конечного.")
        return values
