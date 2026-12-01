from datetime import datetime
from typing import Protocol

from ..domain.account import Account, AccountId
from ..domain.registration import Registration


class SignInCandidate(Protocol):
    @property
    def account(self) -> Account: ...

    def check_password(self, password: str) -> bool: ...


class AccountRepository[CandidateT: SignInCandidate](Protocol):
    def find_for_sign_in(self, identifier: str) -> CandidateT | None: ...


class RegistrationRepository(Protocol):
    def add_request(self, registration: Registration, *, now: datetime) -> None: ...

    def find_request(self, token_digest: str) -> Registration | None: ...

    def discard(self, token_digest: str) -> None: ...

    def create_account(self, registration: Registration, *, now: datetime) -> bool: ...


class PasswordResetCandidate(Protocol):
    @property
    def account_id(self) -> AccountId: ...

    @property
    def email(self) -> str: ...

    def make_reset_proof(self) -> str: ...

    def can_reset_password(self, proof: str) -> bool: ...

    def change_password(self, password: str) -> bool: ...


class PasswordResetRepository(Protocol):
    def find_for_password_reset(self, email: str) -> PasswordResetCandidate | None: ...
