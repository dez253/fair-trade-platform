"""Orders, payments and delivery views (Modules 8-10).

Server-side permission rules (never enforced by hiding buttons alone):

* Placing an order      — BUYER role only, on a live listing, never own.
* Accept/decline        — seller side only: listing farmer, the
                          cooperative's officers, or an admin.
* Cancel                — buyer (while awaiting) or seller side.
* Record a payment      — the buyer, on their own accepted order,
                          never above the outstanding balance.
* Confirm/reject payment— seller side only.
* Dispatch delivery     — seller side only.
* Confirm receipt       — buyer (and admins) only.
* Complete order        — seller side, only when fully paid AND
                          received.
Non-participants receive 404 (orders are not publicly enumerable);
participants attempting a forbidden action receive 403.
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
from farmers.models import Farmer
from marketplace.forms import OrderForm, PaymentForm
from marketplace.models import ProduceListing
from marketplace.views import listing_detail_context
from notifications.services import notify, seller_side_users

from .models import Delivery, Order, Payment


# ------------------------------------------------------------------
# Shared permission helpers
# ------------------------------------------------------------------
def _is_seller(user, listing):
    """True when the user may act on the selling side of a listing."""
    if user.is_superuser or user.role == User.Role.ADMIN:
        return True
    if listing.farmer.user_id == user.id:
        return True
    if user.role == User.Role.OFFICER and listing.cooperative_id:
        return user.officer_assignments.filter(
            cooperative_id=listing.cooperative_id
        ).exists()
    return False


def _can_view(user, order):
    """Buyers see their own orders; everyone else needs a seller link."""
    if not user.is_authenticated:
        return False
    if order.buyer_id == user.id:
        return True
    return _is_seller(user, order.listing)


def _fetch_order_for(user, pk):
    """Load an order the user is allowed to see, or raise 404."""
    order = get_object_or_404(
        Order.objects.select_related(
            "listing__commodity",
            "listing__unit",
            "listing__farmer__user",
            "listing__cooperative",
            "buyer",
        ),
        pk=pk,
    )
    if not _can_view(user, order):
        raise Http404("Order not found.")
    return order


# ------------------------------------------------------------------
# Order listing and detail
# ------------------------------------------------------------------
@login_required
def order_list(request):
    """Orders visible to the current role, with a status filter."""
    user = request.user
    if user.is_superuser or user.role == User.Role.ADMIN:
        qs = Order.objects.all()
    elif user.role == User.Role.BUYER:
        qs = Order.objects.filter(buyer=user)
    elif user.role == User.Role.FARMER:
        farmer = Farmer.objects.filter(user=user).first()
        qs = (
            Order.objects.filter(listing__farmer=farmer)
            if farmer
            else Order.objects.none()
        )
    else:  # OFFICER — orders for cooperatives they are assigned to
        coop_ids = list(
            user.officer_assignments.values_list("cooperative_id", flat=True)
        )
        qs = Order.objects.filter(listing__cooperative_id__in=coop_ids)

    counts = {
        row["status"]: row["n"]
        for row in qs.values("status").annotate(n=Count("id"))
    }
    counts["all"] = sum(counts.values())

    status = request.GET.get("status", "")
    if status in Order.Status.values:
        qs = qs.filter(status=status)

    qs = qs.select_related(
        "listing__commodity", "listing__unit", "buyer"
    ).order_by("-created_at")
    page_obj = Paginator(qs, 20).get_page(request.GET.get("page"))

    if user.role == User.Role.BUYER:
        heading = "My Orders"
    elif user.role == User.Role.FARMER:
        heading = "Orders for My Listings"
    elif user.role == User.Role.OFFICER:
        heading = "Cooperative Orders"
    else:
        heading = "All Orders"

    return render(
        request,
        "orders/order_list.html",
        {
            "page_obj": page_obj,
            "counts": counts,
            "active_status": status if status in Order.Status.values else "",
            "heading": heading,
            "status_labels": dict(Order.Status.choices),
            "status_rows": [
                (value, label, counts.get(value, 0))
                for value, label in Order.Status.choices
            ],
        },
    )


def _detail_context(request, order, order_form=None, payment_form=None,
                    review_form=None):
    """Shared context for the order detail page."""
    user = request.user
    is_buyer = order.buyer_id == user.id
    is_seller = _is_seller(user, order.listing)

    delivery = Delivery.objects.filter(order=order).select_related(
        "dispatched_by", "received_by"
    ).first()
    payments = list(
        order.payments.select_related("recorded_by", "decided_by")
    )
    payment_rows = [
        {
            "payment": payment,
            "can_decide": is_seller
            and payment.status == Payment.Status.PENDING,
        }
        for payment in payments
    ]

    pending_payment = any(
        row["can_decide"] for row in payment_rows
    )
    actions = {
        "accept": is_seller and order.status == Order.Status.PENDING,
        "decline": is_seller and order.status == Order.Status.PENDING,
        "cancel": (
            (is_buyer and order.status == Order.Status.PENDING)
            or (
                is_seller
                and order.status
                in (Order.Status.PENDING, Order.Status.ACCEPTED)
            )
        ),
        "record_payment": (
            is_buyer
            and order.status == Order.Status.ACCEPTED
            and order.balance_due > 0
        ),
        "dispatch": (
            is_seller
            and order.status == Order.Status.ACCEPTED
            and delivery is not None
            and delivery.status == Delivery.Status.AWAITING
        ),
        "receive": (
            is_buyer
            and delivery is not None
            and delivery.status == Delivery.Status.DISPATCHED
        ),
        "complete": (
            is_seller
            and order.status == Order.Status.ACCEPTED
            and order.is_fully_paid
            and delivery is not None
            and delivery.status == Delivery.Status.RECEIVED
        ),
        "decide_payment": pending_payment,
    }

    # Feedback (Modules 13-14): reviews and disputes for this order.
    # Imported locally to keep the app-level import graph acyclic.
    from disputes.forms import DisputeForm, DisputeResolutionForm
    from disputes.models import Dispute
    from disputes.views import _resolvable_by
    from reviews.forms import ReviewForm
    from reviews.services import can_review

    reviews = list(
        order.reviews.select_related("author", "recipient")
    )
    disputes = list(
        order.disputes.select_related("raised_by", "resolved_by")
    )
    open_dispute = next(
        (row for row in disputes if row.status == Dispute.Status.OPEN),
        None,
    )
    can_review_now = can_review(user, order)
    dispute_allowed = (
        (is_buyer or is_seller)
        and order.status
        in (Order.Status.ACCEPTED, Order.Status.COMPLETED)
        and open_dispute is None
    )
    can_resolve = bool(
        open_dispute and _resolvable_by(user, order)
    )

    context = {
        "order": order,
        "listing": order.listing,
        "delivery": delivery,
        "payment_rows": payment_rows,
        "actions": actions,
        "is_buyer": is_buyer,
        "is_seller": is_seller,
        "status_labels": dict(Order.Status.choices),
        "payment_status_labels": dict(Payment.Status.choices),
        "delivery_status_labels": dict(Delivery.Status.choices),
        "method_labels": dict(Payment.Method.choices),
        "batches": order.batches.select_related("commodity", "unit"),
        "reviews": reviews,
        "disputes": disputes,
        "open_dispute": open_dispute,
        "can_review": can_review_now,
        "dispute_allowed": dispute_allowed,
        "can_withdraw_dispute": bool(
            open_dispute and open_dispute.raised_by_id == user.id
        ),
        "can_resolve_dispute": can_resolve,
        "dispute_categories": Dispute.Category.choices,
        "status_badges": dict(Dispute.Status.choices),
    }
    if review_form is not None:
        context["review_form"] = review_form
    elif can_review_now:
        context["review_form"] = ReviewForm()
    if dispute_allowed:
        context["dispute_form"] = DisputeForm()
    if can_resolve:
        context["resolution_form"] = DisputeResolutionForm()
    if order_form is not None:
        context["order_form"] = order_form
    if payment_form is not None:
        context["payment_form"] = payment_form
    elif actions["record_payment"]:
        # Ready-to-use form for the buyer's payment section.
        context["payment_form"] = PaymentForm(order=order)
    return context


@login_required
def order_detail(request, pk):
    """One order with payments, delivery and allowed actions."""
    order = _fetch_order_for(request.user, pk)
    return render(
        request, "orders/order_detail.html", _detail_context(request, order)
    )


# ------------------------------------------------------------------
# Placing an order (buyer)
# ------------------------------------------------------------------
@login_required
@role_required("BUYER")
def order_create(request, pk):
    """Create an order against a live listing (price frozen here)."""
    listing = get_object_or_404(
        ProduceListing.objects.select_related(
            "commodity", "unit", "farmer__user", "cooperative"
        ),
        pk=pk,
    )

    def back_with_errors(form):
        return render(
            request,
            "marketplace/detail.html",
            listing_detail_context(request, listing, order_form=form),
        )

    if request.method != "POST":
        return redirect("marketplace:detail", pk=listing.pk)

    if not listing.is_publicly_visible:
        messages.error(request, "This listing is no longer available.")
        return redirect("marketplace:detail", pk=listing.pk)
    if listing.farmer.user_id == request.user.id:
        messages.error(
            request, "You cannot order produce from your own listing."
        )
        return redirect("marketplace:detail", pk=listing.pk)

    form = OrderForm(request.POST, listing=listing)
    if not form.is_valid():
        return back_with_errors(form)

    order = form.save(commit=False)
    order.buyer = request.user
    order.listing = listing
    order.unit_price = listing.price_per_unit  # frozen for this deal
    order.save()
    notify(
        seller_side_users(listing),
        f"New order {order.order_number} placed for "
        f"{listing.commodity.name}",
        actor=request.user,
        link=f"/orders/{order.pk}/",
    )
    messages.success(
        request,
        f"Order {order.order_number} placed — awaiting the seller's "
        "decision.",
    )
    return redirect("orders:detail", pk=order.pk)


# ------------------------------------------------------------------
# Accept / decline / cancel
# ------------------------------------------------------------------
@login_required
def order_decide(request, pk, action):
    """Accept, decline or cancel an order (POST only)."""
    order = _fetch_order_for(request.user, pk)
    if request.method != "POST":
        return redirect("orders:detail", pk=order.pk)

    user = request.user
    is_buyer = order.buyer_id == user.id
    is_seller = _is_seller(user, order.listing)
    notes = request.POST.get("notes", "").strip()

    try:
        if action == "accept":
            if not is_seller:
                raise PermissionDenied
            order.accept(user)
            notify(
                [order.buyer],
                f"Order {order.order_number} accepted — stock reserved "
                "and delivery tracking opened.",
                actor=user,
                link=f"/orders/{order.pk}/",
            )
            messages.success(
                request,
                f"Order {order.order_number} accepted — stock reserved "
                "and delivery tracking opened.",
            )
        elif action == "decline":
            if not is_seller:
                raise PermissionDenied
            order.decline(user, notes)
            notify(
                [order.buyer],
                f"Order {order.order_number} declined."
                + (f" Reason: {notes}" if notes else ""),
                actor=user,
                link=f"/orders/{order.pk}/",
            )
            messages.info(
                request, f"Order {order.order_number} declined."
            )
        elif action == "cancel":
            if not (is_buyer or is_seller):
                raise Http404("Order not found.")
            if is_buyer and not is_seller and order.status != Order.Status.PENDING:
                raise ValueError(
                    "You can only cancel an order while it is awaiting "
                    "the seller's decision."
                )
            order.cancel(user, notes)
            other_side = (
                seller_side_users(order.listing)
                if is_buyer
                else [order.buyer]
            )
            notify(
                other_side,
                f"Order {order.order_number} cancelled."
                + (f" Note: {notes}" if notes else ""),
                actor=user,
                link=f"/orders/{order.pk}/",
            )
            messages.info(
                request, f"Order {order.order_number} cancelled."
            )
        else:
            messages.error(request, "Unknown order action.")
    except ValueError as exc:
        messages.error(request, str(exc))

    return redirect("orders:detail", pk=order.pk)


# ------------------------------------------------------------------
# Payments
# ------------------------------------------------------------------
@login_required
@role_required("BUYER")
def payment_create(request, pk):
    """Buyer records a payment attempt against their own order."""
    if request.method != "POST":
        return redirect("orders:detail", pk=pk)
    order = _fetch_order_for(request.user, pk)  # own orders only (buyer role)

    if order.status != Order.Status.ACCEPTED:
        messages.error(
            request, "Payments can only be recorded for accepted orders."
        )
        return redirect("orders:detail", pk=order.pk)

    form = PaymentForm(request.POST, order=order)
    if not form.is_valid():
        return render(
            request,
            "orders/order_detail.html",
            _detail_context(request, order, payment_form=form),
        )

    payment = form.save(commit=False)
    payment.order = order
    payment.recorded_by = request.user
    payment.save()
    notify(
        seller_side_users(order.listing),
        f"Payment of {payment.amount:,.0f} UGX recorded for order "
        f"{order.order_number} — awaiting confirmation.",
        actor=request.user,
        link=f"/orders/{order.pk}/",
    )
    messages.success(
        request,
        f"Payment of {payment.amount:,.0f} UGX recorded — awaiting "
        "confirmation by the seller.",
    )
    return redirect("orders:detail", pk=order.pk)


@login_required
def payment_decide(request, pk, action):
    """Seller side confirms or rejects a payment (POST only)."""
    payment = get_object_or_404(
        Payment.objects.select_related("order"), pk=pk
    )
    order = payment.order
    if not _can_view(request.user, order):
        raise Http404("Payment not found.")
    if request.method != "POST":
        return redirect("orders:detail", pk=order.pk)
    if not _is_seller(request.user, order.listing):
        raise PermissionDenied

    notes = request.POST.get("notes", "").strip()
    try:
        if action == "confirm":
            payment.confirm(request.user, notes)
            notify(
                [order.buyer],
                f"Payment of {payment.amount:,.0f} UGX confirmed for "
                f"order {order.order_number}.",
                actor=request.user,
                link=f"/orders/{order.pk}/",
            )
            messages.success(
                request,
                f"Payment of {payment.amount:,.0f} UGX confirmed.",
            )
        elif action == "reject":
            payment.reject(request.user, notes)
            notify(
                [order.buyer],
                f"Payment of {payment.amount:,.0f} UGX rejected for "
                f"order {order.order_number}."
                + (f" Reason: {notes}" if notes else ""),
                actor=request.user,
                link=f"/orders/{order.pk}/",
            )
            messages.info(request, "Payment rejected.")
        else:
            messages.error(request, "Unknown payment action.")
    except ValueError as exc:
        messages.error(request, str(exc))

    return redirect("orders:detail", pk=order.pk)


# ------------------------------------------------------------------
# Delivery and completion
# ------------------------------------------------------------------
@login_required
def delivery_transition(request, pk, action):
    """Dispatch (seller) or confirm receipt (buyer), POST only."""
    order = _fetch_order_for(request.user, pk)
    if request.method != "POST":
        return redirect("orders:detail", pk=order.pk)

    user = request.user
    is_buyer = order.buyer_id == user.id
    is_seller = _is_seller(user, order.listing)
    is_admin = user.is_superuser or user.role == User.Role.ADMIN
    delivery = Delivery.objects.filter(order=order).first()
    if delivery is None:
        messages.error(
            request,
            "This order has no delivery record — it must be accepted "
            "first.",
        )
        return redirect("orders:detail", pk=order.pk)

    notes = request.POST.get("notes", "").strip()
    try:
        if action == "dispatch":
            if not is_seller:
                raise PermissionDenied
            delivery.dispatch(user, notes)
            notify(
                [order.buyer],
                f"Order {order.order_number} dispatched — delivery is "
                "on its way.",
                actor=user,
                link=f"/orders/{order.pk}/",
            )
            messages.success(request, "Delivery marked as dispatched.")
        elif action == "receive":
            if not (is_buyer or is_admin):
                raise PermissionDenied
            delivery.receive(user)
            notify(
                seller_side_users(order.listing),
                f"Buyer confirmed receipt of order "
                f"{order.order_number}.",
                actor=user,
                link=f"/orders/{order.pk}/",
            )
            messages.success(
                request,
                "Receipt confirmed — the seller can now complete the "
                "order.",
            )
        else:
            messages.error(request, "Unknown delivery action.")
    except ValueError as exc:
        messages.error(request, str(exc))

    return redirect("orders:detail", pk=order.pk)


@login_required
def order_complete(request, pk):
    """Complete a fully paid, received order (seller side, POST)."""
    order = _fetch_order_for(request.user, pk)
    if request.method != "POST":
        return redirect("orders:detail", pk=order.pk)
    if not _is_seller(request.user, order.listing):
        raise PermissionDenied

    try:
        order.complete(request.user)
        notify(
            [order.buyer],
            f"Order {order.order_number} completed — thank you for "
            "trading fairly.",
            actor=request.user,
            link=f"/orders/{order.pk}/",
        )
        messages.success(
            request,
            f"Order {order.order_number} completed. Thank you for "
            "trading fairly.",
        )
    except ValueError as exc:
        messages.error(request, str(exc))

    return redirect("orders:detail", pk=order.pk)
