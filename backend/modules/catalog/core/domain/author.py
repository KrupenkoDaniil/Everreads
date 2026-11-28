from dataclasses import dataclass
from typing import NewType


AuthorId = NewType("AuthorId", int)


@dataclass(frozen=True, eq=False)
class Author:
    author_id: AuthorId
    name: str
