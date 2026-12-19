from django.urls import path

from .views import HomeView, VehicleSearchView

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("search/", VehicleSearchView.as_view(), name="vehicle_search"),
]
