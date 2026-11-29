from dataclasses import dataclass

from django.db.models import Q

from ...core.domain.account import Account, AccountId
from ...models import Account as AccountModel


@dataclass(frozen=True)
class DjangoSignInCandidate:
    user: AccountModel

    @property
    def account(self) -> Account:
        return Account(AccountId(self.user.pk), self.user.is_active)

    def check_password(self, password: str) -> bool:
        return self.user.check_password(password)


class DjangoAccountRepository:
    def find_for_sign_in(self, identifier: str) -> DjangoSignInCandidate | None:
        email = AccountModel.objects.normalize_email(identifier)
        try:
            user = AccountModel.objects.get(Q(username=identifier) | Q(email__iexact=email))
        except (AccountModel.DoesNotExist, AccountModel.MultipleObjectsReturned):
            return None
        return DjangoSignInCandidate(user)
