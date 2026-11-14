"""Forms for Modules 2-4, 5-7 and 8-10: farmer profiles, cooperatives,
commodities, produce listings, marketplace search, price records,
orders and payments."""
from django import forms

from commodities.models import Commodity, Unit
from config.form_utils import bootstrapize
from cooperatives.models import Cooperative, CooperativeMembership
from farmers.models import Farmer, UGANDA_DISTRICTS
from market_intel.models import PriceRecord
from marketplace.models import ProduceListing
from orders.models import Order, Payment

MAX_IMAGE_MB = 5


class FarmerProfileForm(forms.ModelForm):
    """Create or edit a farmer profile."""

    class Meta:
        model = Farmer
        fields = (
            "district",
            "sub_county",
            "parish",
            "land_size_acres",
            "primary_commodities",
        )
        widgets = {
            "sub_county": forms.TextInput(attrs={"placeholder": "e.g. Kajjansi"}),
            "parish": forms.TextInput(attrs={"placeholder": "e.g. Mukono"}),
            "primary_commodities": forms.SelectMultiple(
                attrs={"size": 6, "class": "form-select"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        bootstrapize(self)
        self.fields["primary_commodities"].queryset = Commodity.objects.filter(
            is_active=True
        )
        self.fields["land_size_acres"].widget.attrs["step"] = "0.01"
        self.fields["land_size_acres"].widget.attrs["min"] = "0"

    def clean_land_size_acres(self):
        value = self.cleaned_data.get("land_size_acres")
        if value is not None and value < 0:
            raise forms.ValidationError("Land size cannot be negative.")
        return value


class CooperativeForm(forms.ModelForm):
    """Create or edit a cooperative record (admin / officer)."""

    class Meta:
        model = Cooperative
        fields = (
            "name",
            "registration_number",
            "district",
            "sub_county",
            "phone",
            "email",
            "description",
            "is_active",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "phone": forms.TextInput(attrs={"placeholder": "+256771234567"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        bootstrapize(self)


class JoinCooperativeForm(forms.Form):
    """A farmer requests to join a cooperative."""

    cooperative = forms.ModelChoiceField(
        queryset=Cooperative.objects.filter(is_active=True),
        empty_label="Choose a cooperative...",
    )
    message = forms.CharField(
        required=False,
        max_length=255,
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Why do you want to join? (optional)"}),
    )

    def __init__(self, *args, farmer=None, **kwargs):
        super().__init__(*args, **kwargs)
        bootstrapize(self)
        self.farmer = farmer
        if farmer is not None:
            excluded = CooperativeMembership.objects.filter(
                farmer=farmer,
                status__in=[
                    CooperativeMembership.Status.PENDING,
                    CooperativeMembership.Status.ACTIVE,
                ],
            ).values_list("cooperative_id", flat=True)
            self.fields["cooperative"].queryset = (
                Cooperative.objects.filter(is_active=True).exclude(id__in=excluded)
            )

    def clean_cooperative(self):
        coop = self.cleaned_data["cooperative"]
        if self.farmer and CooperativeMembership.objects.filter(
            farmer=self.farmer,
            cooperative=coop,
            status__in=[
                CooperativeMembership.Status.PENDING,
                CooperativeMembership.Status.ACTIVE,
            ],
        ).exists():
            raise forms.ValidationError(
                "You already have a request or membership with this cooperative."
            )
        return coop


class CommodityForm(forms.ModelForm):
    """Add or edit a commodity (admin/officer)."""

    class Meta:
        model = Commodity
        fields = ("name", "category", "default_unit", "description", "is_active")
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        bootstrapize(self)
        self.fields["default_unit"].queryset = Unit.objects.all()


class ProduceListingForm(forms.ModelForm):
    """Create or edit a produce listing."""

    class Meta:
        model = ProduceListing
        fields = (
            "commodity",
            "unit",
            "quantity_available",
            "price_per_unit",
            "quality_grade",
            "harvest_date",
            "available_until",
            "description",
            "image",
        )
        widgets = {
            "harvest_date": forms.DateInput(
                attrs={"type": "date", "class": "form-control"}
            ),
            "available_until": forms.DateInput(
                attrs={"type": "date", "class": "form-control"}
            ),
            "description": forms.Textarea(
                attrs={"rows": 4, "placeholder": "Condition, variety, location details..."}
            ),
            "image": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        bootstrapize(self)
        self.fields["commodity"].queryset = Commodity.objects.filter(is_active=True)
        # Date widgets: bootstrapize may have overridden the date class.
        for name in ("harvest_date", "available_until"):
            self.fields[name].widget.attrs["class"] = "form-control"
            self.fields[name].widget.attrs["type"] = "date"
        self.fields["quantity_available"].widget.attrs["step"] = "0.01"
        self.fields["quantity_available"].widget.attrs["min"] = "0.01"
        self.fields["price_per_unit"].widget.attrs["min"] = "1"
        self.fields["price_per_unit"].widget.attrs["step"] = "1"
        # Sensible defaults for a new listing.
        if not self.is_bound and not self.instance.pk:
            from datetime import date, timedelta

            today = date.today()
            self.initial.setdefault("harvest_date", today)
            self.initial.setdefault("available_until", today + timedelta(days=30))

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if image and hasattr(image, "size") and image.size > MAX_IMAGE_MB * 1024 * 1024:
            raise forms.ValidationError(
                f"Image must be smaller than {MAX_IMAGE_MB} MB."
            )
        return image


class ListingSearchForm(forms.Form):
    """Public marketplace search and filter."""

    q = forms.CharField(
        required=False,
        label="Search",
        widget=forms.TextInput(
            attrs={"placeholder": "Search commodity or description...", "class": "form-control"}
        ),
    )
    commodity = forms.ModelChoiceField(
        required=False,
        queryset=Commodity.objects.filter(is_active=True),
        empty_label="All commodities",
    )
    district = forms.ChoiceField(
        required=False,
        choices=[("", "All districts")],
    )
    grade = forms.ChoiceField(
        required=False,
        choices=[("", "Any grade")],
    )
    price_min = forms.DecimalField(
        required=False,
        min_value=0,
        label="Min price (UGX)",
        widget=forms.NumberInput(attrs={"placeholder": "0", "class": "form-control"}),
    )
    price_max = forms.DecimalField(
        required=False,
        min_value=0,
        label="Max price (UGX)",
        widget=forms.NumberInput(attrs={"placeholder": "Any", "class": "form-control"}),
    )
    sort = forms.ChoiceField(
        required=False,
        choices=[
            ("newest", "Newest first"),
            ("price_asc", "Price: low to high"),
            ("price_desc", "Price: high to low"),
            ("qty_desc", "Quantity: high to low"),
        ],
        initial="newest",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from marketplace.models import ProduceListing

        self.fields["district"].choices = [("", "All districts")] + [
            (d, d) for d in UGANDA_DISTRICTS
        ]
        self.fields["grade"].choices = [("", "Any grade")] + list(
            ProduceListing.Grade.choices
        )
        bootstrapize(self)
        # Restore select classes after bootstrapize.
        for name in ("commodity", "district", "grade", "sort"):
            self.fields[name].widget.attrs["class"] = "form-select"


# ---------------------------------------------------------------------
# Module 5: price records (market intelligence)
# ---------------------------------------------------------------------

class PriceRecordForm(forms.ModelForm):
    """Officer/admin form to record an observed market price."""

    class Meta:
        model = PriceRecord
        fields = (
            "commodity",
            "district",
            "market",
            "unit",
            "price_per_unit",
            "quantity_offered",
            "recorded_on",
            "notes",
        )
        widgets = {
            "recorded_on": forms.DateInput(
                attrs={"type": "date", "class": "form-control"}
            ),
            "market": forms.TextInput(
                attrs={"placeholder": "e.g. Kajjansi market (optional)"}
            ),
            "notes": forms.Textarea(
                attrs={
                    "rows": 2,
                    "placeholder": "Quality, variety, wholesale/retail... (optional)",
                }
            ),
            "price_per_unit": forms.NumberInput(
                attrs={"min": "1", "step": "1", "placeholder": "UGX per unit"}
            ),
            "quantity_offered": forms.NumberInput(
                attrs={"min": "0", "step": "0.01", "placeholder": "Optional"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        bootstrapize(self)
        self.fields["commodity"].queryset = Commodity.objects.filter(is_active=True)
        for name in ("commodity", "district", "unit"):
            self.fields[name].widget.attrs["class"] = "form-select"
        for name in ("recorded_on",):
            self.fields[name].widget.attrs["class"] = "form-control"
            self.fields[name].widget.attrs["type"] = "date"
        if not self.is_bound and not self.instance.pk:
            from django.utils import timezone

            self.initial.setdefault("recorded_on", timezone.localdate())

    def clean_price_per_unit(self):
        value = self.cleaned_data.get("price_per_unit")
        if value is not None and value <= 0:
            raise forms.ValidationError("Price must be greater than zero.")
        return value

    def clean_quantity_offered(self):
        value = self.cleaned_data.get("quantity_offered")
        if value is not None and value < 0:
            raise forms.ValidationError("Quantity cannot be negative.")
        return value

    def clean_recorded_on(self):
        from django.utils import timezone

        value = self.cleaned_data.get("recorded_on")
        if value and value > timezone.localdate():
            raise forms.ValidationError(
                "Price records cannot be dated in the future."
            )
        return value


class PriceFilterForm(forms.Form):
    """Public filtering of the price-record history."""

    commodity = forms.ModelChoiceField(
        required=False,
        queryset=Commodity.objects.filter(is_active=True),
        empty_label="All commodities",
    )
    district = forms.ChoiceField(
        required=False,
        choices=[("", "All districts")],
    )
    since = forms.DateField(
        required=False,
        label="From",
        widget=forms.DateInput(
            attrs={"type": "date", "class": "form-control"}
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["district"].choices = [("", "All districts")] + [
            (d, d) for d in UGANDA_DISTRICTS
        ]
        bootstrapize(self)
        for name in ("commodity", "district"):
            self.fields[name].widget.attrs["class"] = "form-select"
        self.fields["since"].widget.attrs["class"] = "form-control"
        self.fields["since"].widget.attrs["type"] = "date"


# ---------------------------------------------------------------------
# Modules 8-9: orders and payments
# ---------------------------------------------------------------------

class OrderForm(forms.ModelForm):
    """Buyer's order form — quantity is validated against live stock."""

    class Meta:
        model = Order
        fields = ("quantity", "notes")
        widgets = {
            "quantity": forms.NumberInput(
                attrs={
                    "min": "0.01",
                    "step": "0.01",
                    "placeholder": "Quantity to order",
                }
            ),
            "notes": forms.Textarea(
                attrs={
                    "rows": 2,
                    "placeholder": (
                        "Message for the seller — delivery date, "
                        "collection arrangements... (optional)"
                    ),
                }
            ),
        }

    def __init__(self, *args, listing=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.listing = listing
        bootstrapize(self)
        self.fields["quantity"].widget.attrs.update(
            {"class": "form-control", "min": "0.01", "step": "0.01"}
        )

    def clean_quantity(self):
        quantity = self.cleaned_data.get("quantity")
        if quantity is None:
            return quantity
        if quantity <= 0:
            raise forms.ValidationError(
                "Quantity must be greater than zero."
            )
        if self.listing is not None:
            if not self.listing.is_publicly_visible:
                raise forms.ValidationError(
                    "This listing is no longer available."
                )
            available = self.listing.quantity_available
            if quantity > available:
                shown = format(available.normalize(), "f")
                raise forms.ValidationError(
                    f"Only {shown} {self.listing.unit.symbol} are "
                    "available on this listing."
                )
        return quantity


class PaymentForm(forms.ModelForm):
    """Buyer's payment attempt — never above the outstanding balance."""

    class Meta:
        model = Payment
        fields = ("amount", "method", "reference")
        widgets = {
            "amount": forms.NumberInput(
                attrs={
                    "min": "1",
                    "step": "1",
                    "placeholder": "UGX paid",
                }
            ),
            "reference": forms.TextInput(
                attrs={
                    "placeholder": (
                        "Transaction ID / receipt number (optional)"
                    ),
                }
            ),
        }

    def __init__(self, *args, order=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.order = order
        bootstrapize(self)
        self.fields["amount"].widget.attrs.update(
            {"class": "form-control", "min": "1", "step": "1"}
        )
        self.fields["method"].widget.attrs["class"] = "form-select"

    def clean_amount(self):
        amount = self.cleaned_data.get("amount")
        if amount is None:
            return amount
        if amount <= 0:
            raise forms.ValidationError("Amount must be greater than zero.")
        if self.order is not None:
            balance = self.order.balance_due
            if amount > balance:
                raise forms.ValidationError(
                    f"Amount exceeds the outstanding balance of "
                    f"{balance:,.0f} UGX."
                )
        return amount
