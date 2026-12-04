from django.urls import path
from . import views

app_name = "playdeck"

urlpatterns = [
    path("", views.index, name="index"),
    path("api/bootstrap/", views.api_bootstrap, name="api_bootstrap"),
    path("api/auth/signup/", views.api_signup, name="api_signup"),
    path("api/auth/login/", views.api_login, name="api_login"),
    path("api/auth/logout/", views.api_logout, name="api_logout"),
    path("api/bookings/create/", views.api_book, name="api_book"),
    path("api/bookings/cancel/", views.api_cancel, name="api_cancel"),
    path("api/admin/data/", views.api_admin_data, name="api_admin_data"),
    path("api/admin/export.csv", views.api_admin_csv, name="api_admin_csv"),
]
