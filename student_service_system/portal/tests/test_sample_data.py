from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from portal.demo import DEMO_ARTICLES, DEMO_TICKETS
from portal.management.commands.seed_sample_data import (
    SAMPLE_STAFF_USERNAME,
    SAMPLE_STUDENT_USERNAME,
)
from portal.models import KnowledgeArticle, SLARule, Ticket, User


class SampleDataCommandTests(TestCase):
    @override_settings(DEBUG=False)
    def test_production_requires_explicit_confirmation(self):
        with self.assertRaises(CommandError):
            call_command("seed_sample_data", verbosity=0)

        self.assertFalse(User.objects.exists())
        self.assertFalse(Ticket.objects.exists())
        self.assertFalse(KnowledgeArticle.objects.exists())

    @override_settings(DEBUG=False)
    def test_production_seed_is_idempotent_and_creates_no_login_accounts(self):
        custom_rule = SLARule.objects.create(
            priority=SLARule.Priority.MEDIUM,
            resolution_hours=96,
        )
        call_command("seed_sample_data", confirm_production=True, verbosity=0)
        call_command("seed_sample_data", confirm_production=True, verbosity=0)

        custom_rule.refresh_from_db()
        student = User.objects.get(username=SAMPLE_STUDENT_USERNAME)
        staff = User.objects.get(username=SAMPLE_STAFF_USERNAME)
        self.assertEqual(custom_rule.resolution_hours, 96)
        self.assertEqual(student.role, User.Role.STUDENT)
        self.assertEqual(staff.role, User.Role.STAFF)
        self.assertFalse(student.is_active)
        self.assertFalse(staff.is_active)
        self.assertFalse(student.has_usable_password())
        self.assertFalse(staff.has_usable_password())
        self.assertEqual(Ticket.objects.filter(student=student).count(), len(DEMO_TICKETS))
        self.assertEqual(KnowledgeArticle.objects.count(), len(DEMO_ARTICLES))
        self.assertFalse(User.objects.filter(username__endswith=".demo").exists())
