# urls.py
from django.urls import path
from . import views

urlpatterns = [
    path("countries/refresh", views.refresh_countries, name="refresh_countries"),
    path("countries", views.countries_list_create, name="countries_list_create"),
    path("countries/image", views.countries_image, name="countries_image"),
    path("countries/<str:name>", views.get_country, name="get_country"),
    path("countries/<str:name>/delete", views.delete_country, name="delete_country"),  # or keep DELETE on same path
    path("status", views.status_view, name="status_view"),
]
