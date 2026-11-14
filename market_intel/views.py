"""Market intelligence views (Modules 5-7): price records, trend
charts, fair-trade scores and demand/price forecasts.

Price history is public read-only; recording prices and training
models are restricted to cooperative officers and administrators.
"""
import json
from collections import defaultdict

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Max, Min
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from commodities.models import Commodity
from marketplace.forms import PriceFilterForm, PriceRecordForm
from marketplace.models import ProduceListing

from .forecasting import MIN_RECORDS, generate_forecasts
from .models import Forecast, PriceRecord
from .scoring import REFERENCE_WINDOW_DAYS, score_listing

DISCLAIMER = (
    "Price records are observations entered by cooperative officers and "
    "administrators. Charts, scores and forecasts derived from them are "
    "estimates — not live market feeds or guaranteed prices."
)


# ---------------------------------------------------------------------
# Module 5: price records
# ---------------------------------------------------------------------

def records(request):
    """Public price-record history with filters."""
    qs = PriceRecord.objects.select_related(
        "commodity", "unit", "recorded_by"
    )
    form = PriceFilterForm(request.GET or None)
    filter_error = None
    if form.is_valid():
        data = form.cleaned_data
        if data.get("commodity"):
            qs = qs.filter(commodity=data["commodity"])
        if data.get("district"):
            qs = qs.filter(district=data["district"])
        if data.get("since"):
            qs = qs.filter(recorded_on__gte=data["since"])
    elif request.GET:
        filter_error = (
            "Some filter values were not recognised — showing all records."
        )

    # Summary statistics for the current filter (no invented data).
    stats = qs.aggregate(
        n=Count("id"),
        avg=Avg("price_per_unit"),
        low=Min("price_per_unit"),
        high=Max("price_per_unit"),
    )

    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "market_intel/records.html",
        {
            "form": form,
            "page_obj": page_obj,
            "stats": stats,
            "filter_error": filter_error,
            "disclaimer": DISCLAIMER,
        },
    )


@login_required
@role_required("OFFICER", "ADMIN")
def record_create(request):
    """Officer/admin records an observed market price."""
    if request.method == "POST":
        form = PriceRecordForm(request.POST)
        if form.is_valid():
            record = form.save(commit=False)
            record.recorded_by = request.user
            record.save()
            messages.success(
                request,
                f"Price recorded: {record.commodity.name} at "
                f"{record.price_per_unit:,.0f} UGX/{record.unit.symbol}.",
            )
            return redirect("market_intel:records")
    else:
        form = PriceRecordForm()

    return render(
        request,
        "market_intel/record_form.html",
        {"form": form, "disclaimer": DISCLAIMER},
    )


# ---------------------------------------------------------------------
# Module 6: trend charts + fair-trade scores
# ---------------------------------------------------------------------

def trends(request):
    """Chart.js trend page — one line per district for one commodity."""
    commodities = Commodity.objects.filter(
        is_active=True, price_records__isnull=False
    ).distinct()
    commodity_id = request.GET.get("commodity")
    commodity = None
    if commodity_id and commodity_id.isdigit():
        commodity = commodities.filter(pk=commodity_id).first()
    if commodity is None:
        commodity = commodities.first()

    context = {
        "commodities": commodities,
        "commodity": commodity,
        "disclaimer": DISCLAIMER,
        "reference_window": REFERENCE_WINDOW_DAYS,
    }
    if commodity is None:
        context["empty"] = True
        return render(request, "market_intel/trends.html", context)

    # Pre-aggregate into monthly averages per district for the chart.
    records = PriceRecord.objects.filter(commodity=commodity).values_list(
        "recorded_on", "district", "price_per_unit"
    )
    monthly = defaultdict(list)
    districts = set()
    for recorded_on, district, price in records:
        key = (recorded_on.replace(day=1).isoformat(), district)
        monthly[key].append(price)
        districts.add(district)

    labels = sorted({key[0] for key in monthly})
    label_index = {label: i for i, label in enumerate(labels)}

    palette = [
        "#198754", "#0d6efd", "#ffc107", "#dc3545",
        "#6f42c1", "#fd7e14", "#20c997", "#6c757d",
    ]
    datasets = []
    for i, district in enumerate(sorted(districts)):
        data = [None] * len(labels)
        for (label, dist), prices in monthly.items():
            if dist != district:
                continue
            avg = sum(prices) / len(prices)
            data[label_index[label]] = int(round(avg))
        datasets.append(
            {
                "label": district,
                "data": data,
                "borderColor": palette[i % len(palette)],
                "backgroundColor": palette[i % len(palette)],
                "tension": 0.25,
                "spanGaps": False,
            }
        )

    context["chart"] = json.dumps({"labels": labels, "datasets": datasets})
    context["total_records"] = sum(
        len(prices) for prices in monthly.values()
    )
    return render(request, "market_intel/trends.html", context)


def fair_trade_scores(request):
    """Public list of live listings with transparent score breakdowns."""
    listings = (
        ProduceListing.objects.filter(
            status=ProduceListing.Status.APPROVED,
            available_until__gte=timezone.localdate(),
            quantity_available__gt=0,
        )
        .select_related("commodity", "unit", "farmer__user", "cooperative")
        .order_by("-created_at")
    )

    commodity_id = request.GET.get("commodity")
    if commodity_id and commodity_id.isdigit():
        listings = listings.filter(commodity_id=commodity_id)

    paginator = Paginator(listings, 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    scored = [
        {"listing": listing, "score": score_listing(listing)}
        for listing in page_obj.object_list
    ]

    return render(
        request,
        "market_intel/scores.html",
        {
            "scored": scored,
            "page_obj": page_obj,
            "commodities": Commodity.objects.filter(is_active=True),
            "selected_commodity": int(commodity_id)
            if commodity_id and commodity_id.isdigit()
            else None,
            "disclaimer": DISCLAIMER,
        },
    )


def listing_score_api(request, pk):
    """JSON score for one listing (used by the listing detail page)."""
    listing = (
        ProduceListing.objects.filter(pk=pk)
        .select_related("commodity", "unit", "farmer__user", "cooperative")
        .first()
    )
    if listing is None:
        return JsonResponse({"error": "Not found."}, status=404)
    score = score_listing(listing)
    score["reference_price"] = (
        str(score["reference_price"]) if score["reference_price"] else None
    )
    return JsonResponse(score)


# ---------------------------------------------------------------------
# Module 7: forecasts (basic demand/price prediction)
# ---------------------------------------------------------------------

def forecast_list(request):
    """Public forecast page with prominent estimate disclaimer."""
    forecasts = Forecast.objects.select_related(
        "commodity", "trained_by"
    ).order_by("-forecast_for", "commodity__name")

    # Most recent forecast month first, grouped in the template.
    latest_month = forecasts.values_list("forecast_for", flat=True).first()
    forecasts = forecasts.filter(forecast_for=latest_month)

    insufficient = []
    if request.user.is_authenticated and request.user.role in (
        "OFFICER", "ADMIN"
    ):
        pairs = (
            PriceRecord.objects.values("commodity__name", "district")
            .annotate(n=Count("id"))
            .order_by("commodity__name", "district")
        )
        insufficient = [
            f"{p['commodity__name']} ({p['district']}) — {p['n']} "
            f"record{'s' if p['n'] != 1 else ''}"
            for p in pairs
            if p["n"] < MIN_RECORDS
        ]

    return render(
        request,
        "market_intel/forecasts.html",
        {
            "forecasts": forecasts,
            "latest_month": latest_month,
            "insufficient": insufficient,
            "disclaimer": DISCLAIMER,
        },
    )


@login_required
@role_required("OFFICER", "ADMIN")
@require_POST
def forecast_generate(request):
    """Train models on recorded history and save estimates."""
    result = generate_forecasts(user=request.user)
    if result["created"]:
        messages.success(
            request,
            f"{result['created']} forecast(s) generated for "
            f"{result['target_month']:%m/%Y} using "
            f"{result['min_records']}+ records per pair.",
        )
    else:
        messages.warning(
            request,
            "No forecasts generated — no commodity/district pair has "
            f"at least {result['min_records']} price records yet.",
        )
    if result["insufficient"]:
        messages.info(
            request,
            "Skipped (not enough records): "
            + "; ".join(result["insufficient"][:5])
            + ("…" if len(result["insufficient"]) > 5 else ""),
        )
    return redirect("market_intel:forecasts")
