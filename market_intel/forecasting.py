"""Demand/price forecasting service (Module 7).

Trains a simple, explainable scikit-learn LinearRegression per
(commodity, district) pair on historical PriceRecord data and saves
the resulting estimate as a Forecast row.

Honesty rules:
- Predictions are estimates only, never live or guaranteed prices.
- A pair needs at least ``MIN_RECORDS`` observations before any model
  is trained — otherwise it is skipped (no guesswork).
- Model fit (R²) and mean absolute error are stored so readers can
  judge reliability themselves.

pandas / numpy / scikit-learn are imported lazily inside the functions
that train models: they take tens of seconds to import on this
filesystem, and Django must not pay that cost when it loads the
URLconf at startup.
"""
from datetime import timedelta
from decimal import Decimal

from django.db.models import Count
from django.utils import timezone

from .models import Forecast, PriceRecord

MIN_RECORDS = 8
METHOD = "LinearRegression"


def _features(dates, reference):
    """Build the feature matrix: elapsed days + seasonal month encoding."""
    import numpy as np
    import pandas as pd

    days = (dates - reference).dt.days.astype(float)
    month = dates.dt.month.astype(float)
    # Cyclic encoding keeps December next to January for the model.
    return pd.DataFrame(
        {
            "days": days,
            "month_sin": np.sin(2 * np.pi * month / 12),
            "month_cos": np.cos(2 * np.pi * month / 12),
        }
    )


def _train_one(frame, target):
    """Fit a LinearRegression for one target column.

    Returns ``(model, reference_date, r2, mae, n)`` or ``None`` when
    there is not enough usable data.
    """
    from sklearn.linear_model import LinearRegression
    from sklearn.metrics import mean_absolute_error, r2_score

    usable = frame.dropna(subset=[target])
    if len(usable) < MIN_RECORDS:
        return None

    reference = usable["recorded_on"].min()
    X = _features(usable["recorded_on"], reference)
    y = usable[target].astype(float).to_numpy()

    model = LinearRegression().fit(X, y)
    predicted = model.predict(X)
    fit_r2 = float(r2_score(y, predicted))
    fit_mae = float(mean_absolute_error(y, predicted))
    return model, reference, fit_r2, fit_mae, len(usable)


def generate_forecasts(user=None, target_month=None):
    """Train models for every eligible commodity+district pair.

    Returns a summary dict: ``{"created": int, "target_month": date,
    "insufficient": [...], "min_records": int}``. Pairs below
    ``MIN_RECORDS`` are skipped.
    """
    import numpy as np
    import pandas as pd

    if target_month is None:
        today = timezone.localdate()
        # First day of next month.
        target_month = (today.replace(day=1) + timedelta(days=32)).replace(day=1)

    pairs = (
        PriceRecord.objects.values("commodity_id", "commodity__name", "district")
        .annotate(n=Count("id"))
        .filter(n__gte=MIN_RECORDS)
        .order_by("commodity__name", "district")
    )
    eligible = list(pairs)

    # Pairs with too few records (reported so users know why skipped).
    insufficient_all = []
    eligible_keys = {(p["commodity_id"], p["district"]) for p in eligible}
    all_pairs = (
        PriceRecord.objects.values("commodity_id", "commodity__name", "district")
        .annotate(n=Count("id"))
        .order_by("commodity__name", "district")
    )
    for p in all_pairs:
        if (p["commodity_id"], p["district"]) not in eligible_keys:
            insufficient_all.append(
                f"{p['commodity__name']} ({p['district']}) — only {p['n']} "
                f"record{'s' if p['n'] != 1 else ''}"
            )

    created = 0
    for pair in eligible:
        commodity_id = pair["commodity_id"]
        district = pair["district"]
        records = PriceRecord.objects.filter(
            commodity_id=commodity_id, district=district
        ).order_by("recorded_on")

        frame = pd.DataFrame(
            records.values(
                "recorded_on",
                "price_per_unit",
                "quantity_offered",
            )
        )
        if frame.empty:
            continue
        frame["recorded_on"] = pd.to_datetime(frame["recorded_on"])

        price_fit = _train_one(frame, "price_per_unit")
        if price_fit is None:
            continue
        price_model, price_ref, price_r2, price_mae, price_n = price_fit

        # Predict at mid-month of the target month.
        point = target_month + timedelta(days=15)
        X_new = _features(pd.Series([pd.Timestamp(point)]), price_ref)
        predicted_price = max(
            Decimal("0"), Decimal(int(round(price_model.predict(X_new)[0])))
        )

        # Quantity model (optional — only if enough records carry a quantity).
        predicted_qty = None
        qty_frame = frame.dropna(subset=["quantity_offered"])
        if len(qty_frame) >= MIN_RECORDS:
            qty_fit = _train_one(frame, "quantity_offered")
            if qty_fit is not None:
                qty_model, qty_ref, _, _, _ = qty_fit
                X_qty = _features(pd.Series([pd.Timestamp(point)]), qty_ref)
                raw = qty_model.predict(X_qty)[0]
                predicted_qty = Decimal(str(round(max(0.0, float(raw)), 2)))

        r2_for_price = price_r2 if np.isfinite(price_r2) else None
        mae_for_price = price_mae if np.isfinite(price_mae) else None

        Forecast.objects.update_or_create(
            commodity_id=commodity_id,
            district=district,
            forecast_for=target_month,
            defaults={
                "predicted_price": predicted_price,
                "predicted_quantity": predicted_qty,
                "method": METHOD,
                "r2_score": r2_for_price,
                "mae": mae_for_price,
                "n_records": price_n,
                "trained_by": user,
            },
        )
        created += 1

    return {
        "created": created,
        "target_month": target_month,
        "insufficient": insufficient_all,
        "min_records": MIN_RECORDS,
    }
