"""In-app notifications (Module 15).

Every important trade transition (order placed, accepted, payment
confirmed, delivery dispatched, ...) leaves a ``Notification`` row for
the affected parties. Notifications are private: users only ever see
their own, and the unread badge in the navbar comes from a context
processor (server-side count, never trusted from the client).

Rows are created through ``notify()`` which is idempotent per
(recipient, verb, link) so re-running seeds or retrying a request
never duplicates an event.
"""
from django.conf import settings
from django.db import models


class Notification(models.Model):
    """One private message for one user."""

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notifications_acted",
        help_text="User who caused the event (if any).",
    )
    verb = models.CharField(
        max_length=255,
        help_text="What happened, e.g. 'Order FT-261114-A3F9C2 accepted'.",
    )
    link = models.CharField(
        max_length=255,
        blank=True,
        help_text="Relative URL to open when the notification is used.",
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "is_read", "-created_at"]),
        ]

    def __str__(self):
        state = "read" if self.is_read else "unread"
        return f"{self.recipient.username}: {self.verb} ({state})"
