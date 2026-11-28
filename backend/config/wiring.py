from modules.catalog.core.services.queries import CatalogQueries
from modules.catalog.infrastructure.controllers.views import CatalogController
from modules.catalog.infrastructure.db.repositoriesImpl import DjangoEditionRepository


catalog_controller = CatalogController(CatalogQueries(DjangoEditionRepository()))
