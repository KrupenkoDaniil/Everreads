from django.contrib import admin
from django.urls import include, path

from modules.accounts.infrastructure import urls as accounts_urls
from modules.basket.infrastructure import urls as basket_urls
from modules.catalog.infrastructure import urls as catalog_urls
from modules.library.infrastructure import urls as library_urls

from .wiring import account_login_view, basket_view, catalog_view, isbn_request_view, library_view

# URL pattern connects a path to a view function or class-based view. It defines the URL structure of the application and maps URLs to their corresponding views.
# Here we define root URLs for each app in the project. 
urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include((accounts_urls.build_urlpatterns(account_login_view), accounts_urls.app_name))),
    path("basket/", include((basket_urls.build_urlpatterns(basket_view), basket_urls.app_name))),
    path("library/", include((library_urls.build_urlpatterns(library_view), library_urls.app_name))),
    path(
        "catalog/",
        include((catalog_urls.build_urlpatterns(catalog_view, isbn_request_view), catalog_urls.app_name)),
    ),
]
