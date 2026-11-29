from django import forms
from django.contrib.auth.forms import AuthenticationForm, UsernameField
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator

from ...models import Account


class AccountLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("label_suffix", "")
        super().__init__(*args, **kwargs)
        identifier = self.fields["username"]
        max_length = max(Account._meta.get_field("username").max_length, Account._meta.get_field("email").max_length)
        identifier.label = "Логин или email"
        identifier.max_length = max_length
        identifier.widget.attrs["maxlength"] = max_length
        identifier.validators.append(MaxLengthValidator(max_length))
        self.error_messages = {
            "invalid_login": "Проверьте логин или email и пароль и попробуйте снова.",
            "inactive": "Этот аккаунт недоступен для входа.",
        }


class RegistrationForm(forms.Form):
    username = UsernameField(
        label="Логин",
        max_length=Account._meta.get_field("username").max_length,
        validators=[Account.username_validator],
        widget=forms.TextInput(attrs={"autocomplete": "username", "autocapitalize": "none"}),
    )
    email = forms.EmailField(
        label="Email",
        max_length=Account._meta.get_field("email").max_length,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )
    password = forms.CharField(
        label="Пароль",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def clean_email(self) -> str:
        return Account.objects.normalize_email(self.cleaned_data["email"])

    def clean(self):
        data = super().clean()
        if "password" in data:
            candidate = Account(username=data.get("username", ""), email=data.get("email", ""))
            try:
                validate_password(data["password"], user=candidate)
            except ValidationError as error:
                self.add_error("password", error)
        return data
