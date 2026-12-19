from datetime import timedelta

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from portal.demo import DEMO_ARTICLES, DEMO_TICKETS
from portal.models import Category, KnowledgeArticle, Ticket, User

SAMPLE_STUDENT_USERNAME = "sample.data.student"
SAMPLE_STAFF_USERNAME = "sample.data.staff"


class Command(BaseCommand):
    help = "Create fictional sample tickets and articles without login accounts."

    def add_arguments(self, parser):
        parser.add_argument(
            "--confirm-production",
            action="store_true",
            help="Allow adding fictional sample records when DEBUG is disabled.",
        )

    def handle(self, *args, **options):
        if not settings.DEBUG and not options["confirm_production"]:
            raise CommandError(
                "Production sample data requires the --confirm-production option."
            )

        with transaction.atomic():
            call_command("seed_initial_data", preserve_existing=True)
            student = self._get_sample_user(
                SAMPLE_STUDENT_USERNAME,
                User.Role.STUDENT,
            )
            staff = self._get_sample_user(
                SAMPLE_STAFF_USERNAME,
                User.Role.STAFF,
            )
            now = timezone.now()

            for record in DEMO_TICKETS:
                status = record["status"]
                Ticket.objects.get_or_create(
                    student=student,
                    title=record["title"],
                    defaults={
                        "description": record["description"],
                        "category": Category.objects.get(name=record["category"]),
                        "priority": record["priority"],
                        "status": status,
                        "assignee": None,
                        "created_at": now - timedelta(hours=record["age_hours"]),
                        "resolved_at": (
                            now - timedelta(hours=1)
                            if status in {Ticket.Status.RESOLVED, Ticket.Status.CLOSED}
                            else None
                        ),
                        "resolution_note": record.get("resolution_note", ""),
                    },
                )

            for title, body in DEMO_ARTICLES:
                KnowledgeArticle.objects.get_or_create(
                    title=title,
                    defaults={"body": body, "author": staff},
                )

        self.stdout.write(
            self.style.SUCCESS(
                "Fictional sample tickets and articles are ready. "
                "No usable login accounts were created."
            )
        )

    def _get_sample_user(self, username, role):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "first_name": "Sample",
                "last_name": "Account",
                "email": f"{username}@example.invalid",
                "role": role,
                "is_active": False,
            },
        )
        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])
        elif user.is_active or user.role != role or user.has_usable_password():
            raise CommandError(
                f"Refusing to reuse existing non-sample account {username!r}."
            )
        return user
