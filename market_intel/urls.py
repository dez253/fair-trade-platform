from django.urls import path

from . import views

app_name = "market_intel"

urlpatterns = [
    # Module 5: price records (public read, officer/admin entry)
    path("prices/", views.records, name="records"),
    path("prices/record/", views.record_create, name="record_create"),
    # Module 6: trends + fair-trade scoring (public)
    path("prices/trends/", views.trends, name="trends"),
    path("scores/", views.fair_trade_scores, name="scores"),
    path("scores/api/<int:pk>/", views.listing_score_api, name="score_api"),
    # Module 7: forecasts (public read, officer/admin training)
    path("forecasts/", views.forecast_list, name="forecasts"),
    path("forecasts/generate/", views.forecast_generate, name="forecast_generate"),
]
