from dataclasses import dataclass
from typing import NewType

from .author import AuthorId


EditionId = NewType("EditionId", int)
Genre = NewType("Genre", str)


@dataclass(frozen=True, eq=False)
class Edition:
    edition_id: EditionId
    title: str
    isbn: str
    publication_year: int | None = None
    author_ids: tuple[AuthorId, ...] = ()
    genres: tuple[Genre, ...] = ()
    publisher: str | None = None
    language: str | None = None
    page_count: int | None = None
    annotation: str | None = None
    cover_url: str | None = None
    cover_credit: str | None = None

    def __post_init__(self) -> None:
        if not self.title.strip():
            raise ValueError("У издания должно быть название.")
        if not self.isbn.strip():
            raise ValueError("У издания должен быть ISBN.")
