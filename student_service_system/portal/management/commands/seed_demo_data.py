from datetime import timedelta

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from portal.demo import DEMO_ARTICLES, DEMO_PASSWORD, DEMO_TICKETS, DEMO_USERS
from portal.models import Category, KnowledgeArticle, SLARule, Ticket, User
from portal.utils.sla import calculate_sla


class Command(BaseCommand):
    help = "Create local-only demo accounts, sample requests, and help articles."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo data can only be created when DEBUG is enabled.")

        call_command("seed_initial_data")
        demo_users = {}
        for username, first_name, last_name, email, role in DEMO_USERS:
            user, _ = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "email": email,
                    "role": role,
                },
            )
            user.first_name = first_name
            user.last_name = last_name
            user.email = email
            user.role = role
            user.is_active = True
            user.set_password(DEMO_PASSWORD)
            user.save(
                update_fields=[
                    "first_name",
                    "last_name",
                    "email",
                    "role",
                    "is_active",
                    "password",
                ]
            )
            demo_users[role] = user

        student = demo_users[User.Role.STUDENT]
        staff_member = demo_users[User.Role.STAFF]
        now = timezone.now()
        for record in DEMO_TICKETS:
            status = record["status"]
            defaults = {
                "description": record["description"],
                "category": Category.objects.get(name=record["category"]),
                "priority": record["priority"],
                "status": status,
                "assignee": staff_member if status != Ticket.Status.NEW else None,
                "created_at": now - timedelta(hours=record["age_hours"]),
                "resolved_at": (
                    now - timedelta(hours=1)
                    if status in {Ticket.Status.RESOLVED, Ticket.Status.CLOSED}
                    else None
                ),
                "resolution_note": record.get("resolution_note", ""),
            }
            ticket, created = Ticket.objects.get_or_create(
                student=student,
                title=record["title"],
                defaults=defaults,
            )
            if (
                not created
                and ticket.status in {Ticket.Status.RESOLVED, Ticket.Status.CLOSED}
                and ticket.resolved_at
                and ticket.resolved_at <= ticket.created_at
            ):
                ticket.created_at = now - timedelta(hours=record["age_hours"])
                ticket.resolved_at = now - timedelta(hours=1)
                rule = SLARule.objects.get(priority=ticket.priority)
                ticket.due_date = calculate_sla(ticket.priority, ticket.created_at, rule=rule)
                ticket.save(update_fields=["created_at", "resolved_at", "due_date"])

        for title, body in DEMO_ARTICLES:
            KnowledgeArticle.objects.get_or_create(
                title=title,
                defaults={"body": body, "author": staff_member},
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Demo accounts and sample requests/articles are ready. "
                "All demo accounts use the password CampusDemo!2026."
            )
        )
