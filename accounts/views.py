"""Public-facing views: homepage and error pages.

Phase 2 adds the authentication views (register, login, logout and
password reset). Until the role dashboards exist, the role redirect
falls back to the homepage instead of raising an error.
"""
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import NoReverseMatch


def home(request):
    """Render the public homepage."""
    return render(request, "home.html")


@login_required
def redirect_by_role(request):
    """Send an authenticated user to the dashboard for their role."""
    try:
        return redirect(request.user.dashboard_url)
    except NoReverseMatch:
        # Dashboards are built in later phases; do not crash before then.
        return redirect("home")


def page_not_found(request, exception=None):
    """Render a friendly 404 page."""
    return render(request, "404.html", status=404)


def server_error(request):
    """Render a friendly 500 page."""
    return render(request, "500.html", status=500)
