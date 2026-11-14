"""Navbar badge: unread notification count for the logged-in user.

Computed on the server for every page render — the client never sends
its own count.
"""


def unread_notifications(request):
    context = {}
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        from .models import Notification

        context["unread_count"] = Notification.objects.filter(
            recipient=user, is_read=False
        ).count()
    return context
