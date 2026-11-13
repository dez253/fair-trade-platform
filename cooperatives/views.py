"""Cooperative views: public directory, membership and officer
management (Module 2)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import role_required
from farmers.models import Farmer
from marketplace.forms import CooperativeForm, JoinCooperativeForm

from .models import Cooperative, CooperativeMembership, CooperativeOfficer


def _officer_cooperative(user):
    """Return the cooperative assigned to this officer, or None."""
    assignment = user.officer_assignments.select_related("cooperative").first()
    return assignment.cooperative if assignment else None


# ------------------------------------------------------------------
# Public directory
# ------------------------------------------------------------------


def cooperative_list(request):
    """Public list of active cooperatives."""
    cooperatives = Cooperative.objects.filter(is_active=True)
    query = request.GET.get("q", "").strip()
    if query:
        cooperatives = cooperatives.filter(
            Q(name__icontains=query) | Q(district__icontains=query)
        )
    return render(
        request,
        "cooperatives/list.html",
        {"cooperatives": cooperatives, "q": query},
    )


def cooperative_detail(request, pk):
    """Public profile of one cooperative (no private contact data)."""
    cooperative = get_object_or_404(Cooperative, pk=pk, is_active=True)
    officer_count = CooperativeOfficer.objects.filter(cooperative=cooperative).count()
    from marketplace.models import ProduceListing

    public_listings = cooperative.listings.filter(
        status=ProduceListing.Status.APPROVED,
        available_until__gte=timezone.localdate(),
        quantity_available__gt=0,
    ).select_related("commodity", "unit", "farmer__user")[:6]
    return render(
        request,
        "cooperatives/detail.html",
        {
            "cooperative": cooperative,
            "officer_count": officer_count,
            "member_count": cooperative.member_count,
            "public_listings": public_listings,
        },
    )


# ------------------------------------------------------------------
# Membership (farmer side)
# ------------------------------------------------------------------


@login_required
@role_required("FARMER")
def join_cooperative(request):
    """Farmer requests to join a cooperative."""
    farmer, _ = Farmer.objects.get_or_create(user=request.user)

    if farmer.memberships.filter(status=CooperativeMembership.Status.ACTIVE).exists():
        messages.info(request, "You already belong to a cooperative.")
        return redirect("farmers:profile")

    if request.method == "POST":
        form = JoinCooperativeForm(request.POST, farmer=farmer)
        if form.is_valid():
            CooperativeMembership.objects.create(
                cooperative=form.cleaned_data["cooperative"],
                farmer=farmer,
                notes=form.cleaned_data.get("message", ""),
            )
            messages.success(
                request,
                "Your request has been sent to the cooperative officers "
                "for review.",
            )
            return redirect("farmers:profile")
    else:
        form = JoinCooperativeForm(farmer=farmer)

    if not form.fields["cooperative"].queryset.exists():
        messages.info(
            request,
            "There are no cooperatives available to join right now.",
        )

    return render(request, "cooperatives/join.html", {"form": form})


# ------------------------------------------------------------------
# Officer management
# ------------------------------------------------------------------


@login_required
@role_required("OFFICER")
def officer_dashboard(request):
    """Manage the officer's cooperative: members, requests, listings."""
    cooperative = _officer_cooperative(request.user)
    if cooperative is None:
        return render(request, "cooperatives/officer_none.html", status=403)

    pending_members = (
        CooperativeMembership.objects.filter(
            cooperative=cooperative, status=CooperativeMembership.Status.PENDING
        )
        .select_related("farmer__user")
        .order_by("requested_at")
    )
    active_members = (
        CooperativeMembership.objects.filter(
            cooperative=cooperative, status=CooperativeMembership.Status.ACTIVE
        )
        .select_related("farmer__user")
        .order_by("farmer__user__username")
    )
    rejected_members = CooperativeMembership.objects.filter(
        cooperative=cooperative, status=CooperativeMembership.Status.REJECTED
    ).count()

    # Pending produce listings for this cooperative's farmers.
    from marketplace.models import ProduceListing

    pending_listings = ProduceListing.objects.filter(
        status=ProduceListing.Status.PENDING,
        farmer__memberships__cooperative=cooperative,
        farmer__memberships__status=CooperativeMembership.Status.ACTIVE,
    ).select_related("commodity", "unit", "farmer__user")

    return render(
        request,
        "cooperatives/officer_dashboard.html",
        {
            "cooperative": cooperative,
            "pending_members": pending_members,
            "active_members": active_members,
            "rejected_count": rejected_members,
            "pending_listings": pending_listings,
        },
    )


@login_required
@role_required("OFFICER")
def decide_membership(request, pk, action):
    """Approve or reject a membership request (POST only)."""
    if request.method != "POST":
        return redirect("cooperatives:officer_dashboard")

    cooperative = _officer_cooperative(request.user)
    if cooperative is None:
        return redirect("cooperatives:officer_dashboard")

    membership = get_object_or_404(
        CooperativeMembership,
        pk=pk,
        cooperative=cooperative,
        status=CooperativeMembership.Status.PENDING,
    )

    if action == "approve":
        if CooperativeMembership.objects.filter(
            farmer=membership.farmer, status=CooperativeMembership.Status.ACTIVE
        ).exists():
            messages.warning(
                request,
                f"{membership.farmer} already belongs to another cooperative.",
            )
            return redirect("cooperatives:officer_dashboard")
        membership.status = CooperativeMembership.Status.ACTIVE
        membership.decided_by = request.user
        membership.decided_at = timezone.now()
        membership.save(update_fields=["status", "decided_by", "decided_at"])
        messages.success(
            request, f"{membership.farmer} has been approved as a member."
        )
    elif action == "reject":
        membership.status = CooperativeMembership.Status.REJECTED
        membership.decided_by = request.user
        membership.decided_at = timezone.now()
        membership.save(update_fields=["status", "decided_by", "decided_at"])
        messages.info(request, f"{membership.farmer}'s request was rejected.")
    else:
        messages.error(request, "Unknown action.")

    return redirect("cooperatives:officer_dashboard")


@login_required
@role_required("OFFICER")
def edit_cooperative(request):
    """Officer edits their own cooperative's profile."""
    cooperative = _officer_cooperative(request.user)
    if cooperative is None:
        return redirect("cooperatives:officer_dashboard")

    if request.method == "POST":
        form = CooperativeForm(request.POST, instance=cooperative)
        if form.is_valid():
            form.save()
            messages.success(request, "Cooperative details updated.")
            return redirect("cooperatives:officer_dashboard")
    else:
        form = CooperativeForm(instance=cooperative)

    return render(
        request, "cooperatives/edit.html", {"form": form, "cooperative": cooperative}
    )
