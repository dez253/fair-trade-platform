"""Commodity management views (Module 3): admin CRUD + public list."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import role_required

from marketplace.forms import CommodityForm

from .models import Commodity


def commodity_list(request):
    """Public list of active commodities (what can be traded)."""
    commodities = Commodity.objects.filter(is_active=True).select_related(
        "default_unit"
    )
    return render(request, "commodities/list.html", {"commodities": commodities})


@login_required
@role_required("ADMIN")
def commodity_manage(request):
    """Admin: list all commodities including inactive ones."""
    commodities = Commodity.objects.select_related("default_unit")
    return render(
        request, "commodities/manage.html", {"commodities": commodities}
    )


@login_required
@role_required("ADMIN")
def commodity_create(request):
    """Admin: add a commodity."""
    if request.method == "POST":
        form = CommodityForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Commodity added.")
            return redirect("commodities:manage")
    else:
        form = CommodityForm()
    return render(
        request, "commodities/form.html", {"form": form, "creating": True}
    )


@login_required
@role_required("ADMIN")
def commodity_edit(request, pk):
    """Admin: edit a commodity."""
    commodity = get_object_or_404(Commodity, pk=pk)
    if request.method == "POST":
        form = CommodityForm(request.POST, instance=commodity)
        if form.is_valid():
            form.save()
            messages.success(request, "Commodity updated.")
            return redirect("commodities:manage")
    else:
        form = CommodityForm(instance=commodity)
    return render(
        request,
        "commodities/form.html",
        {"form": form, "creating": False, "commodity": commodity},
    )


@login_required
@role_required("ADMIN")
def commodity_toggle(request, pk):
    """Admin: activate/deactivate a commodity (POST only).

    Deactivation is used instead of deletion so that historical
    listings keep their foreign-key integrity.
    """
    if request.method != "POST":
        return redirect("commodities:manage")
    commodity = get_object_or_404(Commodity, pk=pk)
    commodity.is_active = not commodity.is_active
    commodity.save(update_fields=["is_active", "updated_at"])
    state = "activated" if commodity.is_active else "deactivated"
    messages.success(request, f"{commodity.name} {state}.")
    return redirect("commodities:manage")
