"""Ticket workflow tests"""
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from core.models import Tenant, Role, User, Client
from apps.projects.models import Project, Ticket


def _mk(email, username, tenant, role=None, superuser=False):
    u = User(email=email, username=username, tenant=tenant, role=role,
             is_superuser=superuser, is_staff=superuser)
    u.set_password("x")
    u.save()
    return u


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class TicketWorkflowTests(TestCase):
    def setUp(self):
        self.tenant = Tenant.objects.create(code="T1", name="T1")
        self.role_pm, _ = Role.objects.update_or_create(
            tenant=self.tenant, code="project_manager",
            defaults={"name": "PM", "can_communicate_with_client": True, "can_create_project": True},
        )
        self.pm = _mk("pm@t.local", "pm", self.tenant, self.role_pm)
        self.client_obj = Client.objects.create(
            tenant=self.tenant, full_name="C", company_name="C", email="c@t.local",
        )
        self.project = Project.objects.create(
            tenant=self.tenant, code="P1", name="P", client=self.client_obj,
            created_by=self.pm, status="published",
        )
        self.ticket = Ticket.objects.create(
            project=self.project, source=Ticket.Source.INTERNAL,
            subject="S", body="B", created_by=self.pm, status="open",
        )
        self.api = APIClient()
        self.api.force_authenticate(user=self.pm)

    def test_available_actions_on_open_ticket(self):
        r = self.api.get(f"/api/tickets/{self.ticket.id}/available-actions/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("start", r.json()["actions"])

    def test_transition_start(self):
        r = self.api.post(
            f"/api/tickets/{self.ticket.id}/transition/",
            {"action": "start"}, format="json",
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, "in_progress")

    def test_transition_full_lifecycle(self):
        r = self.api.post(f"/api/tickets/{self.ticket.id}/transition/", {"action": "start"}, format="json")
        self.assertEqual(r.status_code, 200)
        r = self.api.post(f"/api/tickets/{self.ticket.id}/transition/", {"action": "close"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, "closed")

    def test_invalid_action_returns_400(self):
        r = self.api.post(
            f"/api/tickets/{self.ticket.id}/transition/",
            {"action": "approve_pm"}, format="json",
        )
        self.assertEqual(r.status_code, 400)

    def test_workflow_logs_created(self):
        from apps.workflow.models import WorkflowLog
        self.api.post(f"/api/tickets/{self.ticket.id}/transition/", {"action": "start"}, format="json")
        logs = WorkflowLog.objects.filter(entity_type="ticket", entity_id=str(self.ticket.id))
        self.assertEqual(logs.count(), 1)
        self.assertEqual(logs.first().to_state, "in_progress")