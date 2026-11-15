"""Farmer profile views (Module 2)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from accounts.decorators import role_required
from marketplace.forms import FarmerProfileForm

from .models import Farmer


@login_required
@role_required("FARMER")
def profile(request):
    """Create or edit the current farmer's profile."""
    farmer, _created = Farmer.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = FarmerProfileForm(request.POST, instance=farmer)
        if form.is_valid():
            form.save()
            messages.success(request, "Your farmer profile has been updated.")
            return redirect("farmers:profile")
    else:
        form = FarmerProfileForm(instance=farmer)

    memberships = farmer.memberships.select_related("cooperative", "decided_by")
    from reviews.services import farmer_rating

    rating_avg, rating_count = farmer_rating(farmer)
    return render(
        request,
        "farmers/profile.html",
        {
            "form": form,
            "farmer": farmer,
            "memberships": memberships,
            "rating_avg": rating_avg,
            "rating_count": rating_count,
        },
    )
