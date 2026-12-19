from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from portal.demo import DEMO_PASSWORD, DEMO_STAFF_PASSWORD
from portal.models import KnowledgeArticle, Ticket, User


class DemoDataCommandTests(TestCase):
    def test_demo_credentials_are_scoped_by_debug_mode(self):
        with override_settings(DEBUG=True):
            with patch.dict("os.environ", {"DEMO_ADMIN_PASSWORD": "admin-demo-pass"}):
                response = self.client.get("/accounts/login/")
            self.assertContains(response, "Local development only")
            for username in ("student.demo", "staff", "admin"):
                self.assertContains(response, username)
            for password in (DEMO_PASSWORD, DEMO_STAFF_PASSWORD, "admin-demo-pass"):
                self.assertContains(response, f'data-demo-password="{password}"')
                self.assertContains(response, f"Password: <code>{password}</code>")

        with override_settings(DEBUG=False), patch.dict(
            "os.environ", {"DEMO_ADMIN_PASSWORD": "production-admin-secret"}
        ):
            response = self.client.get("/accounts/login/")
            self.assertContains(response, "Student demo only")
            self.assertContains(response, "student.demo")
            self.assertContains(response, DEMO_PASSWORD)
            self.assertNotContains(response, 'data-demo-role="STAFF"')
            self.assertNotContains(response, 'data-demo-role="ADMIN"')
            self.assertNotContains(response, DEMO_STAFF_PASSWORD)
            self.assertNotContains(response, "production-admin-secret")

    @override_settings(DEBUG=True)
    @patch.dict("os.environ", {"DEMO_ADMIN_PASSWORD": "admin-demo-pass"})
    def test_seed_demo_is_idempotent_and_never_creates_superusers(self):
        call_command("seed_demo", verbosity=0)
        call_command("seed_demo", verbosity=0)

        expected = (
            ("student.demo", User.Role.STUDENT, DEMO_PASSWORD),
            ("staff", User.Role.STAFF, DEMO_STAFF_PASSWORD),
            ("admin", User.Role.ADMIN, "admin-demo-pass"),
        )
        for username, role, password in expected:
            user = User.objects.get(username=username)
            self.assertEqual(user.role, role)
            self.assertTrue(user.check_password(password))
            self.assertFalse(user.is_staff)
            self.assertFalse(user.is_superuser)

    @override_settings(DEBUG=False)
    @patch.dict("os.environ", {"DEMO_ADMIN_PASSWORD": "production-admin-secret"})
    def test_seed_demo_only_creates_student_account_outside_debug(self):
        call_command("seed_demo", verbosity=0)

        student = User.objects.get(username="student.demo")
        self.assertEqual(student.role, User.Role.STUDENT)
        self.assertTrue(student.check_password(DEMO_PASSWORD))
        self.assertFalse(User.objects.filter(username__in=("staff", "admin")).exists())

    @override_settings(DEBUG=True)
    @patch.dict("os.environ", {"DEMO_ADMIN_PASSWORD": ""})
    def test_seed_demo_uses_admin_password_default_only_in_debug(self):
        call_command("seed_demo", verbosity=0)
        admin = User.objects.get(username="admin")
        self.assertTrue(admin.check_password("12345678"))

    @override_settings(DEBUG=True)
    def test_seed_command_is_idempotent_and_creates_working_demo_accounts(self):
        call_command("seed_demo_data", verbosity=0)
        call_command("seed_demo_data", verbosity=0)

        self.assertEqual(User.objects.filter(username__endswith=".demo").count(), 3)
        self.assertEqual(Ticket.objects.filter(student__username="student.demo").count(), 4)
        self.assertEqual(KnowledgeArticle.objects.count(), 3)
        self.assertTrue(User.objects.get(username="staff.demo").check_password(DEMO_PASSWORD))
        resolved_ticket = Ticket.objects.get(
            student__username="student.demo",
            status=Ticket.Status.RESOLVED,
        )
        self.assertGreater(resolved_ticket.resolved_at, resolved_ticket.created_at)

    @override_settings(DEBUG=False)
    def test_seed_command_refuses_non_debug_environment(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo_data", verbosity=0)

