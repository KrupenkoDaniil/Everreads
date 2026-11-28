from collections.abc import Iterable
from typing import Protocol

from ..domain.edition import Edition, EditionId


class EditionRepository(Protocol):
    def list_editions(self) -> Iterable[Edition]: ...

    def get_edition(self, edition_id: EditionId) -> Edition | None: ...
