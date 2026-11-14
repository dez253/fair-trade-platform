"""Forms for traceability batches and chain-of-custody events."""
from django import forms

from config.form_utils import bootstrapize
from farmers.models import Farmer

from .models import TraceBatch, TraceEvent


def allowed_farmers(user):
    """Farmers this user may record batches for (server-side rule)."""
    if user is None:
        return Farmer.objects.none()
    if user.is_superuser or user.role == user.Role.ADMIN:
        return Farmer.objects.all()
    if user.role == user.Role.OFFICER:
        coop_ids = list(
            user.officer_assignments.values_list("cooperative_id", flat=True)
        )
        return Farmer.objects.filter(
            memberships__cooperative_id__in=coop_ids,
            memberships__status="ACTIVE",
        ).distinct()
    if user.role == user.Role.FARMER:
        farmer = Farmer.objects.filter(user=user).first()
        return (
            Farmer.objects.filter(pk=farmer.pk)
            if farmer
            else Farmer.objects.none()
        )
    return Farmer.objects.none()


class TraceBatchForm(forms.ModelForm):
    """Create or edit a traceability batch.

    Which farmers/listings/orders may be chosen is decided by the
    *querysets* the view passes in — the server never trusts a posted
    primary key that the user was not allowed to pick.
    """

    class Meta:
        model = TraceBatch
        fields = (
            "farmer",
            "commodity",
            "quantity",
            "harvest_date",
            "quality_grade",
            "listing",
            "order",
            "notes",
        )
        widgets = {
            "harvest_date": forms.DateInput(
                attrs={"type": "date", "placeholder": "dd/mm/yyyy"}
            ),
            "quantity": forms.NumberInput(
                attrs={"min": "0.01", "step": "0.01", "placeholder": "Quantity"}
            ),
            "notes": forms.Textarea(
                attrs={
                    "rows": 2,
                    "placeholder": (
                        "Drying, storage or transport notes (optional)"
                    ),
                }
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        bootstrapize(self)
        self.fields["farmer"].widget.attrs["class"] = "form-select"
        self.fields["commodity"].widget.attrs["class"] = "form-select"
        self.fields["quality_grade"].widget.attrs["class"] = "form-select"
        self.fields["listing"].widget.attrs["class"] = "form-select"
        self.fields["order"].widget.attrs["class"] = "form-select"
        self.fields["quantity"].widget.attrs.update(
            {"class": "form-control", "min": "0.01", "step": "0.01"}
        )
        self.fields["harvest_date"].widget.attrs.update(
            {"class": "form-control", "type": "date"}
        )
        self.fields["notes"].widget.attrs["class"] = "form-control"

        # Server-side scope: which farmers, listings and orders this
        # user may ever link. A posted primary key outside these
        # querysets fails form validation — the UI is never trusted.
        farmers = allowed_farmers(user)
        self.fields["farmer"].queryset = farmers
        if user is not None and user.role == user.Role.FARMER and not user.is_superuser:
            farmer = farmers.first()
            if farmer is not None:
                self.fields["farmer"].initial = farmer

        from marketplace.models import ProduceListing
        from orders.models import Order

        self.fields["listing"].queryset = ProduceListing.objects.filter(
            farmer__in=farmers, status=ProduceListing.Status.APPROVED
        ).select_related("commodity", "unit", "farmer__user")
        self.fields["order"].queryset = Order.objects.filter(
            listing__farmer__in=farmers,
            status__in=(Order.Status.ACCEPTED, Order.Status.COMPLETED),
        ).select_related("listing__commodity", "buyer")

        self.fields["farmer"].empty_label = "Select a farmer"
        self.fields["listing"].empty_label = "Not linked to a listing"
        self.fields["order"].empty_label = "Not linked to an order"

    def clean_quantity(self):
        quantity = self.cleaned_data.get("quantity")
        if quantity is not None and quantity <= 0:
            raise forms.ValidationError(
                "Quantity must be greater than zero."
            )
        return quantity

    def clean_harvest_date(self):
        harvest_date = self.cleaned_data.get("harvest_date")
        from django.utils import timezone

        if harvest_date and harvest_date > timezone.localdate():
            raise forms.ValidationError(
                "Harvest date cannot be in the future."
            )
        return harvest_date

    def clean(self):
        cleaned = super().clean()
        order = cleaned.get("order")
        listing = cleaned.get("listing")
        commodity = cleaned.get("commodity")

        if order is not None:
            if order.status not in (
                order.Status.ACCEPTED,
                order.Status.COMPLETED,
            ):
                self.add_error(
                    "order",
                    "Only accepted or completed orders can be linked "
                    "to a batch.",
                )
            elif listing is not None and listing.pk != order.listing_id:
                self.add_error(
                    "listing", "Listing does not match the linked order."
                )
            elif commodity is not None and commodity.pk != order.listing.commodity_id:
                self.add_error(
                    "commodity",
                    "Commodity does not match the linked order's listing.",
                )
        return cleaned


class TraceEventForm(forms.ModelForm):
    """Append one chain-of-custody event to a batch."""

    class Meta:
        model = TraceEvent
        fields = ("event_type", "occurred_at", "location", "description")
        widgets = {
            "occurred_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
            "location": forms.TextInput(
                attrs={"placeholder": "e.g. Kajjansi, Mukono"}
            ),
            "description": forms.Textarea(
                attrs={
                    "rows": 2,
                    "placeholder": "What happened? (optional detail)",
                }
            ),
        }

    def __init__(self, *args, batch=None, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.batch = batch
        self.user = user
        bootstrapize(self)
        self.fields["event_type"].widget.attrs["class"] = "form-select"
        self.fields["occurred_at"].widget.attrs.update(
            {"class": "form-control", "type": "datetime-local"}
        )
        self.fields["location"].widget.attrs["class"] = "form-control"
        self.fields["description"].widget.attrs["class"] = "form-control"
        # The harvest itself is recorded automatically at creation —
        # participants append the *later* steps of the journey.
        self.fields["event_type"].choices = [
            (value, label)
            for value, label in TraceEvent.Type.choices
            if value != TraceEvent.Type.HARVESTED
        ]
        if not self.is_bound:
            from django.utils import timezone

            self.fields["occurred_at"].initial = timezone.localtime()

    def clean_occurred_at(self):
        occurred_at = self.cleaned_data.get("occurred_at")
        from django.utils import timezone

        if occurred_at and occurred_at > timezone.now():
            raise forms.ValidationError(
                "An event cannot occur in the future."
            )
        if (
            occurred_at
            and self.batch is not None
            and occurred_at.date() < self.batch.harvest_date
        ):
            raise forms.ValidationError(
                "An event cannot be dated before the harvest date "
                f"({self.batch.harvest_date.strftime('%d/%m/%Y')})."
            )
        return occurred_at
