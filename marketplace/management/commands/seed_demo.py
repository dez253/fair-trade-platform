"""Seed the database with realistic (but fictional) Ugandan demo data.

Everything created here is sample data for development and testing:
names, cooperatives and registration numbers are made up and must not be
confused with real organisations. Prices are sample figures for testing
the UI, not real market prices.

Usage:
    python manage.py seed_demo              # safe to re-run (idempotent)
    python manage.py seed_demo --clear      # wipe demo records first
"""
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from commodities.models import Commodity, Unit
from cooperatives.models import (
    Cooperative,
    CooperativeMembership,
    CooperativeOfficer,
)
from farmers.models import Farmer
from market_intel.models import Forecast, PriceRecord
from marketplace.models import ProduceListing
from notifications.models import Notification
from orders.models import Delivery, Order, Payment
from traceability.models import TraceBatch, TraceEvent

DEMO_PASSWORD = "FairTradeUG-demo"  # printed by the command; demo only.
DEMO_EMAIL_SUFFIX = "@demo.ftug.test"


class Command(BaseCommand):
    help = (
        "Load fictional Ugandan demo data (units, commodities, "
        "cooperatives, farmers, listings, price records, forecasts)."
    )

    # ------------------------------------------------------------------
    # Reference data (all fictional)
    # ------------------------------------------------------------------
    UNITS = [
        ("Kilogram", "kg"),
        ("Bag", "bag"),
        ("Bunch", "bunch"),
        ("Piece", "piece"),
        ("Litre", "L"),
    ]

    # (name, category, unit symbol, description)
    COMMODITIES = [
        ("Maize", "CEREALS", "kg", "Dry maize grain, common in central Uganda."),
        ("Beans", "LEGUMES", "kg", "Bean grain, local and improved varieties."),
        ("Millet", "CEREALS", "kg", "Pearl millet and finger millet grain."),
        ("Coffee Arabica", "CASH_CROPS", "kg", "Arabica coffee parchment and beans."),
        ("Coffee Robusta", "CASH_CROPS", "kg", "Robusta coffee beans, a major Uganda export crop."),
        ("Sim Sim (Sesame)", "CASH_CROPS", "kg", "Sesame seed for oil and food use."),
        ("Groundnuts", "LEGUMES", "kg", "Shelled and unshelled groundnuts."),
        ("Matooke", "FRUITS_VEG", "bunch", "Cooking green bananas, a staple crop."),
        ("Cassava", "ROOTS", "kg", "Fresh cassava tubers and chips."),
        ("Irish Potatoes", "ROOTS", "kg", "Fresh Irish potatoes from highland farms."),
        ("Sunflower", "CASH_CROPS", "kg", "Sunflower seed for oil pressing."),
        ("Onions", "FRUITS_VEG", "kg", "Red and white bulb onions."),
    ]

    # (name, registration number, district, sub-county, description)
    COOPERATIVES = [
        (
            "Mukono Fresh Produce Cooperative Society",
            "DEMO-COOP-001",
            "Mukono",
            "Kajjansi",
            "A cooperative of smallholder farmers trading maize, beans and "
            "vegetables in Mukono district. Focus on fair pricing and "
            "quality grading for market access.",
        ),
        (
            "Kiira Coffee Growers Association",
            "DEMO-COOP-002",
            "Kiira",
            "Naguru",
            "Coffee growers organising washing, drying and cooperative "
            "marketing of Arabica and Robusta coffee.",
        ),
        (
            "Kayunga Maize Producers Group",
            "DEMO-COOP-003",
            "Kayunga",
            "Kayunga Town Council",
            "Maize producers pooling harvests for bulk sale and shared "
            "drying infrastructure.",
        ),
        (
            "Masaka Matooke Growers Union",
            "DEMO-COOP-004",
            "Masaka",
            "Kako",
            "Matooke and banana growers coordinating transport and buyer "
            "linkages to urban markets.",
        ),
        (
            "Luwero Legumes & Oil Seeds Cooperative",
            "DEMO-COOP-005",
            "Luwero",
            "Luweero Town Council",
            "Farmers growing beans, groundnuts, sunflower and sesame with "
            "shared storage and grading services.",
        ),
    ]

    # Officer accounts: (username, first name, last name, cooperative district)
    OFFICERS = [
        ("officer_mukono", "Agnes", "Kyomuhendo", "Mukono"),
        ("officer_kiira", "Robert", "Ssekaletonde", "Kiira"),
        ("officer_kayunga", "Florence", "Nakiganda", "Kayunga"),
        ("officer_masaka", "Joseph", "Bbale", "Masaka"),
        ("officer_luwero", "Christine", "Aciro", "Luwero"),
    ]

    # Farmer accounts: (username, first, last, district, sub-county, parish)
    FARMERS = [
        ("grace_nakato", "Grace", "Nakato", "Mukono", "Kajjansi", "Nagojje"),
        ("peter_muwonge", "Peter", "Muwonge", "Mukono", "Wakisi", "Wakisi"),
        ("sarah_nabirye", "Sarah", "Nabirye", "Kayunga", "Kayunga Town Council", "Bbaale"),
        ("john_okello", "John", "Okello", "Luweero", "Luweero Town Council", "Luweero"),
        ("mary_auma", "Mary", "Auma", "Masaka", "Kako", "Kako"),
        ("david_kiggundu", "David", "Kiggundu", "Kiira", "Naguru", "Naguru"),
        ("esther_namutebi", "Esther", "Namutebi", "Masaka", "Kako", "Nnyongo"),
        ("samuel_ssekandi", "Samuel", "Ssekandi", "Luwero", "Luweero Town Council", "Kikandwa"),
    ]

    # Farmer -> cooperative district (None = pending request only)
    FARMER_COOP = {
        "grace_nakato": "Mukono",
        "peter_muwonge": "Mukono",
        "sarah_nabirye": "Kayunga",
        "john_okello": "Luwero",
        "mary_auma": "Masaka",
        "david_kiggundu": "Kiira",
        "esther_namutebi": None,
        "samuel_ssekandi": "Luwero",
    }

    # Farmer -> commodities they grow
    FARMER_INTERESTS = {
        "grace_nakato": ["Maize", "Beans"],
        "peter_muwonge": ["Maize", "Sunflower"],
        "sarah_nabirye": ["Maize", "Millet"],
        "john_okello": ["Beans", "Groundnuts"],
        "mary_auma": ["Matooke", "Cassava"],
        "david_kiggundu": ["Coffee Arabica", "Coffee Robusta"],
        "esther_namutebi": ["Matooke", "Onions"],
        "samuel_ssekandi": ["Beans", "Groundnuts"],
    }

    # (farmer, commodity, qty, price UGX/unit, grade,
    #  harvest offset days, available-until offset days, status, description)
    LISTINGS = [
        ("grace_nakato", "Maize", "500", "1200", "A", -3, 25, "APPROVED",
         "Sun-dried maize grain, clean and sorted. Moisture below 13%. "
         "Available for bulk purchase from Kajjansi."),
        ("peter_muwonge", "Maize", "300", "1150", "B", -5, 18, "APPROVED",
         "Maize grain from Wakisi. Dried on raised beds, sieved."),
        ("sarah_nabirye", "Maize", "800", "1100", "A", -2, 30, "APPROVED",
         "Large lot of Kayunga maize, uniform kernel size, ready for "
         "immediate collection."),
        ("grace_nakato", "Beans", "200", "5500", "A", -4, 22, "APPROVED",
         "Rosecoco beans, hand-picked and double-sorted."),
        ("john_okello", "Beans", "150", "5200", "B", -6, 20, "APPROVED",
         "Local beans from Luweero, well dried in the sun."),
        ("john_okello", "Groundnuts", "80", "9000", "A", -7, 15, "APPROVED",
         "Shelled groundnuts, no aflatoxin signs, from Kikandwa."),
        ("david_kiggundu", "Coffee Arabica", "120", "18000", "A", -10, 40, "APPROVED",
         "Arabica parchment coffee, raised-bed dried, carefully sorted."),
        ("david_kiggundu", "Coffee Robusta", "250", "9500", "B", -8, 35, "APPROVED",
         "Robusta coffee beans, ready for pulping."),
        ("mary_auma", "Matooke", "60", "7000", "A", -1, 10, "APPROVED",
         "Fresh matooke bunches from Kako, harvested this week."),
        ("esther_namutebi", "Matooke", "45", "6500", "B", -2, 8, "APPROVED",
         "Matooke bunches, grade B, firm and green."),
        ("samuel_ssekandi", "Beans", "100", "5400", "A", -3, 28, "APPROVED",
         "N26 beans, premium sorting, from Kikandwa farms."),
        ("peter_muwonge", "Sunflower", "400", "2800", "A", -9, 26, "APPROVED",
         "Sunflower seed for oil pressing, low moisture."),
        # Awaiting officer approval
        ("sarah_nabirye", "Millet", "180", "3200", "B", -4, 21, "PENDING",
         "Pearl millet grain, recently threshed."),
        ("grace_nakato", "Onions", "90", "4800", "A", -2, 14, "PENDING",
         "Red bulb onions, cured and graded."),
        # Rejected with notes
        ("esther_namutebi", "Cassava", "250", "900", "C", -1, 5, "REJECTED",
         "Fresh cassava tubers from Nnyongo."),
        # Sold
        ("mary_auma", "Matooke", "30", "7500", "A", -6, 12, "SOLD",
         "Early matooke lot, sold to a Kampala buyer."),
        # Expired
        ("john_okello", "Groundnuts", "50", "9500", "A", -40, -3, "EXPIRED",
         "Old groundnuts listing, no longer available."),
    ]

    # Demo price history: (commodity, district, base UGX/unit,
    # monthly upward step, typical quantity offered).
    # 14 monthly observations per pair so forecasting (min 8) works.
    PRICE_SERIES = [
        ("Maize", "Mukono", 1150, 15, 300),
        ("Maize", "Kayunga", 1100, 12, 400),
        ("Beans", "Mukono", 5300, 40, 150),
        ("Beans", "Luwero", 5200, 35, 200),
        ("Coffee Arabica", "Kiira", 18000, 150, 120),
        ("Coffee Robusta", "Kiira", 9500, 80, 250),
        ("Matooke", "Masaka", 7000, 50, 60),
        ("Groundnuts", "Luwero", 9000, 60, 80),
        ("Sunflower", "Luwero", 2800, 20, 400),
        ("Millet", "Kayunga", 3200, 25, 180),
    ]

    # Pairs with deliberately too few records (to demonstrate the
    # "insufficient data" skip in forecasting).
    # (commodity, district, base, step, qty, records)
    SHORT_PRICE_SERIES = [
        ("Onions", "Masaka", 4800, 30, 90, 3),
        ("Cassava", "Masaka", 900, 5, 250, 5),
    ]

    # Demo orders: (order number, farmer username, commodity, quantity,
    # target state). Buyer is always the seeded demo buyer.
    # (number, farmer, commodity, qty, state)
    DEMO_ORDERS = [
        ("DEMO-ORD-001", "grace_nakato", "Maize", "100", "accepted"),
        ("DEMO-ORD-002", "john_okello", "Beans", "50", "pending"),
        ("DEMO-ORD-003", "mary_auma", "Matooke", "20", "completed"),
        ("DEMO-ORD-004", "sarah_nabirye", "Maize", "100", "declined"),
        ("DEMO-ORD-005", "samuel_ssekandi", "Beans", "30", "cancelled"),
    ]

    # Demo traceability batches. Each carries a fixed trace_token so the
    # seed stays idempotent (batch codes are generated per run).
    # (trace_token, order_number | (farmer, commodity), extra events)
    DEMO_BATCHES = [
        # Fulfils the accepted maize order — dispatched, not yet received.
        ("demo-trace-001", {"order": "DEMO-ORD-001"},
         ["INSPECTED", "PACKED", "LISTED", "DISPATCHED"]),
        # Fulfils the completed matooke order — full journey.
        ("demo-trace-002", {"order": "DEMO-ORD-003"},
         ["INSPECTED", "PACKED", "LISTED", "DISPATCHED", "RECEIVED"]),
        # A standalone beans batch still on the marketplace.
        ("demo-trace-003", {"farmer": "samuel_ssekandi", "commodity": "Beans"},
         ["INSPECTED", "PACKED", "LISTED"]),
    ]

    EVENT_TEXT = {
        "INSPECTED": "Graded and inspected by the cooperative officer.",
        "PACKED": "Bagged, tagged and stored before dispatch.",
        "LISTED": "Offered on the FairTradeUG marketplace.",
        "DISPATCHED": "Handed to transport for delivery to the buyer.",
        "RECEIVED": "Received and checked by the buyer.",
    }

    # ------------------------------------------------------------------
    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Delete previously seeded demo records before loading.",
        )

    def handle(self, *args, **options):
        if options["clear"]:
            self._clear()

        self._seed_units_and_commodities()
        self._seed_cooperatives()
        self._seed_farmers_and_listings()
        self._seed_orders()
        self._seed_traceability()
        self._seed_notifications()
        self._seed_feedback()
        self._seed_price_records()

        self.stdout.write(self.style.SUCCESS("Demo data loaded."))
        self.stdout.write(
            self.style.WARNING(
                f"Demo accounts share this password: {DEMO_PASSWORD} "
                "(emails end with @demo.ftug.test). Change or remove them "
                "before any real deployment."
            )
        )

    # ------------------------------------------------------------------
    def _clear(self):
        demo_users = User.objects.filter(email__endswith=DEMO_EMAIL_SUFFIX)
        # Trade records must go before the users/listings they protect.
        TraceBatch.objects.filter(farmer__user__in=demo_users).delete()
        demo_orders = Order.objects.filter(buyer__in=demo_users)
        Payment.objects.filter(order__in=demo_orders).delete()
        demo_orders.delete()
        ProduceListing.objects.filter(farmer__user__in=demo_users).delete()
        CooperativeMembership.objects.filter(farmer__user__in=demo_users).delete()
        CooperativeOfficer.objects.filter(user__in=demo_users).delete()
        Farmer.objects.filter(user__in=demo_users).delete()
        demo_users.delete()
        Cooperative.objects.filter(
            registration_number__startswith="DEMO-COOP-"
        ).delete()
        demo_commodities = Commodity.objects.filter(
            name__in=[name for name, _, _, _ in self.COMMODITIES]
        )
        Forecast.objects.filter(commodity__in=demo_commodities).delete()
        PriceRecord.objects.filter(commodity__in=demo_commodities).delete()
        demo_commodities.delete()
        Unit.objects.filter(symbol__in=[sym for _, sym in self.UNITS]).delete()
        self.stdout.write("Previous demo records removed.")

    # ------------------------------------------------------------------
    def _seed_units_and_commodities(self):
        self.units = {}
        for name, symbol in self.UNITS:
            unit, _ = Unit.objects.get_or_create(
                symbol=symbol, defaults={"name": name}
            )
            self.units[symbol] = unit

        for name, category, unit_symbol, description in self.COMMODITIES:
            Commodity.objects.get_or_create(
                name=name,
                defaults={
                    "category": category,
                    "default_unit": self.units[unit_symbol],
                    "description": description,
                    "is_active": True,
                },
            )
        self.stdout.write(
            f"  {Unit.objects.count()} units, {Commodity.objects.count()} commodities."
        )

    # ------------------------------------------------------------------
    def _seed_cooperatives(self):
        self.cooperatives = {}
        for name, reg, district, sub_county, description in self.COOPERATIVES:
            coop, _ = Cooperative.objects.get_or_create(
                registration_number=reg,
                defaults={
                    "name": name,
                    "district": district,
                    "sub_county": sub_county,
                    "description": description,
                    "is_active": True,
                },
            )
            self.cooperatives[district] = coop

        for username, first, last, district in self.OFFICERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": f"{username}{DEMO_EMAIL_SUFFIX}",
                    "first_name": first,
                    "last_name": last,
                    "role": User.Role.OFFICER,
                    "is_verified": True,
                },
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save(update_fields=["password"])
            coop = self.cooperatives[district]
            CooperativeOfficer.objects.get_or_create(
                user=user,
                cooperative=coop,
                defaults={"title": "Cooperative Officer"},
            )
        self.stdout.write(
            f"  {Cooperative.objects.count()} cooperatives with officers."
        )

    # ------------------------------------------------------------------
    def _seed_farmers_and_listings(self):
        # Demo buyer so the platform has at least one non-farmer demo user.
        buyer, created = User.objects.get_or_create(
            username="buyer_kampala",
            defaults={
                "email": f"buyer_kampala{DEMO_EMAIL_SUFFIX}",
                "first_name": "Ronald",
                "last_name": "Ssemakula",
                "role": User.Role.BUYER,
                "is_verified": True,
            },
        )
        if created:
            buyer.set_password(DEMO_PASSWORD)
            buyer.save(update_fields=["password"])

        farmers = {}
        for username, first, last, district, sub_county, parish in self.FARMERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": f"{username}{DEMO_EMAIL_SUFFIX}",
                    "first_name": first,
                    "last_name": last,
                    "role": User.Role.FARMER,
                    "is_verified": True,
                },
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save(update_fields=["password"])
            farmer, _ = Farmer.objects.get_or_create(
                user=user,
                defaults={
                    "district": district,
                    "sub_county": sub_county,
                    "parish": parish,
                    "land_size_acres": Decimal("3.50"),
                },
            )
            farmers[username] = farmer

            # Cooperative membership (active or pending).
            coop_district = self.FARMER_COOP[username]
            if coop_district:
                coop = self.cooperatives[coop_district]
                CooperativeMembership.objects.get_or_create(
                    farmer=farmer,
                    cooperative=coop,
                    status=CooperativeMembership.Status.ACTIVE,
                    defaults={"decided_at": timezone.now()},
                )
            else:
                coop = self.cooperatives["Masaka"]
                CooperativeMembership.objects.get_or_create(
                    farmer=farmer,
                    cooperative=coop,
                    status=CooperativeMembership.Status.PENDING,
                )

            # Commodity interests.
            names = self.FARMER_INTERESTS[username]
            farmer.primary_commodities.set(
                Commodity.objects.filter(name__in=names)
            )

        self.stdout.write(f"  {Farmer.objects.count()} farmer profiles.")

        # Listings in mixed states so every screen has content.
        #
        # The natural key is (farmer, commodity, description): the
        # description text is fixed in LISTINGS, so re-running the seed
        # — on any later date — matches the existing row instead of
        # duplicating it (date-relative fields live only in defaults).
        today = timezone.localdate()
        created_count = 0
        for (
            username, commodity_name, qty, price, grade,
            harvest_offset, until_offset, status, description,
        ) in self.LISTINGS:
            farmer = farmers[username]
            commodity = Commodity.objects.get(name=commodity_name)
            membership = farmer.memberships.filter(
                status=CooperativeMembership.Status.ACTIVE
            ).first()
            listing, created = ProduceListing.objects.get_or_create(
                farmer=farmer,
                commodity=commodity,
                description=description,
                defaults={
                    "cooperative": membership.cooperative if membership else None,
                    "unit": commodity.default_unit,
                    "quantity_available": Decimal(qty),
                    "price_per_unit": Decimal(price),
                    "quality_grade": grade,
                    "status": status,
                    "harvest_date": today + timedelta(days=harvest_offset),
                    "available_until": today + timedelta(days=until_offset),
                },
            )
            if not created:
                # Roll the relative dates forward so the demo never
                # silently expires (or becomes "harvested tomorrow").
                fresh_dates = {
                    "harvest_date": today + timedelta(days=harvest_offset),
                    "available_until": today + timedelta(days=until_offset),
                }
                if any(
                    getattr(listing, field) != value
                    for field, value in fresh_dates.items()
                ):
                    for field, value in fresh_dates.items():
                        setattr(listing, field, value)
                    listing.save(update_fields=list(fresh_dates))
                continue
            created_count += 1
            if status == "APPROVED":
                listing.reviewed_at = timezone.now()
                listing.save(update_fields=["reviewed_at"])
            elif status == "REJECTED":
                listing.review_notes = (
                    "Quantity does not match supporting photos — please "
                    "reweigh and resubmit."
                )
                listing.reviewed_at = timezone.now()
                listing.save(update_fields=["review_notes", "reviewed_at"])

        self.stdout.write(
            f"  {ProduceListing.objects.count()} listings "
            f"({created_count} newly created)."
        )

    # ------------------------------------------------------------------
    def _seed_orders(self):
        """Demo orders in every state (idempotent via order_number)."""
        from cooperatives.models import CooperativeOfficer

        buyer = User.objects.get(username="buyer_kampala")
        created_count = 0

        for number, farmer_user, commodity_name, qty, state in self.DEMO_ORDERS:
            listing = ProduceListing.objects.filter(
                farmer__user__username=farmer_user,
                commodity__name=commodity_name,
                status=ProduceListing.Status.APPROVED,
            ).order_by("-created_at").first()
            if listing is None:
                self.stdout.write(
                    self.style.WARNING(
                        f"  Skipping {number}: no live listing for "
                        f"{farmer_user}'s {commodity_name}."
                    )
                )
                continue

            officer_assignment = CooperativeOfficer.objects.filter(
                cooperative=listing.cooperative
            ).select_related("user").first()
            actor = officer_assignment.user if officer_assignment else buyer

            order, created = Order.objects.get_or_create(
                order_number=number,
                defaults={
                    "buyer": buyer,
                    "listing": listing,
                    "quantity": Decimal(qty),
                    "unit_price": listing.price_per_unit,
                    "notes": "Please deliver on Monday morning.",
                },
            )
            if not created:
                continue
            created_count += 1

            if state == "pending":
                continue
            if state == "declined":
                order.decline(
                    actor,
                    "Photos do not match the stated grade — please "
                    "resubmit with fresh pictures.",
                )
                continue
            if state == "cancelled":
                order.cancel(
                    buyer, "Buyer cancelled before acceptance."
                )
                continue

            # accepted / completed: full payment + delivery movement
            order.accept(actor)
            payment = Payment.objects.create(
                order=order,
                amount=order.total_ugx,
                method=Payment.Method.MOBILE_MONEY,
                reference=f"DEMO-MMO-{number[-3:]}",
                recorded_by=buyer,
            )
            payment.confirm(actor, "Mobile money receipt checked.")
            delivery = order.delivery
            delivery.dispatch(
                actor, "Collected by cooperative transport, bagged and tagged."
            )
            if state == "completed":
                delivery.receive(buyer)
                order.complete(actor)

        self.stdout.write(
            f"  {Order.objects.count()} orders "
            f"({created_count} newly created), "
            f"{Payment.objects.count()} payments, "
            f"{Delivery.objects.count()} deliveries."
        )

    # ------------------------------------------------------------------
    def _seed_traceability(self):
        """Demo trace batches with full chain-of-custody timelines.

        Idempotent via the fixed demo trace_token values. The harvest
        event is created automatically; later events are appended here.
        """
        from datetime import datetime, time as dt_time

        from django.utils import timezone

        def _at(date):
            """Noon on ``date``, clamped to the present moment."""
            moment = timezone.make_aware(
                datetime.combine(date, dt_time(12, 0))
            )
            return min(moment, timezone.now())

        created_count = 0
        for token, link, extra_events in self.DEMO_BATCHES:
            if "order" in link:
                order = Order.objects.filter(
                    order_number=link["order"]
                ).select_related("listing").first()
                if order is None:
                    self.stdout.write(
                        self.style.WARNING(
                            f"  Skipping batch {token}: order "
                            f"{link['order']} not found."
                        )
                    )
                    continue
                listing = order.listing
                quantity = order.quantity
                order_obj = order
            else:
                listing = ProduceListing.objects.filter(
                    farmer__user__username=link["farmer"],
                    commodity__name=link["commodity"],
                    status=ProduceListing.Status.APPROVED,
                ).order_by("-created_at").first()
                if listing is None:
                    self.stdout.write(
                        self.style.WARNING(
                            f"  Skipping batch {token}: no live listing "
                            f"for {link['farmer']}'s {link['commodity']}."
                        )
                    )
                    continue
                quantity = listing.quantity_available
                order_obj = None

            batch, created = TraceBatch.objects.get_or_create(
                trace_token=token,
                defaults={
                    "farmer": listing.farmer,
                    "cooperative": listing.cooperative,
                    "commodity": listing.commodity,
                    "unit": listing.unit,
                    "listing": listing,
                    "order": order_obj,
                    "quantity": quantity,
                    "harvest_date": listing.harvest_date,
                    "quality_grade": listing.quality_grade,
                    "notes": (
                        "Sun-dried, hand-sorted and bagged on the farm."
                    ),
                    "created_by": listing.farmer.user,
                },
            )
            if not created:
                continue
            created_count += 1

            officer_user = None
            if listing.cooperative_id:
                from cooperatives.models import CooperativeOfficer

                assignment = CooperativeOfficer.objects.filter(
                    cooperative=listing.cooperative
                ).select_related("user").first()
                officer_user = (
                    assignment.user if assignment else listing.farmer.user
                )
            else:
                officer_user = listing.farmer.user

            day = batch.harvest_date
            for index, event_type in enumerate(extra_events, start=1):
                day = day + timedelta(days=1)
                occurred = _at(day)
                # Dispatch/receive follow the real delivery record when
                # this batch fulfils an order.
                if (
                    event_type == "DISPATCHED"
                    and order_obj is not None
                    and hasattr(order_obj, "delivery")
                ):
                    delivery = order_obj.delivery
                    if delivery.dispatched_at:
                        occurred = delivery.dispatched_at
                if (
                    event_type == "RECEIVED"
                    and order_obj is not None
                    and hasattr(order_obj, "delivery")
                ):
                    delivery = order_obj.delivery
                    if delivery.received_at:
                        occurred = delivery.received_at
                TraceEvent.objects.create(
                    batch=batch,
                    event_type=event_type,
                    occurred_at=occurred,
                    description=self.EVENT_TEXT.get(event_type, ""),
                    location=f"{listing.farmer.sub_county}, "
                    f"{listing.farmer.district}",
                    recorded_by=officer_user,
                )

        self.stdout.write(
            f"  {TraceBatch.objects.count()} trace batches "
            f"({created_count} newly created), "
            f"{TraceEvent.objects.count()} chain-of-custody events."
        )

    # ------------------------------------------------------------------
    def _seed_notifications(self):
        """A few demo notifications so the navbar bell badge has content.

        Mirrors the real events raised by the order lifecycle. Idempotent:
        ``notify()`` dedupes on (recipient, verb, link).
        """
        from notifications.services import notify

        # (recipient, order number, verb template)
        specs = [
            (
                "grace_nakato",
                "DEMO-ORD-001",
                "New order {n} placed for Maize — awaiting the seller's "
                "decision.",
            ),
            (
                "buyer_kampala",
                "DEMO-ORD-001",
                "Order {n} accepted — stock reserved and delivery "
                "tracking opened.",
            ),
            (
                "officer_mukono",
                "DEMO-ORD-001",
                "Payment of {amount} UGX recorded for order {n} — "
                "awaiting confirmation.",
            ),
            (
                "buyer_kampala",
                "DEMO-ORD-003",
                "Order {n} completed — thank you for trading fairly.",
            ),
        ]

        created_count = 0
        for username, order_number, template in specs:
            order = Order.objects.filter(order_number=order_number).first()
            recipient = User.objects.filter(username=username).first()
            if order is None or recipient is None:
                self.stdout.write(
                    self.style.WARNING(
                        f"  Skipping notification for {username}: "
                        f"{order_number} not found."
                    )
                )
                continue
            payment = order.payments.first()
            amount = (
                f"{payment.amount:,.0f}" if payment else "0"
            )
            verb = template.format(n=order_number, amount=amount)
            created_count += notify(
                [recipient], verb, link=f"/orders/{order.pk}/"
            )

        self.stdout.write(
            f"  {Notification.objects.count()} notifications "
            f"({created_count} newly created)."
        )

    # ------------------------------------------------------------------
    def _seed_feedback(self):
        """Demo reviews on the completed order + one resolved dispute.

        Idempotent: reviews key on (order, author), the dispute keys on
        (order, raiser, category) and is only resolved while still open.
        """
        from cooperatives.models import CooperativeOfficer
        from disputes.models import Dispute
        from reviews.models import Review

        reviews_created = 0

        # --- Two-sided reviews on the completed Matooke order ---
        completed = Order.objects.filter(
            order_number="DEMO-ORD-003",
            status=Order.Status.COMPLETED,
        ).select_related("listing__farmer__user", "buyer").first()
        if completed is not None:
            specs = [
                (
                    completed.buyer,
                    5,
                    "Grade A matooke arrived fresh and on time. The "
                    "chain-of-custody log matched the delivery — a "
                    "smooth, transparent trade.",
                ),
                (
                    completed.listing.farmer.user,
                    5,
                    "Buyer confirmed receipt the same day and the full "
                    "agreed amount cleared without deductions. A "
                    "pleasure to work with.",
                ),
            ]
            for author, rating, comment in specs:
                _, created = Review.objects.get_or_create(
                    order=completed,
                    author=author,
                    defaults={"rating": rating, "comment": comment},
                )
                reviews_created += int(created)

        # --- One resolved dispute on the accepted Maize order ---
        accepted = Order.objects.filter(
            order_number="DEMO-ORD-001"
        ).select_related("listing", "buyer").first()
        disputes_created = 0
        if accepted is not None:
            dispute, created = Dispute.objects.get_or_create(
                order=accepted,
                raised_by=accepted.buyer,
                category=Dispute.Category.QUANTITY,
                defaults={
                    "description": (
                        "The dispatch note shows 95 kg against the "
                        "100 kg ordered. Please confirm the weight "
                        "before I accept the delivery."
                    ),
                },
            )
            disputes_created = int(created)
            if dispute.status == Dispute.Status.OPEN:
                assignment = (
                    CooperativeOfficer.objects.filter(
                        cooperative=accepted.listing.cooperative
                    )
                    .select_related("user")
                    .first()
                )
                resolver = (
                    assignment.user
                    if assignment is not None
                    else accepted.buyer
                )
                dispute.resolve(
                    resolver,
                    "Cooperative re-weighed at the weighbridge: 100 kg "
                    "confirmed and the dispatch note corrected. The "
                    "buyer will confirm the weight on receipt.",
                )

        self.stdout.write(
            f"  {Review.objects.count()} reviews "
            f"({reviews_created} newly created), "
            f"{Dispute.objects.count()} disputes "
            f"({disputes_created} newly created)."
        )

    # ------------------------------------------------------------------
    def _seed_price_records(self):
        """14 months of fictional price history + demo forecasts."""
        import random

        from market_intel.forecasting import generate_forecasts

        officer_by_district = {
            district: username
            for username, _, _, district in self.OFFICERS
        }
        today = timezone.localdate()
        this_month = today.replace(day=1)

        def load(commodity_name, district, base, step, qty_base, months):
            commodity = Commodity.objects.get(name=commodity_name)
            username = officer_by_district.get(district)
            recorder = (
                User.objects.filter(username=username).first()
                if username
                else None
            )
            # Deterministic noise so re-runs produce identical data.
            rng = random.Random(f"ftug-demo-{commodity_name}-{district}")
            created = 0
            for i in range(1, months + 1):
                month_start = (this_month - timedelta(days=32 * i)).replace(
                    day=1
                )
                recorded_on = month_start.replace(day=5 + rng.randrange(0, 18))
                # Gentle upward trend from oldest to newest, +/-5% noise.
                trend = step * (months - i)
                noise = rng.randrange(-base // 20, base // 20 + 1)
                price = max(1, base + trend + noise)
                qty = qty_base + rng.randrange(
                    -qty_base // 4, qty_base // 4 + 1
                )
                _, was_created = PriceRecord.objects.get_or_create(
                    commodity=commodity,
                    district=district,
                    recorded_on=recorded_on,
                    defaults={
                        "unit": commodity.default_unit,
                        "price_per_unit": Decimal(price),
                        "quantity_offered": Decimal(qty),
                        "market": f"{district} demo market",
                        "notes": "Fictional demo observation for testing.",
                        "recorded_by": recorder,
                    },
                )
                if was_created:
                    created += 1
            return created

        new_records = 0
        for series in self.PRICE_SERIES:
            new_records += load(*series, months=14)
        for series in self.SHORT_PRICE_SERIES:
            commodity, district, base, step, qty, months = series
            new_records += load(commodity, district, base, step, qty, months)

        self.stdout.write(
            f"  {PriceRecord.objects.count()} price records "
            f"({new_records} newly created)."
        )

        result = generate_forecasts()
        self.stdout.write(
            f"  {result['created']} forecast(s) for "
            f"{result['target_month']:%m/%Y}; "
            f"{len(result['insufficient'])} pair(s) skipped "
            f"(under {result['min_records']} records)."
        )
