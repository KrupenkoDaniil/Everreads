from django.contrib.auth.backends import BaseBackend, ModelBackend
from django.contrib.auth.hashers import make_password
from django.http import HttpRequest

from ..core.services.sign_in_service import sign_in
from ..models import Account
from .db.account_impl import DjangoAccountRepository


class DjangoAccountAuthBackend(ModelBackend):
    # Reuse the synchronous sign-in operation for Django's async entry point.
    aauthenticate = BaseBackend.aauthenticate

    def authenticate(
        self,
        request: HttpRequest | None,
        username: str | None = None,
        password: str | None = None,
        **kwargs: str,
    ) -> Account | None:
        identifier = username if username is not None else kwargs.get(Account.USERNAME_FIELD)
        if identifier is None or password is None:
            return None

        candidate = sign_in(
            identifier,
            password,
            repository=DjangoAccountRepository(),
            hash_password=make_password,
        )
        return candidate.user if candidate is not None else None


# Django records the configured backend path in authentication sessions.
AccountBackend = DjangoAccountAuthBackend
