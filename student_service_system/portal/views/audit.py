from django.db.models import Q
from django.shortcuts import render

from portal.decorators import admin_required
from portal.models import AuditLog


@admin_required
def audit_log_view(request):
    query = request.GET.get("q", "").strip()[:100]
    logs = AuditLog.objects.select_related("ticket", "changed_by")
    if query:
        if query.isdecimal() and len(query) <= 18:
            logs = logs.filter(ticket_id=int(query))
        else:
            logs = logs.filter(
                Q(ticket__title__icontains=query)
                | Q(action__icontains=query)
                | Q(changed_by__username__icontains=query)
            )
    return render(request, "reports/audit_log.html", {"logs": logs[:200], "query": query})
