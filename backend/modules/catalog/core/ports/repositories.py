from collections.abc import Iterable
from typing import Protocol

from ..domain.edition import Edition


class EditionRepository(Protocol):
    def list_editions(self) -> Iterable[Edition]: ...
