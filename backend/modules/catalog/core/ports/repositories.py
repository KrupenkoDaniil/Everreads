from collections.abc import Iterable
from typing import Protocol

from ..domain.edition import Edition, EditionId


class EditionRepository(Protocol):
    def list_editions(
        self,
        *,
        terms: tuple[str, ...] = (), # search queries
        # filters
        year_from: int | None = None, 
        year_to: int | None = None,
    ) -> Iterable[Edition]: ...

    def get_edition(self, edition_id: EditionId) -> Edition | None: ...
