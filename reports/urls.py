from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("", views.summary, name="summary"),
    path("pdf/", views.summary_pdf, name="summary_pdf"),
    path("contract/<int:pk>/", views.order_contract, name="contract"),
]
