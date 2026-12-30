"""R0-09: tenant relation consistency tests.

Invariants under test:
- ``User.role.tenant == User.tenant`` whenever a user has a role.
- ``Project.client.tenant == Project.tenant`` whenever a project has a client.
- Cross-tenant project access is denied across API, portal and workflow layers.
"""
from io import StringIO

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from apps.projects.models import Project, Ticket
from apps.workflow.services import WorkflowError, _can_access_tenant, available_actions, transition
from core.client_auth import create_client_tokens
from core.models import Client, Role, Tenant, User


class TenantConsistencyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_workflows", verbosity=0, stdout=StringIO())

        cls.tenant_a = Tenant.objects.create(code="CONS-A", name="Consistency A")
        cls.tenant_b = Tenant.objects.create(code="CONS-B", name="Consistency B")

        # Standard roles are auto-seeded when a Tenant is created.
        cls.planner_a = Role.objects.get(tenant=cls.tenant_a, code="planner")
        cls.planner_b = Role.objects.get(tenant=cls.tenant_b, code="planner")
        cls.other_a = Role.objects.get(tenant=cls.tenant_a, code="other")

        cls.user_a = User.objects.create_user(
            username="cons-user-a", email="cons-user-a@test.local", password="x",
            tenant=cls.tenant_a, role=cls.planner_a,
        )
        cls.user_b = User.objects.create_user(
            username="cons-user-b", email="cons-user-b@test.local", password="x",
            tenant=cls.tenant_b, role=cls.planner_b,
        )
        cls.superuser = User.objects.create_user(
            username="cons-root", email="cons-root@test.local", password="x",
            tenant=cls.tenant_a, is_superuser=True, is_staff=True,
        )

        cls.client_a = Client.objects.create(
            tenant=cls.tenant_a, email="cons-client-a@test.local",
            full_name="Client A", company_name="Co A",
        )
        cls.client_a2 = Client.objects.create(
            tenant=cls.tenant_a, email="cons-client-a2@test.local",
            full_name="Client A2", company_name="Co A2",
        )
        cls.client_b = Client.objects.create(
            tenant=cls.tenant_b, email="cons-client-b@test.local",
            full_name="Client B", company_name="Co B",
        )

        cls.project_a = Project.objects.create(
            tenant=cls.tenant_a, code="CONS-A1", name="Project A1",
            client=cls.client_a, created_by=cls.user_a,
            status=Project.Status.PUBLISHED,
        )
        cls.project_a2 = Project.objects.create(
            tenant=cls.tenant_a, code="CONS-A2", name="Project A2",
            client=cls.client_a2, created_by=cls.user_a,
            status=Project.Status.PUBLISHED,
        )
        cls.project_b = Project.objects.create(
            tenant=cls.tenant_b, code="CONS-B1", name="Project B1",
            client=cls.client_b, created_by=cls.user_b,
            status=Project.Status.PUBLISHED,
        )

    def api(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    # ------------------------------------------------- User.role tenant invariant
    def test_user_role_tenant_matches_user_tenant(self):
        # Matching tenant: valid.
        valid = User(
            username="cons-valid-role", email="cons-valid-role@test.local",
            tenant=self.tenant_a, role=self.planner_a,
        )
        valid.set_password("x")
        valid.full_clean(exclude=["password"])

        # Cross-tenant role: rejected by model validation.
        invalid = User(
            username="cons-bad-role", email="cons-bad-role@test.local",
            tenant=self.tenant_a, role=self.planner_b,
        )
        invalid.set_password("x")
        with self.assertRaises(ValidationError) as ctx:
            invalid.full_clean(exclude=["password"])
        self.assertIn("role", ctx.exception.message_dict)

        # Existing user updated to a cross-tenant role also fails full_clean.
        self.user_a.role = self.planner_b
        with self.assertRaises(ValidationError) as ctx:
            self.user_a.full_clean(exclude=["password"])
        self.assertIn("role", ctx.exception.message_dict)

    def test_user_role_tenant_mismatch_rejected_by_api(self):
        api = self.api(self.superuser)
        url = f"/api/team/members/{self.user_a.pk}/"

        bad = api.patch(url, {"role": self.planner_b.pk}, format="json")
        self.assertEqual(bad.status_code, 400, bad.content[:300])
        self.user_a.refresh_from_db()
        self.assertEqual(self.user_a.role_id, self.planner_a.pk)

        ok = api.patch(url, {"role": self.planner_a.pk}, format="json")
        self.assertEqual(ok.status_code, 200, ok.content[:300])

    # ---------------------------------------------- Project.client tenant invariant
    def test_project_client_tenant_matches_project_tenant(self):
        # Matching tenant: valid.
        valid = Project(
            tenant=self.tenant_a, code="CONS-OK", name="Valid project",
            client=self.client_a, created_by=self.user_a,
        )
        valid.full_clean()

        # Cross-tenant client: rejected by model validation.
        invalid = Project(
            tenant=self.tenant_a, code="CONS-BAD", name="Invalid project",
            client=self.client_b, created_by=self.user_a,
        )
        with self.assertRaises(ValidationError) as ctx:
            invalid.full_clean()
        self.assertIn("client", ctx.exception.message_dict)

    # ------------------------------------------------------- cross-tenant access
    def test_cross_tenant_project_access_denied(self):
        api_b = self.api(self.user_b)

        # Retrieve a tenant-A project as a tenant-B user -> 404.
        res = api_b.get(f"/api/projects/{self.project_a.code}/")
        self.assertEqual(res.status_code, 404, res.content[:300])
        self.assertNotIn(self.project_a.code, res.content.decode())

        # Detail actions also 404 (tenant-scoped queryset).
        for action in ("available-actions", "payments", "milestones", "tickets"):
            with self.subTest(action=action):
                res = api_b.get(f"/api/projects/{self.project_a.code}/{action}/")
                self.assertEqual(res.status_code, 404, res.content[:300])

        # List only contains tenant-B projects.
        res = api_b.get("/api/projects/")
        self.assertEqual(res.status_code, 200, res.content[:300])
        body = res.json()
        rows = body["results"] if isinstance(body, dict) else body
        codes = {row["code"] for row in rows}
        self.assertIn(self.project_b.code, codes)
        self.assertNotIn(self.project_a.code, codes)

        # Tenant-A user still sees own project.
        res_a = self.api(self.user_a).get(f"/api/projects/{self.project_a.code}/")
        self.assertEqual(res_a.status_code, 200, res_a.content[:300])

    def test_portal_client_cannot_see_other_clients_projects(self):
        tokens = create_client_tokens(self.client_a)
        portal = APIClient()
        portal.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

        res = portal.get("/api/portal/projects/")
        self.assertEqual(res.status_code, 200, res.content[:300])
        body = res.json()
        rows = body["results"] if isinstance(body, dict) else body
        codes = {row["code"] for row in rows}
        self.assertEqual(codes, {self.project_a.code})

        # Another client in the same tenant is not visible.
        res = portal.get(f"/api/portal/projects/{self.project_a2.code}/")
        self.assertEqual(res.status_code, 404, res.content[:300])
        # Another tenant's client is not visible either.
        res = portal.get(f"/api/portal/projects/{self.project_b.code}/")
        self.assertEqual(res.status_code, 404, res.content[:300])

    # ---------------------------------------------------- workflow fail-closed
    def test_workflow_access_fail_closed_for_missing_tenant(self):
        tenantless = User.objects.create_user(
            username="cons-notenant", email="cons-notenant@test.local", password="x",
            tenant=None, role=None,
        )

        self.assertFalse(_can_access_tenant(self.project_a, tenantless))
        self.assertFalse(_can_access_tenant(self.project_a, self.user_b))
        self.assertTrue(_can_access_tenant(self.project_a, self.user_a))
        self.assertTrue(_can_access_tenant(self.project_a, self.superuser))

        with self.assertRaises(WorkflowError):
            transition(self.project_a, "submit", tenantless)
        with self.assertRaises(WorkflowError):
            transition(self.project_a, "submit", self.user_b)
        self.assertEqual(available_actions(self.project_a, tenantless), [])

        # Tenant-less actor can never mutate the project.
        self.project_a.refresh_from_db()
        self.assertEqual(self.project_a.status, Project.Status.PUBLISHED)

    def test_workflow_ticket_uses_project_tenant(self):
        ticket = Ticket.objects.create(
            project=self.project_a, source=Ticket.Source.INTERNAL,
            subject="S", body="B", created_by=self.user_a,
        )
        self.assertTrue(_can_access_tenant(ticket, self.user_a))
        self.assertFalse(_can_access_tenant(ticket, self.user_b))

    def test_workflow_transition_superuser_without_tenant_allowed(self):
        root = User.objects.create_user(
            username="cons-global-root", email="cons-global-root@test.local", password="x",
            tenant=None, is_superuser=True, is_staff=True,
        )
        project = Project.objects.create(
            tenant=self.tenant_a, code="CONS-WF", name="Workflow project",
            client=self.client_a, created_by=self.user_a,
        )
        log = transition(project, "submit", root)
        self.assertEqual(log.to_state, "pending_pm")

    # ------------------------------------------------ RoleViewSet create fix
    def test_role_create_api_works(self):
        r = self.api(self.superuser).post("/api/roles/", {
            "name": "Test Role", "code": "test_role",
            "can_view_all_projects": True,
        }, format="json")
        self.assertEqual(r.status_code, 201, r.content[:300])
        role = Role.objects.get(code="test_role")
        self.assertEqual(role.tenant_id, self.tenant_a.pk)
        self.assertTrue(role.can_view_all_projects)
