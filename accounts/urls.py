"""Accounts application URLs (Module 1: authentication and roles)."""
from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    # Public
    path("", views.home, name="index"),
    path("register/", views.register, name="register"),
    path("login/", views.login, name="login"),
    path("logout/", views.logout, name="logout"),
    # Verification
    path(
        "verify/<uidb64>/<token>/",
        views.verify,
        name="verify",
    ),
    path(
        "verification-sent/",
        views.verification_sent,
        name="verification_sent",
    ),
    path(
        "resend-verification/",
        views.resend_verification,
        name="resend_verification",
    ),
    # Password reset (email sent via console backend in development)
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="accounts/password_reset.html",
            email_template_name="accounts/password_reset_email.txt",
            subject_template_name="accounts/password_reset_subject.txt",
            success_url="/accounts/password-reset/done/",
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="accounts/password_reset_done.html",
        ),
        name="password_reset_done",
    ),
    path(
        "password-reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="accounts/password_reset_confirm.html",
            success_url="/accounts/password-reset/complete/",
        ),
        name="password_reset_confirm",
    ),
    path(
        "password-reset/complete/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="accounts/password_reset_complete.html",
        ),
        name="password_reset_complete",
    ),
    # Profile and dashboards
    path("profile/", views.profile, name="profile"),
    path("redirect/", views.redirect_by_role, name="redirect_by_role"),
    path("dashboard/farmer/", views.farmer_dashboard, name="farmer_dashboard"),
    path("dashboard/buyer/", views.buyer_dashboard, name="buyer_dashboard"),
    path(
        "dashboard/cooperative/",
        views.cooperative_dashboard,
        name="cooperative_dashboard",
    ),
    path("dashboard/admin/", views.admin_dashboard, name="admin_dashboard"),
]
