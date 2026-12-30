"""R0-10: Ticket workflow endpoint guard tests.

The legacy direct ``set-status`` action is gone; only the workflow
``transition`` action may change ticket state.
"""
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.projects.models import Project, Ticket
from apps.workflow.models import WorkflowLog
from core.models import Client, Role, Tenant, User


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class TicketWorkflowGuardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(code="TWG-T1", name="Ticket Guard T1")
        cls.other_tenant = Tenant.objects.create(code="TWG-T2", name="Ticket Guard T2")

        cls.pm_role = Role.objects.get(tenant=cls.tenant, code="project_manager")
        cls.accountant_role = Role.objects.get(tenant=cls.tenant, code="accountant")
        cls.other_pm_role = Role.objects.get(tenant=cls.other_tenant, code="project_manager")

        cls.pm = User.objects.create_user(
            username="twg-pm", email="twg-pm@test.local", password="x",
            tenant=cls.tenant, role=cls.pm_role,
        )
        cls.accountant = User.objects.create_user(
            username="twg-acc", email="twg-acc@test.local", password="x",
            tenant=cls.tenant, role=cls.accountant_role,
        )
        cls.other_pm = User.objects.create_user(
            username="twg-other-pm", email="twg-other-pm@test.local", password="x",
            tenant=cls.other_tenant, role=cls.other_pm_role,
        )

        cls.client_obj = Client.objects.create(
            tenant=cls.tenant, full_name="Client", company_name="Client Co",
            email="twg-client@test.local",
        )
        cls.other_client = Client.objects.create(
            tenant=cls.other_tenant, full_name="Other Client", company_name="Other Co",
            email="twg-other-client@test.local",
        )
        cls.project = Project.objects.create(
            tenant=cls.tenant, code="TWG-P1", name="Ticket Project",
            client=cls.client_obj, created_by=cls.pm,
            status=Project.Status.PUBLISHED,
        )
        cls.other_project = Project.objects.create(
            tenant=cls.other_tenant, code="TWG-P2", name="Other Project",
            client=cls.other_client, created_by=cls.other_pm,
            status=Project.Status.PUBLISHED,
        )

    def setUp(self):
        self.ticket = Ticket.objects.create(
            project=self.project, source=Ticket.Source.INTERNAL,
            subject="Guard ticket", body="Body", created_by=self.pm,
        )

    def api(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def test_legacy_set_status_route_removed(self):
        r = self.api(self.pm).post(
            f"/api/tickets/{self.ticket.id}/set-status/",
            {"status": "in_progress"}, format="json",
        )
        self.assertEqual(r.status_code, 404)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.OPEN)
        self.assertEqual(
            WorkflowLog.objects.filter(
                entity_type="ticket", entity_id=str(self.ticket.id)
            ).count(),
            0,
        )

    def test_ticket_reopen_via_transition(self):
        self.ticket.status = Ticket.Status.CLOSED
        self.ticket.save(update_fields=["status"])

        r = self.api(self.pm).post(
            f"/api/tickets/{self.ticket.id}/transition/",
            {"action": "reopen"}, format="json",
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.OPEN)
        log = WorkflowLog.objects.get(
            entity_type="ticket", entity_id=str(self.ticket.id)
        )
        self.assertEqual(log.action, "reopen")
        self.assertEqual(log.from_state, "closed")
        self.assertEqual(log.to_state, "open")

    def test_ticket_transition_forbidden_role_returns_400(self):
        r = self.api(self.accountant).post(
            f"/api/tickets/{self.ticket.id}/transition/",
            {"action": "start"}, format="json",
        )
        self.assertEqual(r.status_code, 400)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.OPEN)
        self.assertEqual(
            WorkflowLog.objects.filter(
                entity_type="ticket", entity_id=str(self.ticket.id)
            ).count(),
            0,
        )

    def test_ticket_transition_cross_tenant_returns_404(self):
        r = self.api(self.other_pm).post(
            f"/api/tickets/{self.ticket.id}/transition/",
            {"action": "start"}, format="json",
        )
        self.assertEqual(r.status_code, 404)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.OPEN)
        self.assertEqual(
            WorkflowLog.objects.filter(
                entity_type="ticket", entity_id=str(self.ticket.id)
            ).count(),
            0,
        )
