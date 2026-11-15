"""Forms for raising and resolving disputes."""
from django import forms

from .models import Dispute


class DisputeForm(forms.ModelForm):
    """A participant raises a dispute about an order."""

    class Meta:
        model = Dispute
        fields = ("category", "description")
        widgets = {
            "description": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": (
                        "Describe the problem: what was ordered, what "
                        "arrived, dates and amounts in UGX."
                    ),
                }
            ),
        }

    def clean_description(self):
        description = (
            self.cleaned_data.get("description") or ""
        ).strip()
        if len(description) < 10:
            raise forms.ValidationError(
                "Please describe the problem in a little more detail."
            )
        return description


class DisputeResolutionForm(forms.Form):
    """Officer/admin decision on an open dispute."""

    resolution = forms.CharField(
        widget=forms.Textarea(
            attrs={
                "rows": 3,
                "placeholder": (
                    "Decision: what happens next (refund, replacement, "
                    "no action, ...)."
                ),
            }
        ),
        min_length=5,
        help_text="At least a short sentence — both parties see this.",
    )

    def clean_resolution(self):
        return (self.cleaned_data.get("resolution") or "").strip()
