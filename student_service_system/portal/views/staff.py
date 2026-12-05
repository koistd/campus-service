from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from portal.decorators import staff_or_admin_required
from portal.forms import TicketStatusForm
from portal.models import Ticket, User

ALLOWED_TRANSITIONS = {
    Ticket.Status.NEW: Ticket.Status.ASSIGNED,
    Ticket.Status.ASSIGNED: Ticket.Status.IN_PROGRESS,
    Ticket.Status.IN_PROGRESS: Ticket.Status.RESOLVED,
    Ticket.Status.RESOLVED: Ticket.Status.CLOSED,
    Ticket.Status.CLOSED: None,
}


@staff_or_admin_required
def staff_queue(request):
    tickets = Ticket.objects.select_related("student", "assignee", "category")
    status = request.GET.get("status", "")
    priority = request.GET.get("priority", "")
    query = request.GET.get("q", "").strip()[:100]
    if status in Ticket.Status.values:
        tickets = tickets.filter(status=status)
    if priority in [value for value, _ in Ticket._meta.get_field("priority").choices]:
        tickets = tickets.filter(priority=priority)
    if query:
        search_filter = (
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(student__username__icontains=query)
            | Q(student__first_name__icontains=query)
            | Q(student__last_name__icontains=query)
        )
        if query.isdecimal() and len(query) <= 18:
            search_filter |= Q(pk=int(query))
        tickets = tickets.filter(search_filter)
    return render(
        request,
        "staff/queue.html",
        {
            "tickets": tickets,
            "selected_status": status,
            "selected_priority": priority,
            "query": query,
            "status_choices": Ticket.Status.choices,
            "priority_choices": Ticket._meta.get_field("priority").choices,
            "staff_members": User.objects.filter(
                role__in=(User.Role.STAFF, User.Role.ADMIN), is_active=True
            ).order_by("username"),
            "reopen_modal": request.GET.get("status_modal", ""),
            "status_error": request.GET.get("status_error", ""),
            "status_error_ticket": request.GET.get("status_error_ticket", ""),
        },
    )


@staff_or_admin_required
@require_POST
def update_ticket_status(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    form = TicketStatusForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Invalid ticket update. Check the submitted fields.")
        return redirect("staff_queue")

    next_status = form.cleaned_data["status"]
    assignee = form.cleaned_data["assignee"]
    resolution_note = form.cleaned_data["resolution_note"].strip()

    if next_status != ticket.status and ALLOWED_TRANSITIONS.get(ticket.status) != next_status:
        messages.error(
            request,
            f"Invalid transition: {ticket.get_status_display()} cannot move directly to "
            f"{dict(Ticket.Status.choices).get(next_status, next_status)}.",
        )
        return redirect("staff_queue")
    if next_status == Ticket.Status.CLOSED and not (
        resolution_note or ticket.resolution_note.strip()
    ):
        messages.error(request, "A resolution note is required before closing a ticket.")
        return redirect(
            f"{reverse('staff_queue')}?status_modal={ticket.pk}"
            f"&status_error=resolution_note_required&status_error_ticket={ticket.pk}"
        )

    with transaction.atomic():
        ticket.status = next_status
        ticket.assignee = assignee
        if resolution_note:
            ticket.resolution_note = resolution_note
        if next_status in {Ticket.Status.RESOLVED, Ticket.Status.CLOSED} and not ticket.resolved_at:
            ticket.resolved_at = timezone.now()
        elif next_status not in {Ticket.Status.RESOLVED, Ticket.Status.CLOSED}:
            ticket.resolved_at = None
        ticket._changed_by = request.user
        ticket.save()
    messages.success(request, f"Ticket #{ticket.pk} was updated.")
    return redirect("ticket_detail", pk=ticket.pk)
