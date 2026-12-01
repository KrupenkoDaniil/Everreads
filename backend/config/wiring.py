from django.conf import settings

from modules.catalog.core.services.catalog_service import CatalogService
from modules.catalog.core.services.isbn_request_service import IsbnRequestService
from modules.catalog.infrastructure.controllers.catalog_view import CatalogView
from modules.catalog.infrastructure.controllers.isbn_request_view import IsbnRequestView
from modules.catalog.infrastructure.db.catalog_impl import DjangoAuthorRepository, DjangoEditionRepository
from modules.catalog.infrastructure.db.isbn_impl import DjangoIsbnRequestRepository
from modules.catalog.infrastructure.integrations.google_books import GoogleBooksLookup

# Connect the catalog view to its service and repository adapters.

catalog_view = CatalogView(
    CatalogService(DjangoEditionRepository(), DjangoAuthorRepository())
)

# Connect the ISBN request view to its service and repository adapters.

def build_isbn_request_service() -> IsbnRequestService:
    return IsbnRequestService(DjangoEditionRepository(), GoogleBooksLookup(settings.GOOGLE_BOOKS_API_KEY))


isbn_requests = DjangoIsbnRequestRepository()
isbn_request_view = IsbnRequestView.as_view(service=build_isbn_request_service(), requests=isbn_requests)
