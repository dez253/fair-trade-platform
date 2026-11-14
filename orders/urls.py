from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("", views.order_list, name="list"),
    path("new/<int:pk>/", views.order_create, name="create"),
    path("<int:pk>/", views.order_detail, name="detail"),
    path(
        "<int:pk>/decide/<str:action>/",
        views.order_decide,
        name="decide",
    ),
    path("<int:pk>/payment/", views.payment_create, name="payment_create"),
    path(
        "payment/<int:pk>/decide/<str:action>/",
        views.payment_decide,
        name="payment_decide",
    ),
    path(
        "<int:pk>/delivery/<str:action>/",
        views.delivery_transition,
        name="delivery",
    ),
    path("<int:pk>/complete/", views.order_complete, name="complete"),
]
