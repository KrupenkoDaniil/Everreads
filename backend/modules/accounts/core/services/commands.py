from collections.abc import Callable
from datetime import UTC, datetime
from hashlib import sha256
from secrets import token_urlsafe

from ..domain.account import AccountId
from ..domain.registration import Registration
from ..ports.account_repositories import (
    AccountRepository,
    PasswordResetCandidate,
    PasswordResetRepository,
    RegistrationRepository,
    SignInCandidate,
)

# Not a class for simplicity, but could be refactored into one if needed for dependency injection or state management.
def sign_in[CandidateT: SignInCandidate](
    identifier: str,
    password: str,
    *,
    repository: AccountRepository[CandidateT],
    hash_password: Callable[[str], str],
) -> CandidateT | None:
    candidate = repository.find_for_sign_in(identifier)
    if candidate is None:
        # Do comparable password hashing work when no unique account is found.
        hash_password(password)
        return None

    if candidate.account.can_sign_in(password_matches=candidate.check_password(password)):
        return candidate
    return None


class RegistrationEmailUnavailable(Exception):
    pass


class RegistrationCommands:
    def __init__(self, repository: RegistrationRepository, hash_password: Callable[[str], str]) -> None:
        self.repository = repository
        self.hash_password = hash_password

    def submit(
        self, username: str, email: str, password: str, *, send_confirmation: Callable[[str, str], None]
    ) -> None:
        proof = token_urlsafe(32) # generate a secure random token for email confirmation
        password_hash = self.hash_password(password)
        now = datetime.now(UTC)
        registration = Registration.submit(username, email, password_hash, self._digest(proof), now)
        self.repository.add(registration, now=now)
        try:
            send_confirmation(email, proof)
        except RegistrationEmailUnavailable:
            self.repository.discard(registration.token_digest)
            raise

    def can_confirm(self, proof: str) -> bool:
        registration = self.repository.find(self._digest(proof))
        return registration is not None and registration.can_confirm(datetime.now(UTC))

    def confirm(self, proof: str) -> bool:
        registration = self.repository.find(self._digest(proof))
        now = datetime.now(UTC)
        return (
            registration is not None
            and registration.can_confirm(now)
            and self.repository.create_account(registration, now=now)
        )

    @staticmethod
    def _digest(proof: str) -> str: # Change initial token to a digest for secure storage and comparison
        return sha256(proof.encode()).hexdigest()


class PasswordResetEmailUnavailable(Exception):
    pass


def request_password_reset(
    email: str,
    *,
    repository: PasswordResetRepository,
    send_link: Callable[[str, AccountId, str], None],
) -> None:
    candidate = repository.find_for_password_reset(email)
    if candidate is not None:
        send_link(candidate.email, candidate.account_id, candidate.make_reset_proof())


def reset_password(candidate: PasswordResetCandidate, proof: str, password: str) -> bool:
    return candidate.can_reset_password(proof) and candidate.change_password(password)
