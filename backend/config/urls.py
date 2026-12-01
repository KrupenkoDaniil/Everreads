from django.contrib import admin
from django.urls import include, path

from modules.catalog.infrastructure import urls as catalog_urls

from .wiring import catalog_view, isbn_request_view

# URL pattern connects a path to a view function or class-based view. It defines the URL structure of the application and maps URLs to their corresponding views.
# Here we define root URLs for each app in the project. 
urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("modules.accounts.infrastructure.urls")),
    path(
        "catalog/",
        include((catalog_urls.build_urlpatterns(catalog_view, isbn_request_view), catalog_urls.app_name)),
    ),
]
