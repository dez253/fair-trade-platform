"""Views for Module 1: authentication, registration, profiles, dashboards.

Public views (home, error pages) plus the role-based dashboard area.
Access to dashboards is enforced server-side with the role_required
decorator from accounts.decorators — never by hiding links alone.
"""
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout as auth_logout
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from .decorators import role_required
from .forms import LoginForm, ProfileForm, RegisterForm, ResendVerificationForm

User = get_user_model()

# ------------------------------------------------------------------
# Public pages
# ------------------------------------------------------------------


def home(request):
    """Render the public homepage with live market-price highlights."""
    from django.db.models import Count

    from market_intel.models import PriceRecord

    latest_records = PriceRecord.objects.select_related(
        "commodity", "unit"
    )[:6]
    price_stats = PriceRecord.objects.aggregate(
        n=Count("id"),
        commodities=Count("commodity", distinct=True),
        districts=Count("district", distinct=True),
    )
    return render(
        request,
        "home.html",
        {"latest_records": latest_records, "price_stats": price_stats},
    )


def page_not_found(request, exception=None):
    """Render a friendly 404 page."""
    return render(request, "404.html", status=404)


def server_error(request):
    """Render a friendly 500 page."""
    return render(request, "500.html", status=500)


# ------------------------------------------------------------------
# Registration and verification
# ------------------------------------------------------------------


def _verification_params(user) -> dict:
    """Return the uid/token pair used in verification links."""
    return {
        "uid": urlsafe_base64_encode(force_bytes(user.pk)),
        "token": default_token_generator.make_token(user),
    }


def _send_verification_email(request, user) -> dict:
    """Email the user a verification link; return its uid/token params."""
    params = _verification_params(user)
    verify_url = request.build_absolute_uri(
        reverse("accounts:verify", args=[params["uid"], params["token"]])
    )
    name = user.get_full_name() or user.username
    send_mail(
        subject="Verify your FairTradeUG account",
        message=(
            f"Hello {name},\n\n"
            "Thank you for registering on the Fair Trade and Farmer "
            "Cooperative Support platform.\n\n"
            "Open the link below to verify your account. The link expires "
            "in 3 days.\n\n"
            f"{verify_url}\n\n"
            "If you did not create this account, ignore this email.\n\n"
            "FairTradeUG"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
    )
    return params


def register(request):
    """Register a new farmer, buyer or cooperative officer."""
    if request.user.is_authenticated:
        return redirect(request.user.dashboard_url)

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            sent = _send_verification_email(request, user)
            messages.success(
                request,
                "Registration successful! Verify your account to log in.",
            )
            params = {"email": user.email}
            if settings.DEBUG:
                # Development has no real mail server: show the link.
                params.update(sent)
            return redirect(
                reverse("accounts:verification_sent") + "?" + urlencode(params)
            )
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form})


def verification_sent(request):
    """Tell the user to check their email (shows the link in DEBUG)."""
    context = {"email": request.GET.get("email", "")}
    uid = request.GET.get("uid", "")
    token = request.GET.get("token", "")
    if settings.DEBUG and uid and token:
        try:
            pk = urlsafe_base64_decode(uid).decode()
            user = User.objects.get(pk=pk, is_verified=False)
            if default_token_generator.check_token(user, token):
                context["verify_url"] = request.build_absolute_uri(
                    reverse("accounts:verify", args=[uid, token])
                )
        except (User.DoesNotExist, ValueError, TypeError, OverflowError):
            pass
    return render(request, "accounts/verification_sent.html", context)


def permission_denied(request, exception=None):
    """Render a friendly 403 page for role/permission failures."""
    return render(request, "403.html", status=403)


def verify(request, uidb64, token):
    """Activate an account from the emailed verification link."""
    user = None
    try:
        pk = urlsafe_base64_decode(uidb64).decode()
        user = User.objects.get(pk=pk)
    except (User.DoesNotExist, ValueError, TypeError, OverflowError):
        pass

    if user is not None and default_token_generator.check_token(user, token):
        if not user.is_verified:
            user.is_verified = True
            user.save(update_fields=["is_verified", "updated_at"])
            messages.success(
                request, "Your account is verified. You can now log in."
            )
        else:
            messages.info(request, "Your account is already verified.")
        return redirect("accounts:login")

    messages.error(
        request, "This verification link is invalid or has expired."
    )
    return redirect("accounts:resend_verification")


def resend_verification(request):
    """Send a fresh verification link for an email address."""
    if request.method == "POST":
        form = ResendVerificationForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].strip().lower()
            user = User.objects.filter(email__iexact=email, is_verified=False).first()
            if user:
                _send_verification_email(request, user)
            # Never reveal whether an address exists.
            messages.success(
                request,
                "If that address has an unverified account, a new "
                "verification link has been sent.",
            )
            params = {"email": email}
            if settings.DEBUG and user:
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                params["uid"] = uid
                params["token"] = token
            return redirect(
                reverse("accounts:verification_sent") + "?" + urlencode(params)
            )
    else:
        form = ResendVerificationForm()

    return render(request, "accounts/resend_verification.html", {"form": form})


# ------------------------------------------------------------------
# Login / logout
# ------------------------------------------------------------------


def login(request):
    """Log in with username or email + password."""
    if request.user.is_authenticated:
        return redirect(request.user.dashboard_url)

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            from django.contrib.auth import login as auth_login

            auth_login(request, form.user)
            next_url = request.GET.get("next")
            if next_url:
                return redirect(next_url)
            return redirect(form.user.dashboard_url)
    else:
        form = LoginForm(request)

    return render(
        request,
        "accounts/login.html",
        {"form": form, "next": request.GET.get("next", "")},
    )


@login_required
def logout(request):
    """Log out (POST only, CSRF protected)."""
    if request.method == "POST":
        auth_logout(request)
        messages.info(request, "You have been logged out.")
        return redirect("home")
    return redirect("home")


# ------------------------------------------------------------------
# Profile
# ------------------------------------------------------------------


@login_required
def profile(request):
    """View and edit the current user's profile."""
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("accounts:profile")
    else:
        form = ProfileForm(instance=request.user)

    return render(request, "accounts/profile.html", {"form": form})


# ------------------------------------------------------------------
# Role dashboards (Module 1 — populated further in later phases)
# ------------------------------------------------------------------


@login_required
def redirect_by_role(request):
    """Send an authenticated user to the dashboard for their role."""
    return redirect(request.user.dashboard_url)


@login_required
@role_required(User.Role.FARMER)
def farmer_dashboard(request):
    """Dashboard for farmers."""
    context = {
        "listing_count": 0,   # Marketplace module (Phase 3)
        "order_count": 0,     # Orders module (Phase 5)
        "reputation": None,   # Reviews module (Phase 6)
    }
    return render(request, "farmer/dashboard.html", context)


@login_required
@role_required(User.Role.BUYER)
def buyer_dashboard(request):
    """Dashboard for buyers."""
    context = {
        "order_count": 0,     # Orders module (Phase 5)
        "dispute_count": 0,   # Disputes module (Phase 6)
    }
    return render(request, "buyer/dashboard.html", context)


@login_required
@role_required(User.Role.OFFICER)
def cooperative_dashboard(request):
    """Dashboard for cooperative officers."""
    context = {
        "farmer_count": 0,    # Cooperatives module (Phase 3)
        "listing_count": 0,   # Marketplace module (Phase 3)
        "price_count": 0,     # Pricing module (Phase 4)
    }
    return render(request, "cooperative/dashboard.html", context)


@login_required
@role_required(User.Role.ADMIN)
def admin_dashboard(request):
    """Dashboard for system administrators (role, not Django staff)."""
    context = {
        "total_users": User.objects.count(),
        "farmer_count": User.objects.filter(role=User.Role.FARMER).count(),
        "buyer_count": User.objects.filter(role=User.Role.BUYER).count(),
        "officer_count": User.objects.filter(role=User.Role.OFFICER).count(),
        "unverified_count": User.objects.filter(is_verified=False).count(),
        "recent_users": User.objects.order_by("-created_at")[:10],
    }
    return render(request, "admin/dashboard.html", context)
