from datetime import datetime
from typing import Literal, Protocol

from ..domain.account import Account
from ..domain.registration import Registration


class SignInCandidate(Protocol):
    @property
    def account(self) -> Account: ...

    def check_password(self, password: str) -> bool: ...


class AccountRepository[CandidateT: SignInCandidate](Protocol):
    def find_for_sign_in(self, identifier: str) -> CandidateT | None: ...


class RegistrationConflict(Exception):
    def __init__(self, field: Literal["username", "email"]) -> None:
        super().__init__(field)
        self.field = field


class RegistrationRepository(Protocol):
    def add(self, registration: Registration, *, now: datetime) -> None: ...

    def find(self, token_digest: str) -> Registration | None: ...

    def discard(self, token_digest: str) -> None: ...

    def create_account(self, registration: Registration, *, now: datetime) -> bool: ...
