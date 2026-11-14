"""Traceability views (Modules 11-12): batch records, chain-of-custody
events, QR codes and the public trace page.

Server-side permission rules (never enforced by hiding buttons alone):

* List batches        — FARMER (own), OFFICER (own cooperative's
                        farmers), ADMIN (all), BUYER (batches fulfilling
                        their orders).
* Create / edit batch — FARMER (own profile), OFFICER (cooperative
                        farmers), ADMIN.
* Record an event     — same as create (the growing side).
* Public trace page   — anyone holding the unguessable trace token;
                        no login, no enumeration (404 on bad tokens).
Non-participants receive 404 on detail pages; participants attempting
a forbidden action receive 403.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import role_required
from accounts.models import User
from farmers.models import Farmer

from .models import TraceBatch, TraceEvent


# ------------------------------------------------------------------
# Shared permission helpers
# ------------------------------------------------------------------
def _farmer_for(user):
    """The user's farmer profile, or None."""
    return Farmer.objects.filter(user=user).first()


def _officer_coop_ids(user):
    return list(user.officer_assignments.values_list("cooperative_id", flat=True))


def _is_admin(user):
    return user.is_superuser or user.role == User.Role.ADMIN


def _can_view(user, batch):
    """Who may open a batch detail page."""
    if not user.is_authenticated:
        return False
    if _is_admin(user):
        return True
    if batch.farmer.user_id == user.id:
        return True
    if user.role == User.Role.OFFICER and batch.cooperative_id:
        return batch.cooperative_id in _officer_coop_ids(user)
    if user.role == User.Role.BUYER and batch.order_id:
        return batch.order.buyer_id == user.id
    return False


def _can_manage(user, batch):
    """Who may edit a batch or append events (the growing side)."""
    if not _can_view(user, batch):
        return False
    if _is_admin(user):
        return True
    if batch.farmer.user_id == user.id:
        return True
    if user.role == User.Role.OFFICER and batch.cooperative_id:
        return batch.cooperative_id in _officer_coop_ids(user)
    return False


def _fetch_batch_for(user, pk, manage=False):
    """Load a batch the user may see (or manage), or raise 404/403."""
    batch = get_object_or_404(
        TraceBatch.objects.select_related(
            "farmer__user",
            "cooperative",
            "commodity",
            "unit",
            "listing",
            "order",
            "created_by",
        ),
        pk=pk,
    )
    if not _can_view(user, batch):
        raise Http404("Batch not found.")
    if manage and not _can_manage(user, batch):
        raise PermissionDenied
    return batch


def _base_queryset_for(user):
    """Batches the user is allowed to list."""
    if _is_admin(user):
        return TraceBatch.objects.all()
    if user.role == User.Role.FARMER:
        farmer = _farmer_for(user)
        return (
            TraceBatch.objects.filter(farmer=farmer)
            if farmer
            else TraceBatch.objects.none()
        )
    if user.role == User.Role.OFFICER:
        coop_ids = _officer_coop_ids(user)
        return TraceBatch.objects.filter(cooperative_id__in=coop_ids)
    if user.role == User.Role.BUYER:
        return TraceBatch.objects.filter(order__buyer=user)
    return TraceBatch.objects.none()


# ------------------------------------------------------------------
# Batch list and detail (participants)
# ------------------------------------------------------------------
@login_required
def batch_list(request):
    """Batches visible to the current role, with a search box."""
    user = request.user
    qs = _base_queryset_for(user).select_related(
        "farmer__user", "commodity", "unit", "cooperative"
    )

    query = request.GET.get("q", "").strip()
    if query:
        qs = qs.filter(
            Q(batch_code__icontains=query)
            | Q(commodity__name__icontains=query)
            | Q(farmer__user__first_name__icontains=query)
            | Q(farmer__user__last_name__icontains=query)
        )

    page_obj = Paginator(qs, 20).get_page(request.GET.get("page"))

    if user.role == User.Role.BUYER:
        heading = "Traceability of My Orders"
    elif user.role == User.Role.FARMER:
        heading = "My Traceability Batches"
    elif user.role == User.Role.OFFICER:
        heading = "Cooperative Batches"
    else:
        heading = "All Traceability Batches"

    return render(
        request,
        "traceability/batch_list.html",
        {
            "page_obj": page_obj,
            "heading": heading,
            "query": query,
            "can_create": user.role
            in (User.Role.FARMER, User.Role.OFFICER, User.Role.ADMIN)
            or user.is_superuser,
        },
    )


def _detail_context(batch, event_form=None):
    """Shared context for the batch detail page."""
    events = list(
        batch.events.select_related("recorded_by").order_by("occurred_at", "id")
    )
    return {
        "batch": batch,
        "events": events,
        "event_form": event_form,
        "event_type_labels": dict(TraceEvent.Type.choices),
        "grade_labels": dict(TraceBatch.Grade.choices),
    }


@login_required
def batch_detail(request, pk):
    """One batch with its full chain-of-custody timeline."""
    from .forms import TraceEventForm

    batch = _fetch_batch_for(request.user, pk)
    # The growing side may append events; buyers just read the record.
    event_form = None
    if _can_manage(request.user, batch):
        event_form = TraceEventForm(batch=batch, user=request.user)
    return render(
        request,
        "traceability/batch_detail.html",
        _detail_context(batch, event_form=event_form),
    )


# ------------------------------------------------------------------
# Create / edit batch
# ------------------------------------------------------------------
def _batch_form_context(user, batch=None, form=None):
    """Context for the batch form page.

    Which farmers/listings/orders may be chosen is decided inside
    ``TraceBatchForm`` (queryset restriction), so a posted primary key
    outside the user's scope fails validation server-side.
    """
    context = {}
    if form is not None:
        context["batch_form"] = form
    if batch is not None:
        context["batch"] = batch
    return context


@login_required
@role_required("FARMER", "OFFICER", "ADMIN")
def batch_create(request):
    """Record a new harvest batch (price-free provenance record)."""
    from .forms import TraceBatchForm

    user = request.user
    if request.method == "POST":
        form = TraceBatchForm(request.POST, user=user)
        if form.is_valid():
            batch = form.save(commit=False)
            if not batch.farmer_id:
                farmer = _farmer_for(user)
                if farmer is None:
                    messages.error(
                        request,
                        "Create your farmer profile before recording batches.",
                    )
                    return render(
                        request,
                        "traceability/batch_form.html",
                        _batch_form_context(user, form=form),
                    )
                batch.farmer = farmer
            if batch.listing_id is None and batch.order_id:
                batch.listing = batch.order.listing
            batch.created_by = user
            batch.save()
            messages.success(
                request,
                f"Batch {batch.batch_code} recorded — the harvest event "
                "was added automatically.",
            )
            return redirect("traceability:detail", pk=batch.pk)
        return render(
            request,
            "traceability/batch_form.html",
            _batch_form_context(user, form=form),
        )

    form = TraceBatchForm(user=user)
    return render(
        request,
        "traceability/batch_form.html",
        _batch_form_context(user, form=form),
    )


@login_required
@role_required("FARMER", "OFFICER", "ADMIN")
def batch_edit(request, pk):
    """Edit batch facts (never the event timeline)."""
    from .forms import TraceBatchForm

    user = request.user
    batch = _fetch_batch_for(user, pk, manage=True)

    if request.method == "POST":
        form = TraceBatchForm(request.POST, user=user, instance=batch)
        if form.is_valid():
            form.save()
            messages.success(request, "Batch updated.")
            return redirect("traceability:detail", pk=batch.pk)
        return render(
            request,
            "traceability/batch_form.html",
            _batch_form_context(user, batch=batch, form=form),
        )

    form = TraceBatchForm(user=user, instance=batch)
    return render(
        request,
        "traceability/batch_form.html",
        _batch_form_context(user, batch=batch, form=form),
    )


# ------------------------------------------------------------------
# Append a chain-of-custody event
# ------------------------------------------------------------------
@login_required
@role_required("FARMER", "OFFICER", "ADMIN")
def event_create(request, pk):
    """Append one event to a batch's timeline (POST only)."""
    from .forms import TraceEventForm

    user = request.user
    batch = _fetch_batch_for(user, pk, manage=True)
    if request.method != "POST":
        return redirect("traceability:detail", pk=batch.pk)

    form = TraceEventForm(request.POST, batch=batch, user=user)
    if form.is_valid():
        event = form.save(commit=False)
        event.batch = batch
        if event.recorded_by_id is None:
            event.recorded_by = user
        event.save()
        messages.success(
            request, f"{event.get_event_type_display()} event recorded."
        )
        return redirect("traceability:detail", pk=batch.pk)

    messages.error(request, "Please correct the errors below.")
    return render(
        request,
        "traceability/batch_detail.html",
        _detail_context(batch, event_form=form),
    )


# ------------------------------------------------------------------
# Public trace page + QR payload (token-gated, no login)
# ------------------------------------------------------------------
def trace_public(request, token):
    """Public chain-of-custody page keyed by an unguessable token.

    Shows provenance only — never prices, buyer identities, contact
    details or order numbers. Bad tokens are indistinguishable from
    non-existent batches (404), so the space cannot be enumerated.
    """
    batch = get_object_or_404(
        TraceBatch.objects.select_related(
            "farmer__user", "cooperative", "commodity", "unit"
        ),
        trace_token=token,
    )
    events = list(
        batch.events.select_related("recorded_by").order_by("occurred_at", "id")
    )
    listing_visible = bool(
        batch.listing_id and batch.listing.is_publicly_visible
    )
    return render(
        request,
        "traceability/trace_public.html",
        {
            "batch": batch,
            "events": events,
            "listing_visible": listing_visible,
            "event_type_labels": dict(TraceEvent.Type.choices),
            "grade_labels": dict(TraceBatch.Grade.choices),
        },
    )


def trace_qr(request, token):
    """PNG QR code encoding the public trace URL for this batch.

    Generated on the fly with qrcode+Pillow (no file storage), so the
    code can never go stale when the batch changes.
    """
    import io

    import qrcode

    batch = get_object_or_404(TraceBatch, trace_token=token)
    trace_url = request.build_absolute_uri(batch.trace_path)

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(trace_url)
    qr.make(fit=True)
    image = qr.make_image(fill_color="black", back_color="white")

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    response = HttpResponse(buffer.getvalue(), content_type="image/png")
    response["Cache-Control"] = "public, max-age=86400"
    response["Content-Disposition"] = (
        f'inline; filename="trace-{batch.batch_code}.png"'
    )
    return response


def trace_lookup(request):
    """Public entry point: paste a batch code to reach its trace page."""
    if request.method == "POST":
        code = request.POST.get("code", "").strip().upper()
        batch = TraceBatch.objects.filter(batch_code__iexact=code).first()
        if batch is None:
            messages.error(
                request,
                "No batch found with that code — check the code printed "
                "on the label.",
            )
            return render(request, "traceability/trace_lookup.html", {})
        return redirect("traceability:public", token=batch.trace_token)
    return render(request, "traceability/trace_lookup.html", {})
