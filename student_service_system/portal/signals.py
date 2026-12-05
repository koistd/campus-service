from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from portal.models import AuditLog, Ticket


@receiver(pre_save, sender=Ticket)
def remember_previous_ticket_status(sender, instance, **kwargs):
    if not instance.pk:
        instance._previous_status = None
        return
    instance._previous_status = (
        sender.objects.filter(pk=instance.pk).values_list("status", flat=True).first()
    )


@receiver(post_save, sender=Ticket)
def log_ticket_status_change(sender, instance, created, **kwargs):
    previous_status = getattr(instance, "_previous_status", None)
    if created:
        action = f"Ticket created with status {instance.get_status_display()}."
    elif previous_status != instance.status:
        old_label = dict(Ticket.Status.choices).get(previous_status, previous_status)
        action = f"Status changed from {old_label} to {instance.get_status_display()}."
    else:
        return
    AuditLog.objects.create(
        ticket=instance,
        action=action,
        changed_by=getattr(instance, "_changed_by", None),
    )
