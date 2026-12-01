from modules.catalog.core.services.catalog_service import CatalogService
from modules.catalog.infrastructure.controllers.catalog_view import CatalogView
from modules.catalog.infrastructure.db.catalog_impl import DjangoAuthorRepository, DjangoEditionRepository

# Connect the catalog view to its service and repository adapters.

catalog_view = CatalogView(
    CatalogService(DjangoEditionRepository(), DjangoAuthorRepository())
)
