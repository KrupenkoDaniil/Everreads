from dataclasses import dataclass
from datetime import datetime

from django.db import transaction
from django.db.models import Q

from ...core.domain.account import Account, AccountId
from ...core.domain.registration import Registration, RegistrationConflict
from ...models import Account as AccountModel
from ...models import RegistrationRequest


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
            user = AccountModel.objects.get(Q(username=identifier) | Q(email__iexact=email)) # find by username or email (case-insensitive)
        except (AccountModel.DoesNotExist, AccountModel.MultipleObjectsReturned):
            return None
        return DjangoSignInCandidate(user) # wrapper to extract account from "user"


class DjangoRegistrationRepository:
    @transaction.atomic # ensure that the registration request is created and expired requests are cleaned up in a single transaction
    def add_request(self, registration: Registration, *, now: datetime) -> None:
        RegistrationRequest.objects.filter(expires_at__lte=now).delete() # cleanup expired requests 
        if RegistrationRequest.objects.filter(username=registration.username).exists(): # request already exists
            raise RegistrationConflict("username")
        self._require_available_identifiers(registration, now=now)
        RegistrationRequest.objects.create(
            username=registration.username,
            email=registration.email,
            password_hash=registration.password_hash,
            token_digest=registration.token_digest,
            expires_at=registration.expires_at,
        )

    def find_request(self, token_digest: str) -> Registration | None:
        pending = RegistrationRequest.objects.filter(token_digest=token_digest).first()
        if pending is None:
            return None
        return Registration(
            pending.username, pending.email, pending.password_hash, pending.token_digest, pending.expires_at
        )

    def discard(self, token_digest: str) -> None:
        RegistrationRequest.objects.filter(token_digest=token_digest).delete()

    @transaction.atomic
    def create_account(self, registration: Registration, *, now: datetime) -> bool:
        deleted, _ = RegistrationRequest.objects.filter( # delete the registration request if it exists and is not expired
            token_digest=registration.token_digest, expires_at__gt=now
        ).delete()
        if not deleted: # if link expired or already used
            return False
        self._require_available_identifiers(registration, now=now) # if user sent another registration request with the same email, check if they are still available
        AccountModel.objects.create(
            username=registration.username, email=registration.email, password=registration.password_hash
        )
        return True

    # check if username/email are already taken by existing accounts or pending registrations
    @staticmethod
    def _require_available_identifiers(registration: Registration, *, now: datetime) -> None:
        username, email = registration.username, registration.email
        if AccountModel.objects.filter(Q(username=username) | Q(email__iexact=username)).exists(): # check if username is already taken by existing accounts
            raise RegistrationConflict("username")
        if AccountModel.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).exists(): # check if email is already taken by existing accounts
            raise RegistrationConflict("email")
        if RegistrationRequest.objects.filter(username__iexact=email, expires_at__gt=now).exclude( # check if email is already taken by pending registrations
            token_digest=registration.token_digest
        ).exists():
            raise RegistrationConflict("email")
