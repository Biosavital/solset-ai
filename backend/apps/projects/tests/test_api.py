from django.test import TestCase
from rest_framework.test import APIClient
from core.client_auth import create_client_tokens
from django.contrib.auth import get_user_model

from core.models import Tenant, Role, Client
from apps.projects.models import Project, Document
from apps.workflow.models import WorkflowLog
from django.core.management import call_command
from io import StringIO

User = get_user_model()


class BaseProjectTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Seed global workflow definitions (project/document/ticket/meeting)
        call_command("seed_workflows", verbosity=0, stdout=StringIO())

        cls.brd = Tenant.objects.create(code="BRD", name="Bordeou")
        cls.pts = Tenant.objects.create(code="PTS", name="PTS")

        cls.role_planner, _ = Role.objects.update_or_create(
            tenant=cls.brd, code="planner", defaults={"name": "Planner"}
        )
        cls.role_pm, _ = Role.objects.update_or_create(
            tenant=cls.brd, code="project_manager", defaults={"name": "PM"}
        )
        cls.role_pmo, _ = Role.objects.update_or_create(
            tenant=cls.brd, code="pmo", defaults={"name": "PMO"}
        )
        cls.role_client, _ = Role.objects.update_or_create(
            tenant=cls.pts, code="client", defaults={"name": "Client"}
        )

        cls.user_planner = User.objects.create_user(
            email="t_planner@test.local",
            username="t_planner",
            password="x",
            tenant=cls.brd,
            role=cls.role_planner,
        )
        cls.user_pm = User.objects.create_user(
            email="t_pm@test.local",
            username="t_pm",
            password="x",
            tenant=cls.brd,
            role=cls.role_pm,
        )
        cls.user_pmo = User.objects.create_user(
            email="t_pmo@test.local",
            username="t_pmo",
            password="x",
            tenant=cls.brd,
            role=cls.role_pmo,
        )
        cls.user_client = User.objects.create_user(
            email="t_client@test.local",
            username="t_client",
            password="x",
            tenant=cls.pts,
            role=cls.role_client,
        )

        cls.client_obj = Client.objects.create(
            tenant=cls.brd,
            full_name="Test Client",
            company_name="Test Co",
            email="tc@test.local",
        )

    def setUp(self):
        self.project = Project.objects.create(
            tenant=self.brd,
            code="TEST-DRAFT",
            name="Test Project",
            client=self.client_obj,
            created_by=self.user_planner,
            status=Project.Status.DRAFT,
        )

    def api(self, user):
        c = APIClient()
        c.force_authenticate(user=user)
        return c

    def api_client(self, client):
        c = APIClient()
        tokens = create_client_tokens(client)
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        return c


class WorkflowTests(BaseProjectTest):
    def test_submit_planner_ok(self):
        c = self.api(self.user_planner)
        r = c.post("/api/projects/TEST-DRAFT/transition/", {"action": "submit"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "pending_pm")

    def test_full_flow(self):
        c = self.api(self.user_planner)
        c.post("/api/projects/TEST-DRAFT/transition/", {"action": "submit"}, format="json")

        c = self.api(self.user_pm)
        r = c.post("/api/projects/TEST-DRAFT/transition/", {"action": "approve_pm"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)

        c = self.api(self.user_pmo)
        r = c.post("/api/projects/TEST-DRAFT/transition/", {"action": "approve_pmo"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)

        r = c.post("/api/projects/TEST-DRAFT/transition/", {"action": "publish"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)

        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "published")
        self.assertEqual(
            WorkflowLog.objects.filter(
                entity_type="project", entity_id=str(self.project.pk)
            ).count(),
            4,
        )

    def test_wrong_role_for_submit(self):
        c = self.api(self.user_pm)
        r = c.post("/api/projects/TEST-DRAFT/transition/", {"action": "submit"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_invalid_state(self):
        c = self.api(self.user_pm)
        r = c.post("/api/projects/TEST-DRAFT/transition/", {"action": "approve_pm"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_reject_pm_requires_reason(self):
        c = self.api(self.user_planner)
        c.post("/api/projects/TEST-DRAFT/transition/", {"action": "submit"}, format="json")

        c = self.api(self.user_pm)
        r = c.post("/api/projects/TEST-DRAFT/transition/", {"action": "reject_pm"}, format="json")
        self.assertEqual(r.status_code, 400)

        r = c.post(
            "/api/projects/TEST-DRAFT/transition/",
            {"action": "reject_pm", "reason": "docs missing"},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "draft")

    def test_reject_pmo_requires_reason(self):
        c = self.api(self.user_planner)
        c.post("/api/projects/TEST-DRAFT/transition/", {"action": "submit"}, format="json")
        c = self.api(self.user_pm)
        c.post("/api/projects/TEST-DRAFT/transition/", {"action": "approve_pm"}, format="json")

        c = self.api(self.user_pmo)
        r = c.post("/api/projects/TEST-DRAFT/transition/", {"action": "reject_pmo"}, format="json")
        self.assertEqual(r.status_code, 400)

        r = c.post(
            "/api/projects/TEST-DRAFT/transition/",
            {"action": "reject_pmo", "reason": "not yet"},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "draft")


class PermissionTests(BaseProjectTest):
    def test_internal_can_list_projects(self):
        c = self.api(self.user_planner)
        r = c.get("/api/projects/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("results", r.json())
        codes = [p["code"] for p in r.json()["results"]]
        self.assertIn("TEST-DRAFT", codes)

    def test_client_cannot_access_internal(self):
        c = self.api(self.user_client)
        r = c.get("/api/projects/")
        self.assertEqual(r.status_code, 403)

    def test_internal_cannot_access_portal(self):
        c = self.api(self.user_planner)
        r = c.get("/api/portal/projects/")
        self.assertEqual(r.status_code, 403)

    def test_client_can_access_portal_only_for_published(self):
        self.project.status = "published"
        self.project.save()
        c = self.api_client(self.project.client)
        r = c.get("/api/portal/projects/")
        self.assertEqual(r.status_code, 200)
        codes = [p["code"] for p in r.json()["results"]]
        self.assertIn("TEST-DRAFT", codes)

    def test_client_cannot_see_draft_in_portal(self):
        c = self.api_client(self.project.client)
        r = c.get("/api/portal/projects/")
        self.assertEqual(r.status_code, 200)
        codes = [p["code"] for p in r.json()["results"]]
        self.assertNotIn("TEST-DRAFT", codes)


class DocumentVisibilityTests(BaseProjectTest):
    def test_internal_sees_all_docs(self):
        Document.objects.create(project=self.project, name="int-doc", visibility="internal")
        Document.objects.create(project=self.project, name="cli-doc", visibility="client")
        c = self.api(self.user_planner)
        r = c.get("/api/projects/TEST-DRAFT/documents/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.json()), 2)

    def test_portal_sees_only_client_docs(self):
        self.project.status = "published"
        self.project.save()
        Document.objects.create(project=self.project, name="int-doc", visibility="internal", status="published")
        Document.objects.create(project=self.project, name="cli-doc", visibility="client", status="published")
        Document.objects.create(project=self.project, name="draft-doc", visibility="client", status="draft")
        c = self.api_client(self.project.client)
        r = c.get("/api/portal/projects/TEST-DRAFT/documents/")
        self.assertEqual(r.status_code, 200)
        names = [d["name"] for d in r.json()]
        self.assertEqual(names, ["cli-doc"])


class TicketTests(BaseProjectTest):
    def test_internal_creates_ticket(self):
        c = self.api(self.user_planner)
        r = c.post(
            "/api/projects/TEST-DRAFT/tickets/",
            {"subject": "Test ticket", "body": "Body here"},
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["source"], "internal")

    def test_client_creates_ticket(self):
        self.project.status = "published"
        self.project.save()
        c = self.api_client(self.project.client)
        r = c.post(
            "/api/portal/projects/TEST-DRAFT/tickets/",
            {"subject": "Client Q", "body": "Question about timeline"},
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["source"], "client")

    def test_ticket_requires_subject_and_body(self):
        c = self.api(self.user_planner)
        r = c.post("/api/projects/TEST-DRAFT/tickets/", {}, format="json")
        self.assertEqual(r.status_code, 400)
