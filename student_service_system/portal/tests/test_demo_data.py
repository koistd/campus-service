from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from portal.demo import DEMO_PASSWORD
from portal.models import KnowledgeArticle, Ticket, User


class DemoDataCommandTests(TestCase):
    def test_demo_credentials_are_only_rendered_in_debug_mode(self):
        with override_settings(DEBUG=True):
            response = self.client.get("/accounts/login/")
            self.assertContains(response, "Local development only")
            for username in ("student.demo", "staff.demo", "admin.demo"):
                self.assertContains(response, username)
            self.assertContains(
                response,
                f"Password: <code>{DEMO_PASSWORD}</code>",
                count=3,
            )

        with override_settings(DEBUG=False):
            response = self.client.get("/accounts/login/")
            self.assertNotContains(response, "Local development only")
            self.assertNotContains(response, DEMO_PASSWORD)
            self.assertNotContains(response, 'data-demo-role="STAFF"')
            self.assertNotContains(response, 'data-demo-role="ADMIN"')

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

