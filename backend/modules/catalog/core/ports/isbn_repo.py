from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from ..domain.edition import EditionId
from ..domain.isbn_request import LookupAttempt


@dataclass(frozen=True)
class EditionImportData:
    isbn: str
    title: str
    authors: tuple[str, ...]
    genres: tuple[str, ...]
    publisher: str
    language: str
    publication_year: int | None
    page_count: int | None
    annotation: str
    cover_url: str


class EditionImportResult(StrEnum):
    CREATED = "created"
    COVER_ADDED = "cover_added"
    EXISTING = "existing"


class IsbnRequestRepository(Protocol):
    def create_request(self, requester_id: int, isbn: str) -> int: ...

    def complete_request(self, request_id: int, isbn: str, attempts: tuple[LookupAttempt, ...]) -> EditionId | None: ...
