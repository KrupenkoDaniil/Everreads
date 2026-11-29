from django.contrib.auth.forms import AuthenticationForm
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
