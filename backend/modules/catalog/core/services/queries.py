from ..domain.edition import Edition
from ..ports.repositories import EditionRepository


def list_editions(repository: EditionRepository) -> list[Edition]:
    return sorted(repository.list_editions(), key=lambda edition: edition.title.casefold())
