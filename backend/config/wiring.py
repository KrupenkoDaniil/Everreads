from modules.catalog.core.services.queries import CatalogQueries
from modules.catalog.infrastructure.controllers.catalog_view import CatalogController
from modules.catalog.infrastructure.db.repositoriesImpl import DjangoAuthorRepository, DjangoEditionRepository

# Connecting concrete adapters to application services. Will be used in the urls to map address to the controller.

catalog_controller = CatalogController(
    CatalogQueries(DjangoEditionRepository(), DjangoAuthorRepository())
)
