"""Dispute views: raise, resolve, withdraw and browse disputes.

Permission rules (server-side):

* Raising   — participants of the order only (buyer, listing farmer,
              the cooperative's officers), only on ACCEPTED or
              COMPLETED orders, and only while no dispute for that
              order is already OPEN. Non-participants → 404, wrong
              action by a participant → 403.
* Resolving — admin, or an officer assigned to the listing's
              cooperative (404 for unrelated users, 403 for
              participants who may not decide).
* Withdrawing — the user who raised it (others → 403 / 404).
* The list view is scoped to the officer's own cooperatives, or
              platform-wide for admins.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import role_required
from accounts.models import User
from notifications.services import notify, seller_side_users
from orders.models import Order
from orders.views import _fetch_order_for

from .forms import DisputeForm, DisputeResolutionForm
from .models import Dispute


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------
def _participant_ids(order):
    """Everyone entitled to see/act on this order's disputes."""
    listing = order.listing
    ids = {listing.farmer.user_id, order.buyer_id}
    if listing.cooperative_id:
        ids |= set(
            listing.cooperative.officer_assignments.values_list(
                "user_id", flat=True
            )
        )
    return ids


def _resolvable_by(user, order):
    """Admins always; officers only for their own cooperative."""
    if user.is_superuser or user.role == User.Role.ADMIN:
        return True
    listing = order.listing
    if listing.cooperative_id and user.role == User.Role.OFFICER:
        return listing.cooperative.officer_assignments.filter(
            user=user
        ).exists()
    return False


def _fetch_dispute_for(user, pk):
    """Load a dispute if ``user`` is a participant or a resolver."""
    dispute = get_object_or_404(
        Dispute.objects.select_related(
            "order__listing__farmer__user",
            "order__buyer",
            "raised_by",
            "resolved_by",
        ),
        pk=pk,
    )
    related = (
        user.pk in _participant_ids(dispute.order)
        or _resolvable_by(user, dispute.order)
    )
    if not related:
        raise Http404("Dispute not found.")
    return dispute


def _scoped_disputes(user):
    """Disputes this officer/admin is allowed to browse."""
    qs = Dispute.objects.select_related(
        "order__listing__farmer__user",
        "order__buyer",
        "raised_by",
        "resolved_by",
    )
    if user.is_superuser or user.role == User.Role.ADMIN:
        return qs
    coop_ids = list(
        user.officer_assignments.values_list("cooperative_id", flat=True)
    )
    return qs.filter(order__listing__cooperative_id__in=coop_ids)


# ------------------------------------------------------------------
# Raise a dispute (participants)
# ------------------------------------------------------------------
@login_required
def dispute_create(request, pk):
    """Raise a dispute about your own order."""
    order = _fetch_order_for(request.user, pk)  # 404 for strangers

    if request.method != "POST":
        return redirect("orders:detail", pk=order.pk)

    if order.status not in (
        Order.Status.ACCEPTED,
        Order.Status.COMPLETED,
    ):
        raise PermissionDenied(
            "Disputes can only be raised once the seller has accepted "
            "the order."
        )
    if order.disputes.filter(
        status=Dispute.Status.OPEN
    ).exists():
        raise PermissionDenied(
            "This order already has an open dispute."
        )

    form = DisputeForm(request.POST)
    if form.is_valid():
        dispute = form.save(commit=False)
        dispute.order = order
        dispute.raised_by = request.user
        dispute.save()
        other_side = (
            seller_side_users(order.listing)
            if request.user.pk == order.buyer_id
            else [order.buyer]
        )
        notify(
            other_side,
            f"Dispute raised on order {order.order_number}: "
            f"{dispute.get_category_display()}",
            actor=request.user,
            link=f"/orders/{order.pk}/",
        )
        messages.success(
            request,
            "Dispute raised — the cooperative officers and platform "
            "admins have been notified.",
        )
        return redirect("orders:detail", pk=order.pk)

    messages.error(request, "Please correct the errors in the dispute.")
    return redirect("orders:detail", pk=order.pk)


# ------------------------------------------------------------------
# Resolve / withdraw
# ------------------------------------------------------------------
@login_required
def dispute_resolve(request, pk):
    """Record an officer/admin decision on an open dispute (POST)."""
    dispute = _fetch_dispute_for(request.user, pk)
    if request.method != "POST":
        return redirect("orders:detail", pk=dispute.order_id)
    if not _resolvable_by(request.user, dispute.order):
        raise PermissionDenied(
            "Only cooperative officers and admins can resolve disputes."
        )

    form = DisputeResolutionForm(request.POST)
    if form.is_valid():
        try:
            dispute.resolve(request.user, form.cleaned_data["resolution"])
        except ValueError as exc:
            messages.error(request, str(exc))
            return redirect("orders:detail", pk=dispute.order_id)
        notify(
            [
                user_id
                for user_id in _participant_ids(dispute.order)
                if user_id != request.user.pk
            ],
            f"Dispute on order {dispute.order.order_number} resolved: "
            f"{dispute.resolution[:80]}",
            actor=request.user,
            link=f"/orders/{dispute.order_id}/",
        )
        messages.success(request, "Dispute resolved.")
        return redirect("orders:detail", pk=dispute.order_id)

    messages.error(request, form.errors["resolution"][0])
    return redirect("orders:detail", pk=dispute.order_id)


@login_required
def dispute_withdraw(request, pk):
    """Withdraw your own open dispute (POST)."""
    dispute = _fetch_dispute_for(request.user, pk)
    if request.method != "POST":
        return redirect("orders:detail", pk=dispute.order_id)
    if dispute.raised_by_id != request.user.pk:
        raise PermissionDenied(
            "Only the party who raised the dispute may withdraw it."
        )
    try:
        dispute.withdraw(request.user)
    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect("orders:detail", pk=dispute.order_id)

    other_side = (
        seller_side_users(dispute.order.listing)
        if request.user.pk == dispute.order.buyer_id
        else [dispute.order.buyer]
    )
    notify(
        other_side,
        f"Dispute on order {dispute.order.order_number} withdrawn by "
        "the complainant.",
        actor=request.user,
        link=f"/orders/{dispute.order_id}/",
    )
    messages.info(request, "Dispute withdrawn.")
    return redirect("orders:detail", pk=dispute.order_id)


# ------------------------------------------------------------------
# Officer / admin queue
# ------------------------------------------------------------------
@login_required
@role_required(User.Role.OFFICER, User.Role.ADMIN)
def dispute_list(request):
    """Open/resolved disputes in this officer's cooperatives (or all)."""
    qs = _scoped_disputes(request.user)
    status = request.GET.get("status", "OPEN")
    if status not in (Dispute.Status.OPEN, Dispute.Status.RESOLVED,
                      Dispute.Status.WITHDRAWN):
        status = Dispute.Status.OPEN
    qs = qs.filter(status=status)

    page_obj = Paginator(qs, 20).get_page(request.GET.get("page"))
    counts = {
        row["status"]: row["n"]
        for row in _scoped_disputes(request.user)
        .values("status")
        .annotate(n=Count("id"))
    }
    status_rows = [
        (value, label, counts.get(value, 0))
        for value, label in Dispute.Status.choices
    ]
    return render(
        request,
        "disputes/list.html",
        {
            "page_obj": page_obj,
            "status": status,
            "status_rows": status_rows,
            "resolution_form": DisputeResolutionForm(),
        },
    )
