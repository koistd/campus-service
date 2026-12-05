from datetime import timedelta

from django.core.exceptions import ValidationError

def calculate_sla(priority, created_at, rule=None):
    """Return a due date after SLA hours, carrying remaining hours over weekends."""
    if rule is None:
        from portal.models import SLARule

        try:
            rule = SLARule.objects.get(priority=priority)
        except SLARule.DoesNotExist as exc:
            raise ValidationError(f"No SLA rule is configured for priority {priority}.") from exc

    remaining = rule.resolution_hours
    current = created_at

    while remaining > 0:
        if current.weekday() >= 5:
            days_to_monday = 7 - current.weekday()
            current += timedelta(days=days_to_monday)

        next_day = (current + timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        available_hours = (next_day - current).total_seconds() / 3600
        hours_to_add = min(remaining, available_hours)
        current += timedelta(hours=hours_to_add)
        remaining -= hours_to_add

    return current
