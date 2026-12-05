from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from portal.forms import CommentForm, TicketForm
from portal.models import Comment, Ticket, User


@login_required
def my_tickets(request):
    if request.user.role != User.Role.STUDENT:
        return redirect("home")
    student_tickets = Ticket.objects.filter(student=request.user)
    tickets = student_tickets.select_related(
        "category", "assignee"
    )
    metrics = student_tickets.aggregate(
        total=Count("id"),
        active=Count(
            "id",
            filter=Q(
                status__in=(
                    Ticket.Status.NEW,
                    Ticket.Status.ASSIGNED,
                    Ticket.Status.IN_PROGRESS,
                )
            ),
        ),
        completed=Count(
            "id",
            filter=Q(status__in=(Ticket.Status.RESOLVED, Ticket.Status.CLOSED)),
        ),
    )
    return render(
        request,
        "portal/my_tickets.html",
        {"tickets": tickets, "metrics": metrics},
    )


@login_required
def submit_ticket(request):
    if request.user.role != User.Role.STUDENT:
        return redirect("home")

    form = TicketForm(request.POST or None)
    duplicate_warning = False
    if request.method == "POST" and form.is_valid():
        title = form.cleaned_data["title"].strip()
        cutoff = timezone.now() - timedelta(hours=24)
        duplicate_warning = Ticket.objects.filter(
            student=request.user,
            title__iexact=title,
            created_at__gte=cutoff,
        ).exists()

        if duplicate_warning and request.POST.get("confirm_duplicate") != "yes":
            messages.warning(
                request,
                "You submitted a ticket with the same title in the last 24 hours. "
                "Review your existing tickets or confirm to submit another.",
            )
        else:
            ticket = form.save(commit=False)
            ticket.title = title
            ticket.student = request.user
            try:
                with transaction.atomic():
                    ticket.save()
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                messages.success(request, f"Ticket #{ticket.pk} was submitted.")
                return redirect("my_tickets")

    return render(
        request,
        "portal/submit_ticket.html",
        {"form": form, "duplicate_warning": duplicate_warning},
    )


@login_required
def ticket_detail(request, pk):
    ticket = get_object_or_404(
        Ticket.objects.select_related("student", "assignee", "category").prefetch_related(
            "comments__user", "audit_logs__changed_by"
        ),
        pk=pk,
    )
    if request.user.role == User.Role.STUDENT and ticket.student_id != request.user.pk:
        return redirect("my_tickets")
    if request.user.role not in {User.Role.STUDENT, User.Role.STAFF, User.Role.ADMIN}:
        return redirect("home")

    form = CommentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        Comment.objects.create(ticket=ticket, user=request.user, **form.cleaned_data)
        messages.success(request, "Your comment was added.")
        return redirect("ticket_detail", pk=ticket.pk)
    statuses = list(Ticket.Status.choices)
    current_status_index = [value for value, _ in statuses].index(ticket.status)
    workflow_steps = [
        {
            "label": label,
            "is_complete": index < current_status_index,
            "is_current": index == current_status_index,
        }
        for index, (_, label) in enumerate(statuses)
    ]
    return render(
        request,
        "portal/ticket_detail.html",
        {"ticket": ticket, "form": form, "workflow_steps": workflow_steps},
    )
