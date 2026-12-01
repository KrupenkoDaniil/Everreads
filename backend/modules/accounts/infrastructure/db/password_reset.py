from dataclasses import dataclass

from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import password_changed
from django.contrib.auth.tokens import default_token_generator
from django.db import transaction

from ...core.domain.account import AccountId
from ...models import Account


@dataclass(frozen=True)
class DjangoPasswordResetCandidate:
    user: Account

    @property
    def account_id(self) -> AccountId:
        return AccountId(self.user.pk)

    @property
    def email(self) -> str:
        return self.user.email

    def make_reset_proof(self) -> str: 
        return default_token_generator.make_token(self.user) # Use token based on the user's current state

    def can_reset_password(self, proof: str) -> bool:
        return (
            self.user.is_active
            and self.user.has_usable_password()
            and default_token_generator.check_token(self.user, proof)
        )

    def change_password(self, password: str) -> bool:
        password_hash = make_password(password)
        # Match the account state used to validate the token before replacing the hash.
        with transaction.atomic():
            updated = Account.objects.filter(
                pk=self.account_id,
                is_active=True,
                email=self.email,
                password=self.user.password,
                last_login=self.user.last_login,
            ).update(password=password_hash)
            if not updated:
                return False
            self.user.password = password_hash
            password_changed(password, self.user)
        return True


class DjangoPasswordResetRepository:
    def find_for_password_reset(self, email: str) -> DjangoPasswordResetCandidate | None:
        user = Account.objects.filter(email__iexact=email, is_active=True).first()
        if user is None or not user.has_usable_password():
            return None
        return DjangoPasswordResetCandidate(user)
