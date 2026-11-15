"""Marketplace views (Module 4): public browsing, listing management
and the cooperative-officer approval workflow."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import role_required
from accounts.models import User
from commodities.models import Commodity
from cooperatives.models import CooperativeMembership
from farmers.models import Farmer

from .forms import ListingSearchForm, OrderForm, ProduceListingForm
from .models import ProduceListing


def _get_farmer(user):
    """Return the user's farmer profile, or None."""
    return Farmer.objects.filter(user=user).first()


def _active_membership(farmer):
    if farmer is None:
        return None
    return farmer.memberships.filter(
        status=CooperativeMembership.Status.ACTIVE
    ).select_related("cooperative").first()


# ------------------------------------------------------------------
# Public browsing
# ------------------------------------------------------------------


def browse(request):
    """Public marketplace: search, filter and paginate listings."""
    listings = (
        ProduceListing.objects.filter(
            status=ProduceListing.Status.APPROVED,
            available_until__gte=timezone.localdate(),
            quantity_available__gt=0,
        )
        .select_related("commodity", "unit", "farmer__user", "cooperative")
    )

    form = ListingSearchForm(request.GET or None)
    if form.is_valid():
        data = form.cleaned_data
        if data.get("q"):
            q = data["q"]
            listings = listings.filter(
                Q(commodity__name__icontains=q)
                | Q(description__icontains=q)
                | Q(farmer__district__icontains=q)
            )
        if data.get("commodity"):
            listings = listings.filter(commodity=data["commodity"])
        if data.get("district"):
            listings = listings.filter(farmer__district=data["district"])
        if data.get("grade"):
            listings = listings.filter(quality_grade=data["grade"])
        if data.get("price_min") is not None:
            listings = listings.filter(price_per_unit__gte=data["price_min"])
        if data.get("price_max") is not None:
            listings = listings.filter(price_per_unit__lte=data["price_max"])
        sort = data.get("sort") or "newest"
        ordering = {
            "newest": "-created_at",
            "price_asc": "price_per_unit",
            "price_desc": "-price_per_unit",
            "qty_desc": "-quantity_available",
        }.get(sort, "-created_at")
        listings = listings.order_by(ordering)
    else:
        listings = listings.order_by("-created_at")

    paginator = Paginator(listings, 9)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "marketplace/browse.html",
        {"form": form, "page_obj": page_obj, "listing_count": listings.count()},
    )


def listing_detail_context(request, listing, order_form=None):
    """Context for the listing detail page.

    Shared with the order-creation view so a submission with errors
    re-renders this same page instead of losing the form state.
    """
    from market_intel.scoring import score_listing

    user = request.user
    can_order = (
        user.is_authenticated
        and user.role == User.Role.BUYER
        and listing.is_publicly_visible
        and listing.farmer.user_id != user.id
    )
    # Seller reputation from completed-order reviews (Module 14).
    from reviews.models import Review
    from reviews.services import farmer_rating

    rating_avg, rating_count = farmer_rating(listing.farmer)
    recent_reviews = list(
        Review.objects.filter(recipient=listing.farmer.user)
        .select_related("author")
        .order_by("-created_at")[:3]
    )
    context = {
        "listing": listing,
        "score": score_listing(listing),
        # Traceability batches offered through this listing (the page
        # itself is already gated to public/participants).
        "batches": listing.batches.select_related(
            "commodity", "unit"
        ).order_by("-harvest_date"),
        "rating_avg": rating_avg,
        "rating_count": rating_count,
        "recent_reviews": recent_reviews,
    }
    if can_order:
        context["order_form"] = order_form or OrderForm(listing=listing)
    elif order_form is not None:
        # Keep a submitted form (with its errors) visible.
        context["order_form"] = order_form
    elif not user.is_authenticated and listing.is_publicly_visible:
        context["order_prompt"] = True
    return context


def listing_detail(request, pk):
    """Public detail page for one listing."""
    listing = get_object_or_404(
        ProduceListing.objects.select_related(
            "commodity", "unit", "farmer__user", "cooperative"
        ),
        pk=pk,
    )
    # Only approved, unexpired listings are public; owners, the
    # cooperative's officers and staff may preview the rest.
    if not listing.is_publicly_visible:
        user = request.user
        allowed = user.is_superuser
        if not allowed and user.is_authenticated:
            if listing.farmer.user_id == user.id:
                allowed = True
            elif user.role == User.Role.OFFICER and listing.cooperative_id:
                allowed = user.officer_assignments.filter(
                    cooperative_id=listing.cooperative_id
                ).exists()
        if not allowed:
            raise Http404("Listing not available.")

    return render(
        request,
        "marketplace/detail.html",
        listing_detail_context(request, listing),
    )


# ------------------------------------------------------------------
# Farmer listing management
# ------------------------------------------------------------------


@login_required
@role_required("FARMER")
def my_listings(request):
    """The farmer's own listings with status badges and actions."""
    farmer = _get_farmer(request.user)
    listings = []
    if farmer:
        listings = farmer.listings.select_related(
            "commodity", "unit", "reviewed_by"
        )
    return render(
        request,
        "marketplace/my_listings.html",
        {"listings": listings, "farmer": farmer},
    )


@login_required
@role_required("FARMER")
def listing_create(request):
    """Create a listing. Requires a profile and cooperative membership."""
    farmer = _get_farmer(request.user)
    if farmer is None:
        messages.warning(
            request, "Create your farmer profile before listing produce."
        )
        return redirect("farmers:profile")
    membership = _active_membership(farmer)
    if membership is None:
        messages.warning(
            request,
            "Join a cooperative and get approved before listing produce.",
        )
        return redirect("cooperatives:join")

    if request.method == "POST":
        form = ProduceListingForm(request.POST, request.FILES)
        if form.is_valid():
            listing = form.save(commit=False)
            listing.farmer = farmer
            listing.cooperative = membership.cooperative
            listing.status = ProduceListing.Status.PENDING
            listing.save()
            messages.success(
                request,
                "Listing submitted for approval by your cooperative officer.",
            )
            return redirect("marketplace:my_listings")
    else:
        form = ProduceListingForm()

    return render(
        request, "marketplace/listing_form.html", {"form": form, "creating": True}
    )


@login_required
@role_required("FARMER")
def listing_edit(request, pk):
    """Edit an own listing while it is not sold/expired."""
    farmer = _get_farmer(request.user)
    listing = get_object_or_404(ProduceListing, pk=pk, farmer=farmer)

    if listing.status in (
        ProduceListing.Status.SOLD,
        ProduceListing.Status.EXPIRED,
        ProduceListing.Status.WITHDRAWN,
    ):
        messages.error(request, "This listing can no longer be edited.")
        return redirect("marketplace:my_listings")

    if request.method == "POST":
        form = ProduceListingForm(request.POST, request.FILES, instance=listing)
        if form.is_valid():
            updated = form.save(commit=False)
            # An edit sends rejected/pending listings back for review.
            if updated.status in (
                ProduceListing.Status.REJECTED,
                ProduceListing.Status.APPROVED,
            ):
                updated.status = ProduceListing.Status.PENDING
            updated.save()
            messages.success(
                request,
                "Listing updated and resubmitted for approval.",
            )
            return redirect("marketplace:my_listings")
    else:
        form = ProduceListingForm(instance=listing)

    return render(
        request,
        "marketplace/listing_form.html",
        {"form": form, "creating": False, "listing": listing},
    )


@login_required
@role_required("FARMER")
def listing_withdraw(request, pk):
    """Withdraw an own listing (POST only)."""
    if request.method != "POST":
        return redirect("marketplace:my_listings")
    farmer = _get_farmer(request.user)
    listing = get_object_or_404(ProduceListing, pk=pk, farmer=farmer)
    try:
        listing.withdraw()
        messages.success(request, "Listing withdrawn.")
    except ValueError as exc:
        messages.error(request, str(exc))
    return redirect("marketplace:my_listings")


# ------------------------------------------------------------------
# Officer approval workflow
# ------------------------------------------------------------------


@login_required
@role_required("OFFICER")
def approval_queue(request):
    """Pending listings for the officer's cooperative."""
    assignment = request.user.officer_assignments.select_related("cooperative").first()
    if assignment is None:
        return render(request, "cooperatives/officer_none.html", status=403)
    cooperative = assignment.cooperative

    pending = (
        ProduceListing.objects.filter(
            status=ProduceListing.Status.PENDING,
            farmer__memberships__cooperative=cooperative,
            farmer__memberships__status=CooperativeMembership.Status.ACTIVE,
        )
        .select_related("commodity", "unit", "farmer__user")
        .order_by("created_at")
    )
    return render(
        request,
        "marketplace/approval_queue.html",
        {"pending": pending, "cooperative": cooperative},
    )


@login_required
@role_required("OFFICER")
def listing_decide(request, pk, action):
    """Approve or reject a listing (POST only)."""
    if request.method != "POST":
        return redirect("marketplace:approval_queue")

    assignment = request.user.officer_assignments.select_related("cooperative").first()
    if assignment is None:
        return redirect("marketplace:approval_queue")

    listing = get_object_or_404(
        ProduceListing,
        pk=pk,
        status=ProduceListing.Status.PENDING,
        farmer__memberships__cooperative=assignment.cooperative,
        farmer__memberships__status=CooperativeMembership.Status.ACTIVE,
    )

    if action == "approve":
        listing.approve(request.user)
        messages.success(request, "Listing approved and now live.")
    elif action == "reject":
        notes = request.POST.get("notes", "").strip()
        listing.reject(request.user, notes)
        messages.info(request, "Listing rejected with notes to the farmer.")
    else:
        messages.error(request, "Unknown action.")

    return redirect("marketplace:approval_queue")
