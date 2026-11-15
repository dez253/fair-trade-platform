"""Brute-force protection for the login form.

A database-backed counter (no cache or external service needed):

* Every login attempt is recorded with the identifier that was typed
  and the client IP (``REMOTE_ADDR`` — deliberately *not*
  ``X-Forwarded-For``, which a direct client could forge).
* After ``FAILURE_LIMIT`` failed attempts for the same identifier and
  IP inside ``WINDOW``, further attempts are rejected for ``WINDOW``
  minutes with HTTP 429 — before any password check runs.
* A successful login clears that pair's failure history, so a user who
  mistyped a few times is never punished after they get in.

Attempts older than ``RETENTION`` are pruned as they arrive, so the
table stays small.
"""
import math
from datetime import timedelta

from django.utils import timezone

from .models import LoginAttempt

FAILURE_LIMIT = 5
WINDOW = timedelta(minutes=15)
RETENTION = timedelta(days=30)


def client_ip(request):
    """Client address for throttling (spoof-resistant plain peer IP)."""
    return (request.META.get("REMOTE_ADDR") or "0.0.0.0")[:39]


def normalize_identifier(raw):
    """Lower-case, trimmed identifier (username or email as typed)."""
    return (raw or "").strip().lower()[:254]


def _recent_failures(identifier, ip_address):
    return LoginAttempt.objects.filter(
        identifier=identifier,
        ip_address=ip_address,
        successful=False,
        created_at__gte=timezone.now() - WINDOW,
    ).order_by("created_at")


def lockout_remaining(request, identifier):
    """Seconds left of a lockout, or 0 when attempts are allowed."""
    failures = list(_recent_failures(identifier, client_ip(request)))
    if len(failures) < FAILURE_LIMIT:
        return 0
    locked_until = failures[FAILURE_LIMIT - 1].created_at + WINDOW
    remaining = (locked_until - timezone.now()).total_seconds()
    return max(0, int(math.ceil(remaining)))


def record_attempt(request, identifier, successful):
    """Store one attempt; clear failures for this pair on success."""
    ip_address = client_ip(request)
    LoginAttempt.objects.filter(
        created_at__lt=timezone.now() - RETENTION
    ).delete()
    if successful:
        LoginAttempt.objects.filter(
            identifier=identifier,
            ip_address=ip_address,
            successful=False,
        ).delete()
    LoginAttempt.objects.create(
        identifier=identifier,
        ip_address=ip_address,
        successful=successful,
    )
