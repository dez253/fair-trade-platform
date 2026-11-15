from django.urls import path

from . import views

app_name = "disputes"

urlpatterns = [
    path("", views.dispute_list, name="list"),
    path(
        "order/<int:pk>/create/",
        views.dispute_create,
        name="create",
    ),
    path(
        "<int:pk>/resolve/",
        views.dispute_resolve,
        name="resolve",
    ),
    path(
        "<int:pk>/withdraw/",
        views.dispute_withdraw,
        name="withdraw",
    ),
]
