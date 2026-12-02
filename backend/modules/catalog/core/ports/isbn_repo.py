from typing import Protocol

from ..domain.edition import EditionId
from ..domain.isbn_request import LookupAttempt


class IsbnRequestRepository(Protocol):
    def create_request(self, requester_id: int, isbn: str) -> int: ...

    def complete_request(self, request_id: int, isbn: str, attempts: tuple[LookupAttempt, ...]) -> EditionId | None: ...
