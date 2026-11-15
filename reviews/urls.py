from django.urls import path

from . import views

app_name = "reviews"

urlpatterns = [
    path(
        "order/<int:pk>/create/",
        views.review_create,
        name="create",
    ),
]
