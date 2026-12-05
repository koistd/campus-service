from django.db.models import Avg, Count, ExpressionWrapper, F, Q
from django.db.models import DurationField
from django.shortcuts import render
from django.utils import timezone

from portal.decorators import admin_required
from portal.models import Ticket


@admin_required
def manager_dashboard(request):
    metrics = Ticket.objects.aggregate(
        total=Count("id"),
        new=Count("id", filter=Q(status=Ticket.Status.NEW)),
        assigned=Count("id", filter=Q(status=Ticket.Status.ASSIGNED)),
        in_progress=Count("id", filter=Q(status=Ticket.Status.IN_PROGRESS)),
        resolved=Count("id", filter=Q(status=Ticket.Status.RESOLVED)),
        closed=Count("id", filter=Q(status=Ticket.Status.CLOSED)),
        average_resolution=Avg(
            ExpressionWrapper(
                F("resolved_at") - F("created_at"),
                output_field=DurationField(),
            ),
            filter=Q(
                status__in=(Ticket.Status.RESOLVED, Ticket.Status.CLOSED),
                resolved_at__isnull=False,
            ),
        ),
    )
    overdue = Ticket.objects.filter(
        due_date__lt=timezone.now(),
    ).exclude(status__in=(Ticket.Status.RESOLVED, Ticket.Status.CLOSED)).count()
    resolved_count = metrics["resolved"] + metrics["closed"]
    on_time = Ticket.objects.filter(
        status__in=(Ticket.Status.RESOLVED, Ticket.Status.CLOSED),
        resolved_at__lte=F("due_date"),
    ).count()
    metrics["sla_compliance"] = round((on_time / resolved_count) * 100, 1) if resolved_count else 0
    metrics["overdue"] = overdue
    if metrics["average_resolution"] is not None:
        metrics["average_resolution_hours"] = round(
            metrics["average_resolution"].total_seconds() / 3600, 1
        )
    else:
        metrics["average_resolution_hours"] = None

    chart_labels = [label for _, label in Ticket.Status.choices]
    chart_values = [
        metrics["new"],
        metrics["assigned"],
        metrics["in_progress"],
        metrics["resolved"],
        metrics["closed"],
    ]
    return render(
        request,
        "reports/dashboard.html",
        {
            "metrics": metrics,
            "chart_labels": chart_labels,
            "chart_values": chart_values,
            "recent_tickets": Ticket.objects.select_related("student", "category")[:8],
        },
    )
