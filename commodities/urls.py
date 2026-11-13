from django.urls import path

from . import views

app_name = "commodities"

urlpatterns = [
    path("", views.commodity_list, name="list"),
    path("manage/", views.commodity_manage, name="manage"),
    path("new/", views.commodity_create, name="create"),
    path("edit/<int:pk>/", views.commodity_edit, name="edit"),
    path("toggle/<int:pk>/", views.commodity_toggle, name="toggle"),
]
