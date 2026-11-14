"""Fair-trade scoring service (Module 6).

Scores a produce listing 0-100 using transparent, documented rules:

- Price fairness (40)  — listing price vs the recent recorded market
  average for the same commodity, district and unit. A price at or
  above the average earns full marks (the farmer is not underpaid);
  lower prices scale down proportionally. If no reference records
  exist, this criterion is excluded and the total is normalised over
  the remaining criteria (no invented reference prices).
- Quality grade (20)   — A 20, B 14, C 8.
- Cooperative (15)     — produced through a registered cooperative.
- Completeness (15)    — description (5), image (5), quantity in
  stock (5).
- Freshness (10)       — harvest within 30 days 10, 60 days 6,
  90 days 3, older 0.

Every score comes with a per-criterion breakdown so nothing is hidden.
"""
from datetime import timedelta
from decimal import Decimal

from django.db.models import Avg, Count
from django.utils import timezone

from .models import PriceRecord

PRICE_MAX = 40
GRADE_POINTS = {"A": 20, "B": 14, "C": 8}
COOPERATIVE_MAX = 15
COMPLETENESS_MAX = 15
FRESHNESS_MAX = 10

BANDS = [
    (85, "Excellent"),
    (70, "Good"),
    (55, "Fair"),
    (0, "Needs improvement"),
]

REFERENCE_WINDOW_DAYS = 90


def reference_price(commodity, district, unit):
    """Average recent recorded price for commodity+district+unit.

    Falls back to a platform-wide average for the same commodity and
    unit when the district has no records. Returns ``(average, count,
    scope_label)`` or ``(None, 0, None)`` when no data exists — never
    an invented number.
    """
    cutoff = timezone.localdate() - timedelta(days=REFERENCE_WINDOW_DAYS)
    base = PriceRecord.objects.filter(
        commodity=commodity, unit=unit, recorded_on__gte=cutoff
    )
    local = base.filter(district=district).aggregate(
        avg=Avg("price_per_unit"), n=Count("id")
    )
    if local["n"]:
        return local["avg"], local["n"], f"{district} district"
    wide = base.aggregate(avg=Avg("price_per_unit"), n=Count("id"))
    if wide["n"]:
        return wide["avg"], wide["n"], "all recorded districts"
    return None, 0, None


def score_listing(listing):
    """Return a transparent score dict for one listing."""
    components = []
    today = timezone.localdate()

    # --- Price fairness ------------------------------------------------
    ref, ref_count, scope = reference_price(
        listing.commodity, listing.farmer.district, listing.unit
    )
    if ref and ref > 0:
        ratio = Decimal(listing.price_per_unit) / ref
        earned = int(round(Decimal(PRICE_MAX) * min(Decimal(1), ratio)))
        components.append(
            {
                "key": "price",
                "label": "Price fairness vs recorded market average",
                "points": earned,
                "max": PRICE_MAX,
                "note": (
                    f"{listing.price_per_unit:,.0f} UGX vs {ref:,.0f} UGX "
                    f"average ({scope}, last {REFERENCE_WINDOW_DAYS} days, "
                    f"{ref_count} record{'s' if ref_count != 1 else ''})."
                ),
            }
        )
    else:
        components.append(
            {
                "key": "price",
                "label": "Price fairness vs recorded market average",
                "points": 0,
                "max": 0,
                "note": "No comparable price records yet — criterion excluded.",
            }
        )

    # --- Quality grade -------------------------------------------------
    grade = listing.quality_grade
    components.append(
        {
            "key": "grade",
            "label": "Quality grade",
            "points": GRADE_POINTS.get(grade, 0),
            "max": 20,
            "note": f"Grade {grade} as approved by the cooperative officer.",
        }
    )

    # --- Cooperative ---------------------------------------------------
    has_coop = listing.cooperative_id is not None
    components.append(
        {
            "key": "cooperative",
            "label": "Registered cooperative affiliation",
            "points": COOPERATIVE_MAX if has_coop else 0,
            "max": COOPERATIVE_MAX,
            "note": (
                f"Listed through {listing.cooperative.name}."
                if has_coop
                else "Independent farmer — no cooperative recorded."
            ),
        }
    )

    # --- Completeness --------------------------------------------------
    comp_points = 0
    comp_notes = []
    if listing.description and len(listing.description.strip()) >= 40:
        comp_points += 5
        comp_notes.append("description provided")
    if listing.image:
        comp_points += 5
        comp_notes.append("photo attached")
    if listing.quantity_available and listing.quantity_available > 0:
        comp_points += 5
        comp_notes.append("stock available")
    components.append(
        {
            "key": "completeness",
            "label": "Listing completeness",
            "points": comp_points,
            "max": COMPLETENESS_MAX,
            "note": (
                "Includes " + ", ".join(comp_notes) + "."
                if comp_notes
                else "Description, photo and stock quantity missing."
            ),
        }
    )

    # --- Freshness -----------------------------------------------------
    days = (today - listing.harvest_date).days
    if days <= 30:
        fresh, fresh_note = 10, f"harvested {days} day(s) ago"
    elif days <= 60:
        fresh, fresh_note = 6, f"harvested {days} days ago"
    elif days <= 90:
        fresh, fresh_note = 3, f"harvested {days} days ago"
    else:
        fresh, fresh_note = 0, f"harvested {days} days ago"
    components.append(
        {
            "key": "freshness",
            "label": "Harvest freshness",
            "points": fresh,
            "max": FRESHNESS_MAX,
            "note": f"Harvest date {listing.harvest_date:%d/%m/%Y} ({fresh_note}).",
        }
    )

    earned = sum(c["points"] for c in components)
    possible = sum(c["max"] for c in components)
    total = int(round(100 * earned / possible)) if possible else 0

    band = next(label for floor, label in BANDS if total >= floor)

    return {
        "total": total,
        "band": band,
        "components": components,
        "reference_price": ref,
        "reference_count": ref_count,
        "reference_scope": scope,
        "normalised": ref is None,
    }
