from django.contrib import admin
from django.urls import include, path

# URL pattern connects a path to a view function or class-based view. It defines the URL structure of the application and maps URLs to their corresponding views.
# Here we define root URLs for each app in the project. 
urlpatterns = [
    path("admin/", admin.site.urls),
    path("catalog/", include("modules.catalog.infrastructure.controllers.urls")),
]
