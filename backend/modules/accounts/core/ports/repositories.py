from typing import Protocol

from ..domain.account import Account


class SignInCandidate(Protocol):
    @property
    def account(self) -> Account: ...

    def check_password(self, password: str) -> bool: ...


class AccountRepository[CandidateT: SignInCandidate](Protocol):
    def find_for_sign_in(self, identifier: str) -> CandidateT | None: ...
