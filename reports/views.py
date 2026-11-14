"""Reports views: order contract PDF and role-scoped summary report.

Permissions:

* Contract PDF     — same participants as the order itself (buyer or
                     seller side), and only once the order is accepted
                     or completed (a pending order has no agreed deal
                     to certify). Non-participants get 404.
* Summary (HTML)   — every logged-in role, but the figures are scoped
                     server-side: farmer sees own listings/orders,
                     officer sees own cooperatives, buyer sees own
                     orders, admin sees everything.
* Summary PDF      — identical data to the HTML page.
"""
from datetime import datetime, time

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.db.models import Count, Sum

from accounts.models import User
from farmers.models import Farmer
from marketplace.models import ProduceListing
from orders.models import Order, Payment
from orders.views import _fetch_order_for
from traceability.models import TraceBatch

from .pdf import build_contract_pdf, build_summary_pdf

CONTENT_TYPE_PDF = "application/pdf"


# ------------------------------------------------------------------
# Order contract
# ------------------------------------------------------------------
@login_required
def order_contract(request, pk):
    """Download the supply contract PDF for one order."""
    order = _fetch_order_for(request.user, pk)  # 404 for strangers
    if order.status not in (Order.Status.ACCEPTED, Order.Status.COMPLETED):
        messages.info(
            request,
            "The contract becomes available once the seller accepts "
            "this order.",
        )
        return redirect("orders:detail", pk=order.pk)

    pdf = build_contract_pdf(order)
    response = HttpResponse(pdf, content_type=CONTENT_TYPE_PDF)
    response["Content-Disposition"] = (
        f'attachment; filename="contract-{order.order_number}.pdf"'
    )
    return response


# ------------------------------------------------------------------
# Summary report data (shared by the HTML page and the PDF)
# ------------------------------------------------------------------
def _scope_for(user):
    """Return (label, order_qs, listing_qs, batch_qs) for this role."""
    if user.is_superuser or user.role == User.Role.ADMIN:
        return (
            "Platform-wide (all roles)",
            Order.objects.all(),
            ProduceListing.objects.all(),
            TraceBatch.objects.all(),
        )
    if user.role == User.Role.BUYER:
        return (
            "My purchases as a buyer",
            Order.objects.filter(buyer=user),
            ProduceListing.objects.none(),
            TraceBatch.objects.filter(order__buyer=user),
        )
    if user.role == User.Role.OFFICER:
        coop_ids = list(
            user.officer_assignments.values_list("cooperative_id", flat=True)
        )
        return (
            "My cooperative(s)",
            Order.objects.filter(listing__cooperative_id__in=coop_ids),
            ProduceListing.objects.filter(cooperative_id__in=coop_ids),
            TraceBatch.objects.filter(cooperative_id__in=coop_ids),
        )
    # FARMER
    farmer = Farmer.objects.filter(user=user).first()
    if farmer is None:
        return (
            "My records (no farmer profile yet)",
            Order.objects.none(),
            ProduceListing.objects.none(),
            TraceBatch.objects.none(),
        )
    return (
        "My records as a farmer",
        Order.objects.filter(listing__farmer=farmer),
        ProduceListing.objects.filter(farmer=farmer),
        TraceBatch.objects.filter(farmer=farmer),
    )


def _parse_date(value):
    """Parse an ISO date (yyyy-mm-dd) from the query string."""
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def build_summary(user, date_from, date_to):
    """Aggregate figures for the current user's scope and period."""
    from marketplace.models import ProduceListing  # local: avoids cycle

    label, order_qs, listing_qs, batch_qs = _scope_for(user)

    # Period filter on order creation time.
    period_qs = order_qs
    if date_from:
        period_qs = period_qs.filter(
            created_at__date__gte=date_from
        )
    if date_to:
        period_qs = period_qs.filter(created_at__date__lte=date_to)

    status_rows = list(Order.Status.choices)
    counts = {
        row["status"]: row["n"]
        for row in period_qs.values("status").annotate(n=Count("id"))
    }
    order_total = sum(counts.values())

    # Money: confirmed payments on in-scope orders within the period.
    revenue = (
        Payment.objects.filter(
            order__in=order_qs, status=Payment.Status.CONFIRMED
        )
    )
    if date_from:
        revenue = revenue.filter(recorded_at__date__gte=date_from)
    if date_to:
        revenue = revenue.filter(recorded_at__date__lte=date_to)
    revenue_ugx = revenue.aggregate(total=Sum("amount"))["total"] or 0

    order_value_ugx = sum(
        order.quantity * order.unit_price for order in period_qs
    )
    avg_order_ugx = (
        int(order_value_ugx / order_total) if order_total else 0
    )

    # Top commodities by ordered value within the period.
    agg = {}
    for order in period_qs.select_related(
        "listing__commodity", "listing__unit"
    ):
        row = agg.setdefault(
            order.listing.commodity_id,
            {
                "name": order.listing.commodity.name,
                "unit": order.listing.unit.symbol,
                "orders": 0,
                "quantity": 0.0,
                "value": 0,
            },
        )
        row["orders"] += 1
        row["quantity"] += float(order.quantity)
        row["value"] += int(order.quantity * order.unit_price)
    top_commodities = sorted(
        agg.values(), key=lambda r: r["value"], reverse=True
    )[:5]

    listing_count = listing_qs.count()
    listing_live_count = listing_qs.filter(
        status=ProduceListing.Status.APPROVED
    ).count()

    return {
        "scope_label": label,
        "status_labels": status_rows,
        "order_counts": counts,
        "order_total": order_total,
        "revenue_ugx": int(revenue_ugx),
        "order_value_ugx": int(order_value_ugx),
        "avg_order_ugx": avg_order_ugx,
        "listing_count": listing_count,
        "listing_live_count": listing_live_count,
        "batch_count": batch_qs.count(),
        "payment_count": Payment.objects.filter(
            order__in=order_qs
        ).count(),
        "top_commodities": top_commodities,
        "date_from": date_from,
        "date_to": date_to,
        "order_qs": period_qs,
    }


def _period_from_request(request):
    """Read and validate the from/to query parameters."""
    date_from = _parse_date(request.GET.get("from", ""))
    date_to = _parse_date(request.GET.get("to", ""))
    error = None
    if request.GET.get("from") and date_from is None:
        error = "Invalid start date — use yyyy-mm-dd."
    elif request.GET.get("to") and date_to is None:
        error = "Invalid end date — use yyyy-mm-dd."
    elif date_from and date_to and date_from > date_to:
        error = "The start date cannot be after the end date."
        date_from = date_to = None
    return date_from, date_to, error


# ------------------------------------------------------------------
# Summary pages
# ------------------------------------------------------------------
@login_required
def summary(request):
    """Role-scoped figures with a period filter (HTML page)."""
    date_from, date_to, error = _period_from_request(request)
    if error:
        messages.error(request, error)

    data = build_summary(request.user, date_from, date_to)
    return render(
        request,
        "reports/summary.html",
        {
            **data,
            "from_value": date_from.isoformat() if date_from else "",
            "to_value": date_to.isoformat() if date_to else "",
            "status_counts": [
                (value, label, data["order_counts"].get(value, 0))
                for value, label in data["status_labels"]
            ],
        },
    )


@login_required
def summary_pdf(request):
    """The same figures as the HTML page, as a PDF download."""
    date_from, date_to, error = _period_from_request(request)
    if error:
        messages.error(request, error)

    data = build_summary(request.user, date_from, date_to)
    pdf = build_summary_pdf(request, data)
    response = HttpResponse(pdf, content_type=CONTENT_TYPE_PDF)
    stamp = timezone.now().strftime("%Y%m%d")
    response["Content-Disposition"] = (
        f'attachment; filename="fairtradeug-report-{stamp}.pdf"'
    )
    return response
