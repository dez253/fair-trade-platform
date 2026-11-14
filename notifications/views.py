"""Notification views: private inbox, mark-as-read (POST only)."""
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from .models import Notification


@login_required
def notification_list(request):
    """The current user's notifications (never anyone else's)."""
    qs = Notification.objects.filter(recipient=request.user).select_related(
        "actor"
    )
    show = request.GET.get("show", "all")
    if show == "unread":
        qs = qs.filter(is_read=False)

    page_obj = Paginator(qs, 20).get_page(request.GET.get("page"))
    unread = Notification.objects.filter(
        recipient=request.user, is_read=False
    ).count()

    return render(
        request,
        "notifications/list.html",
        {
            "page_obj": page_obj,
            "unread_count": unread,
            "show": show if show in ("all", "unread") else "all",
        },
    )


@login_required
def notification_read(request, pk):
    """Mark one of *your* notifications as read (POST only)."""
    if request.method != "POST":
        return redirect("notifications:list")
    notification = get_object_or_404(
        Notification, pk=pk, recipient=request.user
    )
    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=["is_read"])
    if notification.link:
        return redirect(notification.link)
    return redirect("notifications:list")


@login_required
def notification_read_all(request):
    """Mark every unread notification of the current user as read."""
    if request.method != "POST":
        return redirect("notifications:list")
    Notification.objects.filter(
        recipient=request.user, is_read=False
    ).update(is_read=True)
    return redirect("notifications:list")
