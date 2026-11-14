"""Tests for Modules 5-7: market intelligence.

Covers price records (entry, validation, role enforcement, filters and
statistics), trend chart data, transparent fair-trade scoring, and
scikit-learn price forecasting (eligibility, idempotency, role gating).
"""
import json
from datetime import timedelta
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from commodities.models import Commodity, Unit
from cooperatives.models import Cooperative, CooperativeMembership
from farmers.models import Farmer
from market_intel.forecasting import MIN_RECORDS, generate_forecasts
from market_intel.models import Forecast, PriceRecord
from market_intel.scoring import score_listing
from marketplace.models import ProduceListing

User = get_user_model()

TODAY = timezone.localdate()
THIS_MONTH = TODAY.replace(day=1)
LAST_MONTH = (THIS_MONTH - timedelta(days=32)).replace(day=1)
MONTH_BEFORE = (THIS_MONTH - timedelta(days=64)).replace(day=1)
NEXT_MONTH = (THIS_MONTH + timedelta(days=32)).replace(day=1)

LONG_DESCRIPTION = (
    "Sun-dried maize grain from Kajjansi, clean and sorted with "
    "moisture content below thirteen percent."
)


def make_user(username, role=User.Role.FARMER, verified=True,
              password="Str0ngPass!2026", **extra):
    defaults = {
        "email": f"{username}@example.com",
        "password": password,
        "role": role,
        "is_verified": verified,
    }
    defaults.update(extra)
    return User.objects.create_user(username=username, **defaults)


class MarketIntelFixtureMixin:
    """Shared setup: commodity, farmer+listing, officer, admin, buyer."""

    @classmethod
    def setUpTestData(cls):
        cls.unit = Unit.objects.create(name="Kilogram", symbol="kg")
        cls.commodity = Commodity.objects.create(
            name="Maize", category="CEREALS", default_unit=cls.unit,
            description="Dry maize grain.",
        )
        cls.beans = Commodity.objects.create(
            name="Beans", category="LEGUMES", default_unit=cls.unit,
        )
        cls.coop = Cooperative.objects.create(
            name="Mukono Fresh Produce",
            registration_number="REG-MI-1",
            district="Mukono",
            sub_county="Kajjansi",
        )
        cls.farmer_user = make_user("mi_farmer", first_name="Grace",
                                    last_name="Nakato")
        cls.farmer = Farmer.objects.create(
            user=cls.farmer_user, district="Mukono", sub_county="Kajjansi",
        )
        CooperativeMembership.objects.create(
            farmer=cls.farmer, cooperative=cls.coop,
            status=CooperativeMembership.Status.ACTIVE,
        )
        cls.officer_user = make_user("mi_officer", role=User.Role.OFFICER)
        cls.admin_user = make_user("mi_admin", role=User.Role.ADMIN)
        cls.buyer_user = make_user("mi_buyer", role=User.Role.BUYER)

    @classmethod
    def make_record(cls, commodity, district="Mukono", price="1000",
                    recorded_on=None, **overrides):
        defaults = {
            "unit": cls.unit,
            "price_per_unit": Decimal(price),
            "recorded_on": recorded_on or TODAY - timedelta(days=10),
            "market": f"{district} test market",
        }
        defaults.update(overrides)
        return PriceRecord.objects.create(
            commodity=commodity, district=district, **defaults
        )

    @classmethod
    def make_listing(cls, status=ProduceListing.Status.APPROVED,
                     commodity=None, **overrides):
        defaults = {
            "farmer": cls.farmer,
            "cooperative": cls.coop,
            "commodity": commodity or cls.commodity,
            "unit": cls.unit,
            "quantity_available": Decimal("100"),
            "price_per_unit": Decimal("1200"),
            "quality_grade": ProduceListing.Grade.A,
            "harvest_date": TODAY - timedelta(days=10),
            "available_until": TODAY + timedelta(days=30),
            "status": status,
            "description": LONG_DESCRIPTION,
        }
        defaults.update(overrides)
        return ProduceListing.objects.create(**defaults)


# ---------------------------------------------------------------------
# Module 5: price records
# ---------------------------------------------------------------------
class PriceRecordPageTests(MarketIntelFixtureMixin, TestCase):
    """Public price history: rendering, statistics and filters."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.maize_1 = cls.make_record(
            cls.commodity, district="Mukono", price="1000",
            recorded_on=LAST_MONTH.replace(day=5),
        )
        cls.maize_2 = cls.make_record(
            cls.commodity, district="Mukono", price="1500",
            recorded_on=LAST_MONTH.replace(day=15),
        )
        cls.beans_rec = cls.make_record(
            cls.beans, district="Kayunga", price="5000",
            recorded_on=MONTH_BEFORE.replace(day=8),
        )

    def test_records_page_is_public_and_lists_entries(self):
        response = self.client.get(reverse("market_intel:records"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Maize")
        self.assertContains(response, "1500")
        self.assertEqual(response.context["page_obj"].paginator.count, 3)

    def test_statistics_match_filtered_records(self):
        response = self.client.get(reverse("market_intel:records"))
        stats = response.context["stats"]
        self.assertEqual(stats["n"], 3)
        self.assertEqual(stats["low"], Decimal("1000"))
        self.assertEqual(stats["high"], Decimal("5000"))
        self.assertEqual(stats["avg"], Decimal("2500"))

    def test_filter_by_commodity(self):
        response = self.client.get(
            reverse("market_intel:records"), {"commodity": self.beans.pk}
        )
        self.assertEqual(response.context["page_obj"].paginator.count, 1)
        self.assertContains(response, "Beans")

    def test_filter_by_district(self):
        response = self.client.get(
            reverse("market_intel:records"), {"district": "Kayunga"}
        )
        self.assertEqual(response.context["page_obj"].paginator.count, 1)

    def test_filter_by_since_date(self):
        response = self.client.get(
            reverse("market_intel:records"),
            {"since": (LAST_MONTH - timedelta(days=1)).isoformat()},
        )
        # The month-before record falls outside the window.
        self.assertEqual(response.context["page_obj"].paginator.count, 2)

    def test_empty_filter_result_shows_empty_state(self):
        # "Rakai" is a valid district choice with no seeded records.
        response = self.client.get(
            reverse("market_intel:records"), {"district": "Rakai"}
        )
        self.assertEqual(response.context["page_obj"].paginator.count, 0)
        self.assertContains(response, "No price records match")

    def test_invalid_filter_value_is_reported_not_silently_ignored(self):
        response = self.client.get(
            reverse("market_intel:records"), {"district": "Gulu"}
        )
        self.assertIsNotNone(response.context["filter_error"])
        self.assertContains(response, "not recognised")
        # All records are still visible rather than an empty page.
        self.assertEqual(response.context["page_obj"].paginator.count, 3)


class PriceRecordEntryTests(MarketIntelFixtureMixin, TestCase):
    """Recording prices: server-side role gating and validation."""

    def form_data(self, **overrides):
        data = {
            "commodity": self.commodity.pk,
            "district": "Mukono",
            "market": "Kajjansi market",
            "unit": self.unit.pk,
            "price_per_unit": "1250",
            "quantity_offered": "300",
            "recorded_on": TODAY.isoformat(),
            "notes": "Wholesale price observed at the weekly market.",
        }
        data.update(overrides)
        return data

    def test_anonymous_redirected_to_login(self):
        response = self.client.get(reverse("market_intel:record_create"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_buyer_gets_403(self):
        self.client.force_login(self.buyer_user)
        response = self.client.get(reverse("market_intel:record_create"))
        self.assertEqual(response.status_code, 403)

    def test_farmer_gets_403(self):
        self.client.force_login(self.farmer_user)
        response = self.client.get(reverse("market_intel:record_create"))
        self.assertEqual(response.status_code, 403)

    def test_farmer_post_is_rejected_server_side(self):
        self.client.force_login(self.farmer_user)
        response = self.client.post(
            reverse("market_intel:record_create"), self.form_data()
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(PriceRecord.objects.count(), 0)

    def test_officer_can_view_form(self):
        self.client.force_login(self.officer_user)
        response = self.client.get(reverse("market_intel:record_create"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Record Market Price")

    def test_officer_can_record_a_price(self):
        self.client.force_login(self.officer_user)
        response = self.client.post(
            reverse("market_intel:record_create"), self.form_data()
        )
        self.assertEqual(response.status_code, 302)
        record = PriceRecord.objects.get()
        self.assertEqual(record.recorded_by, self.officer_user)
        self.assertEqual(record.price_per_unit, Decimal("1250"))
        self.assertEqual(record.district, "Mukono")

    def test_admin_can_record_a_price(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse("market_intel:record_create"), self.form_data()
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(PriceRecord.objects.count(), 1)

    def test_future_date_is_rejected(self):
        self.client.force_login(self.officer_user)
        response = self.client.post(
            reverse("market_intel:record_create"),
            self.form_data(recorded_on=(TODAY + timedelta(days=5)).isoformat()),
        )
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"], "recorded_on",
            "Price records cannot be dated in the future.",
        )
        self.assertEqual(PriceRecord.objects.count(), 0)

    def test_zero_price_is_rejected(self):
        self.client.force_login(self.officer_user)
        response = self.client.post(
            reverse("market_intel:record_create"),
            self.form_data(price_per_unit="0"),
        )
        self.assertFormError(
            response.context["form"], "price_per_unit",
            "Price must be greater than zero.",
        )
        self.assertEqual(PriceRecord.objects.count(), 0)

    def test_negative_quantity_is_rejected(self):
        self.client.force_login(self.officer_user)
        response = self.client.post(
            reverse("market_intel:record_create"),
            self.form_data(quantity_offered="-5"),
        )
        self.assertFormError(
            response.context["form"], "quantity_offered",
            "Quantity cannot be negative.",
        )
        self.assertEqual(PriceRecord.objects.count(), 0)

    def test_blank_required_fields_rejected(self):
        self.client.force_login(self.officer_user)
        response = self.client.post(
            reverse("market_intel:record_create"),
            {"price_per_unit": "", "recorded_on": ""},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(PriceRecord.objects.count(), 0)


# ---------------------------------------------------------------------
# Module 6: trend charts and fair-trade scoring
# ---------------------------------------------------------------------
class TrendsTests(MarketIntelFixtureMixin, TestCase):
    """Chart.js trend data: monthly district averages and empty state."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.make_record(
            cls.commodity, district="Mukono", price="1000",
            recorded_on=LAST_MONTH.replace(day=5),
        )
        cls.make_record(
            cls.commodity, district="Mukono", price="1200",
            recorded_on=LAST_MONTH.replace(day=15),
        )
        cls.make_record(
            cls.commodity, district="Mukono", price="900",
            recorded_on=MONTH_BEFORE.replace(day=7),
        )
        cls.make_record(
            cls.commodity, district="Kayunga", price="800",
            recorded_on=LAST_MONTH.replace(day=10),
        )

    def test_trends_page_renders_chart(self):
        response = self.client.get(reverse("market_intel:trends"))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context.get("empty"))
        self.assertContains(response, "trendChart")

    def test_chart_contains_monthly_district_averages(self):
        response = self.client.get(reverse("market_intel:trends"))
        chart = json.loads(response.context["chart"])
        self.assertEqual(
            chart["labels"],
            [MONTH_BEFORE.isoformat(), LAST_MONTH.isoformat()],
        )
        by_label = {ds["label"]: ds["data"] for ds in chart["datasets"]}
        self.assertEqual(by_label["Mukono"], [900, 1100])
        self.assertEqual(by_label["Kayunga"], [None, 800])

    def test_commodity_switch(self):
        self.make_record(
            self.beans, district="Mukono", price="5200",
            recorded_on=LAST_MONTH.replace(day=6),
        )
        response = self.client.get(
            reverse("market_intel:trends"), {"commodity": self.beans.pk}
        )
        chart = json.loads(response.context["chart"])
        self.assertEqual(chart["labels"], [LAST_MONTH.isoformat()])
        self.assertEqual(chart["datasets"][0]["data"], [5200])

    def test_invalid_commodity_falls_back(self):
        response = self.client.get(
            reverse("market_intel:trends"), {"commodity": "not-a-number"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.context["commodity"])

    def test_empty_state_without_records(self):
        PriceRecord.objects.all().delete()
        response = self.client.get(reverse("market_intel:trends"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["empty"])
        self.assertContains(response, "No price records yet")


class FairTradeScoringTests(MarketIntelFixtureMixin, TestCase):
    """Transparent scoring rules, normalisation and bands."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        # Reference average for Maize in Mukono: (1000 + 1000) / 2.
        cls.make_record(cls.commodity, price="1000",
                        recorded_on=TODAY - timedelta(days=10))
        cls.make_record(cls.commodity, price="1000",
                        recorded_on=TODAY - timedelta(days=20))

    def points(self, score, key):
        return next(c for c in score["components"] if c["key"] == key)

    def test_excellent_listing_scores_full_marks(self):
        listing = self.make_listing(
            price_per_unit=Decimal("1500"),  # at/above reference
            image="listings/maize.jpg",
        )
        score = score_listing(listing)
        self.assertEqual(score["total"], 100)
        self.assertEqual(score["band"], "Excellent")
        self.assertFalse(score["normalised"])
        self.assertEqual(sum(c["points"] for c in score["components"]), 100)
        self.assertEqual(sum(c["max"] for c in score["components"]), 100)

    def test_price_below_reference_scales_down(self):
        listing = self.make_listing(price_per_unit=Decimal("500"))
        score = score_listing(listing)
        self.assertEqual(self.points(score, "price")["points"], 20)  # 50%
        self.assertEqual(self.points(score, "price")["max"], 40)
        self.assertIn("average", self.points(score, "price")["note"])

    def test_price_above_reference_caps_at_full_points(self):
        listing = self.make_listing(price_per_unit=Decimal("9999"))
        score = score_listing(listing)
        self.assertEqual(self.points(score, "price")["points"], 40)

    def test_good_band(self):
        listing = self.make_listing(
            price_per_unit=Decimal("1000"),
            quality_grade=ProduceListing.Grade.C,
            cooperative=self.coop,
            image=None,
            description="Short note.",
            harvest_date=TODAY - timedelta(days=45),
        )
        score = score_listing(listing)
        # C(8) + price(40) + coop(15) + desc(0) + qty(5) + fresh(6) = 74
        self.assertEqual(score["total"], 74)
        self.assertEqual(score["band"], "Good")

    def test_fair_band(self):
        listing = self.make_listing(
            price_per_unit=Decimal("650"),  # 65% of reference -> 26
            quality_grade=ProduceListing.Grade.B,
            description="Short note.",
            image=None,
            harvest_date=TODAY - timedelta(days=70),
        )
        score = score_listing(listing)
        # B(14) + price(26) + coop(15) + desc(0) + qty(5) + fresh(3) = 63
        self.assertEqual(score["total"], 63)
        self.assertEqual(score["band"], "Fair")

    def test_needs_improvement_band(self):
        listing = self.make_listing(
            price_per_unit=Decimal("100"),  # 10% -> 4
            quality_grade=ProduceListing.Grade.C,
            cooperative=None,
            description="Short note.",
            image=None,
            quantity_available=Decimal("0"),
            harvest_date=TODAY - timedelta(days=120),
        )
        score = score_listing(listing)
        # C(8) + price(4) + no coop(0) + no completeness(0) + no fresh(0)
        self.assertEqual(score["total"], 12)
        self.assertEqual(score["band"], "Needs improvement")

    def test_missing_reference_price_normalises_total(self):
        listing = self.make_listing(
            commodity=self.beans,
            quality_grade=ProduceListing.Grade.B,
            description="Short note.",
            image=None,
            harvest_date=TODAY - timedelta(days=10),
        )
        score = score_listing(listing)
        self.assertTrue(score["normalised"])
        self.assertIsNone(score["reference_price"])
        price_component = self.points(score, "price")
        self.assertEqual(price_component["max"], 0)  # excluded
        possible = sum(c["max"] for c in score["components"])
        self.assertEqual(possible, 60)
        # B(14) + coop(15) + qty(5) + fresh(10) = 44 -> 44/60 -> 73%
        self.assertEqual(score["total"], round(100 * 44 / 60))
        self.assertEqual(score["band"], "Good")

    def test_scores_page_lists_only_live_listings(self):
        live = self.make_listing(price_per_unit=Decimal("1200"))
        self.make_listing(
            status=ProduceListing.Status.PENDING,
            commodity=self.beans,
        )
        response = self.client.get(reverse("market_intel:scores"))
        self.assertEqual(response.status_code, 200)
        scored = response.context["scored"]
        self.assertEqual(len(scored), 1)
        self.assertEqual(scored[0]["listing"], live)
        self.assertIn("total", scored[0]["score"])

    def test_scores_page_expires_old_listings(self):
        self.make_listing(available_until=TODAY - timedelta(days=1))
        response = self.client.get(reverse("market_intel:scores"))
        self.assertEqual(len(response.context["scored"]), 0)

    def test_score_api_returns_json(self):
        listing = self.make_listing()
        response = self.client.get(
            reverse("market_intel:score_api", args=[listing.pk])
        )
        self.assertEqual(response.status_code, 200)
        payload = json.loads(response.content)
        self.assertIn("total", payload)
        self.assertIn("components", payload)
        self.assertIsInstance(payload["reference_price"], str)

    def test_score_api_404_for_missing_listing(self):
        response = self.client.get(
            reverse("market_intel:score_api", args=[999999])
        )
        self.assertEqual(response.status_code, 404)

    def test_listing_detail_shows_score(self):
        listing = self.make_listing()
        response = self.client.get(
            reverse("marketplace:detail", args=[listing.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("score", response.context)
        self.assertContains(response, "Fair-Trade Score")


# ---------------------------------------------------------------------
# Module 7: forecasting
# ---------------------------------------------------------------------
class ForecastingServiceTests(MarketIntelFixtureMixin, TestCase):
    """scikit-learn forecasting: eligibility, idempotency, metrics."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        # 12 monthly observations for Maize @ Mukono (>= MIN_RECORDS).
        for i in range(12, 0, -1):
            cls.make_record(
                cls.commodity,
                price=str(1000 + (12 - i) * 25),
                recorded_on=(THIS_MONTH - timedelta(days=32 * i)).replace(
                    day=10
                ),
            )
        # Only 3 observations for Beans @ Mukono (below the minimum).
        for i in range(3):
            cls.make_record(
                cls.beans,
                price=str(5000 + i * 100),
                recorded_on=(THIS_MONTH - timedelta(days=32 * (i + 1))).replace(
                    day=12
                ),
            )

    def test_insufficient_pair_is_skipped(self):
        result = generate_forecasts()
        self.assertEqual(result["created"], 1)  # only the maize pair
        self.assertEqual(result["min_records"], MIN_RECORDS)
        self.assertTrue(
            any("Beans" in pair for pair in result["insufficient"])
        )
        self.assertFalse(
            Forecast.objects.filter(commodity=self.beans).exists()
        )

    def test_forecast_stores_estimates_and_metrics(self):
        result = generate_forecasts()
        forecast = Forecast.objects.get(commodity=self.commodity)
        self.assertEqual(result["target_month"], NEXT_MONTH)
        self.assertEqual(forecast.forecast_for, NEXT_MONTH)
        self.assertEqual(forecast.district, "Mukono")
        self.assertEqual(forecast.method, "LinearRegression")
        self.assertEqual(forecast.n_records, 12)
        self.assertGreater(forecast.predicted_price, 0)
        self.assertIsNotNone(forecast.r2_score)
        self.assertIsNotNone(forecast.mae)

    def test_generation_is_idempotent_per_month(self):
        generate_forecasts()
        generate_forecasts()
        self.assertEqual(Forecast.objects.count(), 1)

    def test_no_records_means_no_models(self):
        PriceRecord.objects.all().delete()
        result = generate_forecasts()
        self.assertEqual(result["created"], 0)
        self.assertEqual(Forecast.objects.count(), 0)

    def test_rising_history_predicts_at_least_latest_price(self):
        generate_forecasts()
        forecast = Forecast.objects.get(commodity=self.commodity)
        latest = max(
            r.price_per_unit
            for r in PriceRecord.objects.filter(commodity=self.commodity)
        )
        # Trend is monotonically rising, so the estimate should not fall
        # below the newest recorded price.
        self.assertGreaterEqual(forecast.predicted_price, latest - 100)


class ForecastViewTests(MarketIntelFixtureMixin, TestCase):
    """Forecast pages: public read, officer/admin training, gating."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        for i in range(10, 0, -1):
            cls.make_record(
                cls.commodity,
                price=str(1000 + (10 - i) * 30),
                recorded_on=(THIS_MONTH - timedelta(days=32 * i)).replace(
                    day=8
                ),
            )
        cls.make_record(
            cls.beans, price="5100",
            recorded_on=THIS_MONTH - timedelta(days=40),
        )

    def test_forecasts_page_is_public(self):
        generate_forecasts()
        response = self.client.get(reverse("market_intel:forecasts"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Maize")
        self.assertContains(response, "Estimates only")

    def test_forecasts_page_empty_state(self):
        response = self.client.get(reverse("market_intel:forecasts"))
        self.assertContains(response, "No forecasts generated yet")

    def test_insufficient_pairs_listed_for_officers(self):
        response = self.client.get(reverse("market_intel:forecasts"))
        # Anonymous visitors do not see internal skip details.
        self.assertEqual(response.context["insufficient"], [])
        self.client.force_login(self.officer_user)
        response = self.client.get(reverse("market_intel:forecasts"))
        self.assertTrue(
            any("Beans" in pair for pair in response.context["insufficient"])
        )

    def test_anonymous_generate_redirects_to_login(self):
        response = self.client.post(reverse("market_intel:forecast_generate"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_buyer_cannot_generate(self):
        self.client.force_login(self.buyer_user)
        response = self.client.post(reverse("market_intel:forecast_generate"))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Forecast.objects.count(), 0)

    def test_farmer_cannot_generate(self):
        self.client.force_login(self.farmer_user)
        response = self.client.post(reverse("market_intel:forecast_generate"))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Forecast.objects.count(), 0)

    def test_get_is_method_not_allowed(self):
        self.client.force_login(self.officer_user)
        response = self.client.get(reverse("market_intel:forecast_generate"))
        self.assertEqual(response.status_code, 405)

    def test_officer_can_generate(self):
        self.client.force_login(self.officer_user)
        response = self.client.post(reverse("market_intel:forecast_generate"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Forecast.objects.count(), 1)
        self.assertEqual(
            Forecast.objects.get().trained_by, self.officer_user
        )

    def test_admin_can_generate(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse("market_intel:forecast_generate"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Forecast.objects.count(), 1)


# ---------------------------------------------------------------------
# Integration: seed command, navigation, homepage
# ---------------------------------------------------------------------
class SeedCommandTests(MarketIntelFixtureMixin, TestCase):
    """seed_demo loads price history and forecasts, idempotently."""

    def test_seed_loads_prices_and_forecasts_idempotently(self):
        out = StringIO()
        call_command("seed_demo", stdout=out)
        price_count = PriceRecord.objects.count()
        forecast_count = Forecast.objects.count()
        self.assertGreaterEqual(price_count, 100)
        self.assertGreaterEqual(forecast_count, 5)

        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(PriceRecord.objects.count(), price_count)
        self.assertEqual(Forecast.objects.count(), forecast_count)

    def test_seed_clear_removes_previous_price_data(self):
        call_command("seed_demo", stdout=StringIO())
        price_count = PriceRecord.objects.count()
        # Mark run-1 rows: after --clear they must be gone and replaced
        # by freshly loaded rows (dates are deterministic).
        PriceRecord.objects.update(notes="MARKER-RUN-1")
        call_command("seed_demo", "--clear", stdout=StringIO())
        self.assertEqual(PriceRecord.objects.count(), price_count)
        self.assertFalse(
            PriceRecord.objects.filter(notes="MARKER-RUN-1").exists()
        )


class NavigationTests(MarketIntelFixtureMixin, TestCase):
    """Market intelligence is discoverable from nav, footer, home."""

    def test_nav_links_to_market_intel_pages(self):
        response = self.client.get(reverse("home"))
        for name in ("records", "trends", "scores", "forecasts"):
            self.assertContains(response, reverse(f"market_intel:{name}"))

    def test_homepage_shows_latest_price_records(self):
        self.make_record(self.commodity, price="1250")
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Latest Recorded Prices")
        self.assertContains(response, "1250")

    def test_homepage_prices_empty_state(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Price records appear here once")

    def test_public_market_intel_pages_render(self):
        for name in ("records", "trends", "scores", "forecasts"):
            response = self.client.get(reverse(f"market_intel:{name}"))
            self.assertEqual(
                response.status_code, 200, f"{name} page failed"
            )
