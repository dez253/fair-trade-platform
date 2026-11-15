"""Forms for leaving an order review."""
from django import forms
from django.core.exceptions import ValidationError

from orders.models import Order

from .models import Review

RATING_CHOICES = [(n, f"{n} star{'s' if n != 1 else ''}") for n in range(1, 6)]


class ReviewForm(forms.ModelForm):
    """Rating + comment; eligibility is enforced in the view as well."""

    rating = forms.TypedChoiceField(
        choices=RATING_CHOICES,
        coerce=int,
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Your rating",
    )

    class Meta:
        model = Review
        fields = ("rating", "comment")
        widgets = {
            "comment": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": (
                        "How was the produce quality, communication "
                        "and payment?"
                    ),
                }
            ),
        }

    def clean_comment(self):
        comment = (self.cleaned_data.get("comment") or "").strip()
        if len(comment) < 5:
            raise ValidationError(
                "Please write at least a short sentence about this trade."
            )
        return comment
