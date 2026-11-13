from django.urls import path

from . import views

app_name = "marketplace"

urlpatterns = [
    # Public
    path("", views.browse, name="browse"),
    path("listing/<int:pk>/", views.listing_detail, name="detail"),
    # Farmer
    path("my/", views.my_listings, name="my_listings"),
    path("new/", views.listing_create, name="listing_create"),
    path("edit/<int:pk>/", views.listing_edit, name="listing_edit"),
    path("withdraw/<int:pk>/", views.listing_withdraw, name="listing_withdraw"),
    # Officer
    path("approvals/", views.approval_queue, name="approval_queue"),
    path(
        "decide/<int:pk>/<str:action>/",
        views.listing_decide,
        name="listing_decide",
    ),
]
