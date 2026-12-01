from django.conf import settings
from django.http import HttpRequest, HttpResponse

from modules.accounts.infrastructure.controllers.login_view import AccountLoginView
from modules.basket.core.services.basket_service import BasketService
from modules.basket.infrastructure.controllers.basket_view import BasketView
from modules.basket.infrastructure.db.basket_impl import DjangoBasketRepository
from modules.catalog.core.services.catalog_service import CatalogService
from modules.catalog.core.services.isbn_request_service import IsbnRequestService
from modules.catalog.infrastructure.controllers.catalog_view import CatalogView
from modules.catalog.infrastructure.controllers.isbn_request_view import IsbnRequestView
from modules.catalog.infrastructure.db.catalog_impl import DjangoAuthorRepository, DjangoEditionRepository
from modules.catalog.infrastructure.db.isbn_impl import DjangoIsbnRequestRepository
from modules.catalog.infrastructure.integrations.google_books import GoogleBooksLookup
from modules.library.core.services.library_service import LibraryService
from modules.library.infrastructure.controllers.library_view import LibraryView
from modules.library.infrastructure.db.library_impl import DjangoLibraryRepository

# Connect the catalog view to its service and repository adapters.

catalog_service = CatalogService(DjangoEditionRepository(), DjangoAuthorRepository())
basket_service = BasketService(DjangoBasketRepository(), catalog_service)
basket_view = BasketView(basket_service)
library_service = LibraryService(DjangoLibraryRepository(), catalog_service)
library_view = LibraryView(library_service)
catalog_view = CatalogView(
    catalog_service,
    basket_contains=basket_service.contains,
    basket_edition_ids=basket_service.list_edition_ids,
    library_contains=library_service.contains,
    library_edition_ids=library_service.list_edition_ids,
)


def resume_after_login(request: HttpRequest, redirect_url: str) -> HttpResponse | None:
    response = basket_view.resume_after_login(request, redirect_url)
    if response is not None:
        return response
    return library_view.resume_after_login(request, redirect_url)


account_login_view = AccountLoginView.as_view(after_login=resume_after_login)

# Connect the ISBN request view to its service and repository adapters.

def build_isbn_request_service() -> IsbnRequestService:
    return IsbnRequestService(DjangoEditionRepository(), GoogleBooksLookup(settings.GOOGLE_BOOKS_API_KEY))


isbn_requests = DjangoIsbnRequestRepository()
isbn_request_view = IsbnRequestView.as_view(service=build_isbn_request_service(), requests=isbn_requests)
