from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone
from portal.utils.sla import calculate_sla


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "STUDENT", "Student"
        STAFF = "STAFF", "Staff"
        ADMIN = "ADMIN", "Admin"

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STUDENT)

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class SLARule(models.Model):
    class Priority(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        URGENT = "URGENT", "Urgent"

    priority = models.CharField(max_length=10, choices=Priority.choices, unique=True)
    resolution_hours = models.PositiveIntegerField()

    class Meta:
        ordering = ["resolution_hours"]
        constraints = [
            models.CheckConstraint(
                condition=Q(resolution_hours__gt=0),
                name="sla_resolution_hours_positive",
            )
        ]

    def __str__(self):
        return f"{self.get_priority_display()} — {self.resolution_hours} hours"


class Ticket(models.Model):
    class Status(models.TextChoices):
        NEW = "NEW", "New"
        ASSIGNED = "ASSIGNED", "Assigned"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        RESOLVED = "RESOLVED", "Resolved"
        CLOSED = "CLOSED", "Closed"

    title = models.CharField(max_length=200)
    description = models.TextField()
    priority = models.CharField(
        max_length=10,
        choices=SLARule.Priority.choices,
        default=SLARule.Priority.MEDIUM,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
    )
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)
    due_date = models.DateTimeField()
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_note = models.TextField(blank=True)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="submitted_tickets",
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tickets",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="tickets",
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "priority"]),
            models.Index(fields=["student", "created_at"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(title__gt=""),
                name="ticket_title_not_empty",
            )
        ]

    def save(self, *args, **kwargs):
        adding = self._state.adding
        priority_changed = False
        if not adding:
            previous_priority = (
                type(self).objects.filter(pk=self.pk)
                .values_list("priority", flat=True)
                .first()
            )
            priority_changed = previous_priority is not None and previous_priority != self.priority

        if adding or priority_changed or self.due_date is None:
            try:
                rule = SLARule.objects.get(priority=self.priority)
            except SLARule.DoesNotExist as exc:
                raise ValidationError(
                    {"priority": f"Configure an SLA rule for {self.get_priority_display()} priority."}
                ) from exc
            self.due_date = calculate_sla(self.priority, self.created_at, rule=rule)
            update_fields = kwargs.get("update_fields")
            if update_fields is not None:
                kwargs["update_fields"] = set(update_fields) | {"due_date"}
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        if self.assignee and self.assignee.role not in {User.Role.STAFF, User.Role.ADMIN}:
            raise ValidationError({"assignee": "Tickets can only be assigned to staff or admins."})
        if self.student_id and self.student.role != User.Role.STUDENT:
            raise ValidationError({"student": "The ticket requester must have the Student role."})

    def __str__(self):
        return f"#{self.pk or 'new'} — {self.title}"


class Comment(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="comments")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ticket_comments",
    )
    text = models.TextField()
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.CheckConstraint(condition=Q(text__gt=""), name="comment_text_not_empty")
        ]

    def __str__(self):
        return f"Comment by {self.user} on ticket #{self.ticket_id}"


class AuditLog(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="audit_logs")
    action = models.CharField(max_length=255)
    timestamp = models.DateTimeField(default=timezone.now, editable=False)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ticket_audit_entries",
    )

    class Meta:
        ordering = ["-timestamp"]
        indexes = [models.Index(fields=["timestamp"])]

    def __str__(self):
        return f"Ticket #{self.ticket_id}: {self.action}"


class KnowledgeArticle(models.Model):
    title = models.CharField(max_length=200)
    body = models.TextField()
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="knowledge_articles",
    )
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title
