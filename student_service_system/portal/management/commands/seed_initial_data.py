from django.core.management.base import BaseCommand

from portal.models import Category, SLARule


class Command(BaseCommand):
    help = "Create the starter ticket categories and weekday-hour SLA rules."

    def handle(self, *args, **options):
        categories = ("IT Support", "Facilities", "Student Records", "Finance", "Other")
        for name in categories:
            Category.objects.get_or_create(name=name)

        rules = {
            SLARule.Priority.LOW: 120,
            SLARule.Priority.MEDIUM: 72,
            SLARule.Priority.HIGH: 24,
            SLARule.Priority.URGENT: 8,
        }
        for priority, hours in rules.items():
            SLARule.objects.update_or_create(
                priority=priority,
                defaults={"resolution_hours": hours},
            )
        self.stdout.write(self.style.SUCCESS("Starter categories and SLA rules are ready."))
