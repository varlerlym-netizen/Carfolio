from django.urls import path

from . import views

urlpatterns = [
    path("orders/", views.my_reports, name="my_reports"),
    path("order/<str:vin>/", views.order_plans, name="order_plans"),
    path("checkout/<str:vin>/", views.mock_checkout, name="mock_checkout"),
    path("report/<int:order_id>/", views.report_detail, name="report_detail"),
    path("staff/economics/", views.economics_dashboard, name="economics"),
]
