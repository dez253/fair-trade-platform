"""Forms for Modules 2-4: farmer profiles, cooperatives, commodities,
produce listings and marketplace search."""
from django import forms

from commodities.models import Commodity, Unit
from config.form_utils import bootstrapize
from cooperatives.models import Cooperative, CooperativeMembership
from farmers.models import Farmer
from marketplace.models import ProduceListing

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
        from farmers.models import UGANDA_DISTRICTS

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
