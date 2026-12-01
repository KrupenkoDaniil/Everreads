from django import forms

from ..core.domain.isbn import normalize_isbn


class IsbnRequestForm(forms.Form):
    isbn = forms.CharField(
        label="ISBN электронного издания",
        max_length=32,
        widget=forms.TextInput(attrs={"autocomplete": "off", "spellcheck": "false"}),
    )

    def clean_isbn(self) -> str:
        try:
            return normalize_isbn(self.cleaned_data["isbn"])
        except ValueError as error:
            raise forms.ValidationError(str(error)) from error
