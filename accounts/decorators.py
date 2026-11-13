"""Server-side role access control.

These decorators enforce permissions on the server. Hiding links in
templates is never enough — every protected view must be wrapped.
"""
from functools import wraps

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


def role_required(*allowed_roles):
    """Allow access only to users whose role is in ``allowed_roles``.

    * Unauthenticated users are redirected to the login page.
    * Superusers always pass (staff convenience).
    * Wrong-role users receive HTTP 403 (PermissionDenied).
    """

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect(settings.LOGIN_URL)
            if request.user.is_superuser or request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            raise PermissionDenied

        return wrapper

    return decorator
