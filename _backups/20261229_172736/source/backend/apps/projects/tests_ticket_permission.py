"""Ticket permission tests"""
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
class TicketPermissionTests(TestCase):
    def setUp(self):
        self.tenant = Tenant.objects.create(code="T1", name="T1")

        self.role_pm, _ = Role.objects.update_or_create(
            tenant=self.tenant, code="project_manager",
            defaults={
                "name": "PM",
                "can_communicate_with_client": True,
                "can_create_project": True,
            },
        )
        self.role_accountant, _ = Role.objects.update_or_create(
            tenant=self.tenant, code="accountant",
            defaults={
                "name": "Accountant",
                "can_view_all_money": True,
            },
        )

        self.pm = _mk("pm@t.local", "pm", self.tenant, self.role_pm)
        self.accountant = _mk("acc@t.local", "acc", self.tenant, self.role_accountant)
        self.superuser = _mk("super@t.local", "super", self.tenant, None, superuser=True)

        self.client_obj = Client.objects.create(
            tenant=self.tenant,
            full_name="Client Contact",
            company_name="Client Co",
            email="client@t.local",
        )

        self.project = Project.objects.create(
            tenant=self.tenant,
            code="P1",
            name="Project 1",
            client=self.client_obj,
            created_by=self.superuser,   # ← این خط
            status="published",
        )

        self.ticket_internal = Ticket.objects.create(
            project=self.project,
            source=Ticket.Source.INTERNAL,
            subject="Internal ticket",
            body="Internal body",
            created_by=self.pm,
        )
        self.ticket_client = Ticket.objects.create(
            project=self.project,
            source=Ticket.Source.CLIENT,
            subject="Client ticket",
            body="Client body",
            created_by_client=self.client_obj,
        )

        self.api_client = APIClient()

    def _subjects(self, r):
        data = r.json()
        results = data if isinstance(data, list) else data.get("results", [])
        return [t["subject"] for t in results]

    def test_pm_sees_both_internal_and_client(self):
        self.api_client.force_authenticate(user=self.pm)
        r = self.api_client.get("/api/tickets/")
        self.assertEqual(r.status_code, 200)
        subjects = self._subjects(r)
        self.assertIn("Internal ticket", subjects)
        self.assertIn("Client ticket", subjects)

    def test_accountant_sees_only_internal(self):
        self.api_client.force_authenticate(user=self.accountant)
        r = self.api_client.get("/api/tickets/")
        self.assertEqual(r.status_code, 200)
        subjects = self._subjects(r)
        self.assertIn("Internal ticket", subjects)
        self.assertNotIn("Client ticket", subjects)

    def test_superuser_sees_all(self):
        self.api_client.force_authenticate(user=self.superuser)
        r = self.api_client.get("/api/tickets/")
        subjects = self._subjects(r)
        self.assertIn("Internal ticket", subjects)
        self.assertIn("Client ticket", subjects)

    def test_accountant_project_tickets_endpoint_internal_only(self):
        self.api_client.force_authenticate(user=self.accountant)
        r = self.api_client.get("/api/projects/P1/tickets/")
        self.assertEqual(r.status_code, 200)
        subjects = [t["subject"] for t in r.json()]
        self.assertIn("Internal ticket", subjects)
        self.assertNotIn("Client ticket", subjects)

    def test_pm_project_tickets_endpoint_sees_both(self):
        self.api_client.force_authenticate(user=self.pm)
        r = self.api_client.get("/api/projects/P1/tickets/")
        subjects = [t["subject"] for t in r.json()]
        self.assertIn("Internal ticket", subjects)
        self.assertIn("Client ticket", subjects)