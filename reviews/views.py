"""Review views: leave a review on your own completed order.

Permission rules (server-side, never by hiding buttons alone):

* Non-participants of the order → 404 (orders are not enumerable).
* Participants → may review only when the order is COMPLETED and only
  once; any other attempt → 403.
* GET on the create URL just returns to the order (POST only).
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render

from notifications.services import notify
from orders.models import Order
from orders.views import _detail_context, _fetch_order_for

from .forms import ReviewForm


@login_required
def review_create(request, pk):
    """Leave one review of the other side of a completed order."""
    order = _fetch_order_for(request.user, pk)  # 404 for strangers

    if request.method != "POST":
        return redirect("orders:detail", pk=order.pk)

    if order.status != Order.Status.COMPLETED:
        raise PermissionDenied(
            "Reviews can only be left once the order is completed."
        )
    if order.reviews.filter(author=request.user).exists():
        raise PermissionDenied("You have already reviewed this order.")

    form = ReviewForm(request.POST)
    if form.is_valid():
        review = form.save(commit=False)
        review.order = order
        review.author = request.user
        review.save()  # resolves the recipient (opposite side)
        notify(
            [review.recipient],
            f"New {review.rating}-star review on order "
            f"{order.order_number}: “{review.comment[:60]}”",
            actor=request.user,
            link=f"/orders/{order.pk}/",
        )
        messages.success(
            request,
            "Thank you — your review is now public on this trade.",
        )
        return redirect("orders:detail", pk=order.pk)

    messages.error(request, "Please correct the errors in your review.")
    return render(
        request,
        "orders/order_detail.html",
        _detail_context(request, order, review_form=form),
    )
