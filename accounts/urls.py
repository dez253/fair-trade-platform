"""Accounts application URLs.

Phase 2 adds registration, login/logout and password reset here. The
namespace and the role redirect must exist from Phase 1 because
settings.py references 'accounts:login' and 'accounts:redirect_by_role'.
"""
from django.urls import path

from .views import home, redirect_by_role

app_name = "accounts"

urlpatterns = [
    path("", home, name="index"),
    path("redirect/", redirect_by_role, name="redirect_by_role"),
]
