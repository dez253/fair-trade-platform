from django.urls import path

from . import views

app_name = "cooperatives"

urlpatterns = [
    path("", views.cooperative_list, name="list"),
    path("<int:pk>/", views.cooperative_detail, name="detail"),
    path("join/", views.join_cooperative, name="join"),
    path("officer/", views.officer_dashboard, name="officer_dashboard"),
    path("officer/edit/", views.edit_cooperative, name="edit"),
    path(
        "membership/<int:pk>/<str:action>/",
        views.decide_membership,
        name="decide_membership",
    ),
]
