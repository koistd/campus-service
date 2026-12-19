from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from portal.demo import DEMO_PASSWORD, DEMO_STAFF_PASSWORD, get_demo_admin_password
from portal.models import User


class Command(BaseCommand):
    help = "Create or update demo login accounts."

    def handle(self, *args, **options):
        self._save_user(
            username="student.demo",
            password=DEMO_PASSWORD,
            role=User.Role.STUDENT,
        )

        if settings.DEBUG:
            self._save_user(
                username="staff",
                password=DEMO_STAFF_PASSWORD,
                role=User.Role.STAFF,
            )
            admin_password = get_demo_admin_password()
            if not admin_password:
                raise CommandError("DEMO_ADMIN_PASSWORD must not be empty.")
            self._save_user(
                username="admin",
                password=admin_password,
                role=User.Role.ADMIN,
            )
            self.stdout.write(
                self.style.SUCCESS("Student, staff, and admin demo accounts are ready.")
            )
        else:
            self.stdout.write(self.style.SUCCESS("Student demo account is ready."))

    def _save_user(self, username, password, role):
        user, _ = User.objects.get_or_create(username=username)
        user.role = role
        user.is_active = True
        user.is_staff = False
        user.is_superuser = False
        user.set_password(password)
        user.save(
            update_fields=[
                "role",
                "is_active",
                "is_staff",
                "is_superuser",
                "password",
            ]
        )
