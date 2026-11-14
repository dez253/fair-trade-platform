"""Helpers that create notifications for trade events.

``notify()`` is deliberately idempotent: the same (recipient, verb,
link) tuple is only ever stored once, so seeds and retried requests
cannot flood a user with duplicates.
"""
from .models import Notification


def notify(recipients, verb, actor=None, link=""):
    """Create one notification per recipient (skipping the actor).

    ``recipients`` is an iterable of user instances or primary keys.
    Returns the number of rows that already existed or were created.
    """
    user_ids = set()
    for item in recipients:
        user_ids.add(item if isinstance(item, int) else item.pk)
    if actor is not None:
        user_ids.discard(actor.pk)

    created = 0
    for user_id in user_ids:
        _, was_created = Notification.objects.get_or_create(
            recipient_id=user_id,
            verb=verb,
            link=link,
            defaults={"actor": actor},
        )
        if was_created:
            created += 1
    return created


def seller_side_users(listing):
    """Farmer + cooperative officers who may act on a listing."""
    users = [listing.farmer.user]
    if listing.cooperative_id:
        users.extend(
            assignment.user
            for assignment in listing.cooperative.officer_assignments
            .select_related("user")
        )
    return users
