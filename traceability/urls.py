from django.urls import path

from . import views

app_name = "traceability"

urlpatterns = [
    # Public: token-gated trace page, QR image, batch-code lookup
    path("trace/lookup/", views.trace_lookup, name="lookup"),
    path("trace/<str:token>/", views.trace_public, name="public"),
    path("trace/<str:token>/qr.png", views.trace_qr, name="qr"),
    # Participants: batch management
    path("batches/", views.batch_list, name="list"),
    path("batches/new/", views.batch_create, name="create"),
    path("batches/<int:pk>/", views.batch_detail, name="detail"),
    path("batches/<int:pk>/edit/", views.batch_edit, name="edit"),
    path("batches/<int:pk>/events/new/", views.event_create, name="event_create"),
]
