from datetime import datetime, timezone as datetime_timezone

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from portal.models import AuditLog, Category, KnowledgeArticle, SLARule, Ticket
from portal.utils.sla import calculate_sla

User = get_user_model()


class PortalWorkflowTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(
            username="student1",
            password="Example-password-123",
            role=User.Role.STUDENT,
        )
        self.staff = User.objects.create_user(
            username="staff1",
            password="Example-password-123",
            role=User.Role.STAFF,
        )
        self.category = Category.objects.create(name="IT Support")
        for priority, hours in (
            (SLARule.Priority.LOW, 120),
            (SLARule.Priority.MEDIUM, 72),
            (SLARule.Priority.HIGH, 24),
            (SLARule.Priority.URGENT, 8),
        ):
            SLARule.objects.create(priority=priority, resolution_hours=hours)

    def create_ticket(self, **kwargs):
        return Ticket.objects.create(
            title="Campus Wi-Fi",
            description="Cannot connect to campus Wi-Fi.",
            student=self.student,
            category=self.category,
            **kwargs,
        )

    def test_sla_hours_skip_weekend(self):
        start = datetime(2026, 11, 27, 22, tzinfo=datetime_timezone.utc)  # Friday
        rule = SLARule(priority=SLARule.Priority.LOW, resolution_hours=4)
        due = calculate_sla(SLARule.Priority.LOW, start, rule=rule)
        self.assertEqual(due, datetime(2026, 11, 30, 2, tzinfo=datetime_timezone.utc))

    def test_ticket_creation_and_status_change_are_audited(self):
        ticket = self.create_ticket()
        self.assertEqual(ticket.status, Ticket.Status.NEW)
        self.assertEqual(AuditLog.objects.filter(ticket=ticket).count(), 1)

        ticket.status = Ticket.Status.ASSIGNED
        ticket._changed_by = self.staff
        ticket.save()
        entry = AuditLog.objects.filter(ticket=ticket).latest("timestamp")
        self.assertIn("New to Assigned", entry.action)
        self.assertEqual(entry.changed_by, self.staff)

        ticket.title = "Updated title without a status change"
        ticket.save()
        self.assertEqual(AuditLog.objects.filter(ticket=ticket).count(), 2)

    def test_ticket_requires_configured_sla(self):
        SLARule.objects.filter(priority=SLARule.Priority.MEDIUM).delete()
        with self.assertRaises(ValidationError):
            self.create_ticket()

    def test_staff_cannot_jump_new_to_closed(self):
        ticket = self.create_ticket()
        self.client.force_login(self.staff)
        response = self.client.post(
            reverse("update_ticket_status", args=[ticket.pk]),
            {"status": Ticket.Status.CLOSED, "assignee": self.staff.pk, "resolution_note": "Done"},
        )
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.Status.NEW)
        self.assertRedirects(response, reverse("staff_queue"))

    def test_closure_without_resolution_note_is_rejected(self):
        ticket = self.create_ticket(status=Ticket.Status.RESOLVED)
        self.client.force_login(self.staff)
        response = self.client.post(
            reverse("update_ticket_status", args=[ticket.pk]),
            {"status": Ticket.Status.CLOSED, "assignee": self.staff.pk, "resolution_note": ""},
        )
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, Ticket.Status.RESOLVED)
        self.assertRedirects(
            response,
            f"{reverse('staff_queue')}?status_modal={ticket.pk}"
            f"&status_error=resolution_note_required&status_error_ticket={ticket.pk}",
            fetch_redirect_response=False,
        )
        response = self.client.get(response.url)
        self.assertContains(response, "A resolution note is required before closing a ticket.")
        self.assertContains(response, f'id="status-update-{ticket.pk}"')

    def test_duplicate_title_shows_warning_before_create(self):
        self.create_ticket()
        self.client.force_login(self.student)
        response = self.client.post(
            reverse("submit_ticket"),
            {
                "title": "Campus Wi-Fi",
                "description": "Another connection issue.",
                "category": self.category.pk,
                "priority": SLARule.Priority.MEDIUM,
            },
        )
        self.assertEqual(Ticket.objects.filter(student=self.student).count(), 1)
        self.assertTrue(response.context["duplicate_warning"])

    def test_admin_dashboard_aggregates_ticket_counts(self):
        manager = User.objects.create_user(
            username="manager",
            password="Example-password-123",
            role=User.Role.ADMIN,
        )
        self.create_ticket()
        self.client.force_login(manager)
        response = self.client.get(reverse("manager_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["metrics"]["total"], 1)
        self.assertEqual(response.context["chart_values"], [1, 0, 0, 0, 0])
        self.assertContains(response, 'id="statusPieChart"')

    def test_student_workspace_shows_summary_and_ticket_workflow(self):
        ticket = self.create_ticket()
        self.client.force_login(self.student)

        response = self.client.get(reverse("my_tickets"))
        self.assertEqual(response.context["metrics"], {"total": 1, "active": 1, "completed": 0})

        response = self.client.get(reverse("ticket_detail", args=[ticket.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["workflow_steps"][0]["is_current"])
        self.assertContains(response, "Request progress")

    def test_staff_queue_search_matches_title_and_handles_large_numeric_input(self):
        ticket = self.create_ticket()
        self.client.force_login(self.staff)

        response = self.client.get(reverse("staff_queue"), {"q": "Wi-Fi"})
        self.assertEqual(list(response.context["tickets"]), [ticket])

        response = self.client.get(reverse("staff_queue"), {"q": "9" * 100})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["tickets"]), [])

    def test_knowledge_search_filters_title_and_article_body(self):
        article = KnowledgeArticle.objects.create(
            title="Campus wireless help",
            body="Steps for reconnecting to the wireless network.",
            author=self.staff,
        )
        KnowledgeArticle.objects.create(
            title="Student card help",
            body="How to request an ID replacement.",
            author=self.staff,
        )

        response = self.client.get(reverse("knowledge_list"), {"q": "wireless"})
        self.assertEqual(list(response.context["articles"]), [article])
        self.assertContains(response, "Campus wireless help")
        self.assertNotContains(response, "Student card help")

    def test_audit_history_renders_system_events_and_limits_search_input(self):
        self.create_ticket()
        manager = User.objects.create_user(
            username="manager",
            password="Example-password-123",
            role=User.Role.ADMIN,
        )
        self.client.force_login(manager)

        response = self.client.get(reverse("audit_log"))
        self.assertContains(response, "System")

        response = self.client.get(reverse("audit_log"), {"q": "9" * 100})
        self.assertEqual(response.status_code, 200)

    def test_login_page_matches_prototype_and_authenticates_students(self):
        response = self.client.get(reverse("login"))
        self.assertContains(response, "Student Service Request")
        self.assertContains(response, 'placeholder="Enter your username"')
        self.assertContains(response, 'placeholder="Enter your password"')
        self.assertContains(response, 'name="role"')
        self.assertContains(response, "Staff")
        self.assertContains(response, "Admin")
        self.assertContains(response, reverse("register"))

        response = self.client.post(
            reverse("login"),
            {
                "username": "student1",
                "password": "Example-password-123",
                "role": User.Role.STUDENT,
                "next": reverse("my_tickets"),
            },
        )
        self.assertRedirects(response, reverse("my_tickets"))

    def test_login_role_selection_requires_matching_account_role(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "staff1",
                "password": "Example-password-123",
                "role": User.Role.STAFF,
                "next": reverse("staff_queue"),
            },
        )
        self.assertRedirects(response, reverse("staff_queue"))

        self.client.logout()
        response = self.client.post(
            reverse("login"),
            {
                "username": "student1",
                "password": "Example-password-123",
                "role": User.Role.STAFF,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid username, password, or portal selection")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_admin_can_login_with_matching_portal_role(self):
        manager = User.objects.create_user(
            username="manager",
            password="Example-password-123",
            role=User.Role.ADMIN,
        )

        response = self.client.post(
            reverse("login"),
            {
                "username": manager.username,
                "password": "Example-password-123",
                "role": User.Role.ADMIN,
            },
        )
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        self.assertRedirects(self.client.get(reverse("home")), reverse("manager_dashboard"))

    def test_public_registration_creates_and_signs_in_student(self):
        page = self.client.get(reverse("register"))
        self.assertContains(page, "Create your account")

        response = self.client.post(
            reverse("register"),
            {
                "username": "newstudent",
                "first_name": "New",
                "last_name": "Student",
                "email": "newstudent@example.edu",
                "password1": "Campus-Student-Password-123!",
                "password2": "Campus-Student-Password-123!",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))
        user = User.objects.get(username="newstudent")
        self.assertEqual(user.role, User.Role.STUDENT)
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))
