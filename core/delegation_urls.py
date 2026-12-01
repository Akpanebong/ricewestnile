from django.urls import path

from . import delegation_views

app_name = "delegation"

urlpatterns = [
    path("", delegation_views.delegation_list, name="list"),
    path("create/", delegation_views.delegation_create, name="create"),
    path("<uuid:pk>/revoke/", delegation_views.delegation_revoke, name="revoke"),
]
