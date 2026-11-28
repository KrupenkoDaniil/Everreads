from django.urls import path

from . import views

# Define the URL patterns for the catalog application in a Django project. This list maps URL paths to their corresponding view functions,
# allowing users to access different pages of the application.

app_name = "catalog"

urlpatterns = [
    path("", views.index, name="index"),
]
