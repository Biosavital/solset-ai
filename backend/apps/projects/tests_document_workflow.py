"""R0-12: Document status workflow, endpoint and portal visibility tests."""
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.projects.models import Project, Document
from apps.workflow.models import Workflow, WorkflowLog
from core.client_auth import create_client_tokens
from core.models import Client, Role, Tenant, User


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class DocumentWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(code="DW-T1", name="Document Workflow T1")
        cls.other_tenant = Tenant.objects.create(code="DW-T2", name="Document Workflow T2")

        cls.planner_role = Role.objects.get(tenant=cls.tenant, code="planner")
        cls.pm_role = Role.objects.get(tenant=cls.tenant, code="project_manager")
        cls.pmo_role = Role.objects.get(tenant=cls.tenant, code="pmo")
        cls.accountant_role = Role.objects.get(tenant=cls.tenant, code="accountant")
        cls.other_pm_role = Role.objects.get(tenant=cls.other_tenant, code="project_manager")
        cls.client_role, _ = Role.objects.update_or_create(
            tenant=cls.tenant, code="client", defaults={"name": "Client"},
        )

        cls.planner = User.objects.create_user(
            username="dw-planner", email="dw-planner@test.local", password="x",
            tenant=cls.tenant, role=cls.planner_role,
        )
        cls.pm = User.objects.create_user(
            username="dw-pm", email="dw-pm@test.local", password="x",
            tenant=cls.tenant, role=cls.pm_role,
        )
        cls.pmo = User.objects.create_user(
            username="dw-pmo", email="dw-pmo@test.local", password="x",
            tenant=cls.tenant, role=cls.pmo_role,
        )
        cls.accountant = User.objects.create_user(
            username="dw-acc", email="dw-acc@test.local", password="x",
            tenant=cls.tenant, role=cls.accountant_role,
        )
        cls.client_user = User.objects.create_user(
            username="dw-client-user", email="dw-client-user@test.local", password="x",
            tenant=cls.tenant, role=cls.client_role,
        )
        cls.other_pm = User.objects.create_user(
            username="dw-other-pm", email="dw-other-pm@test.local", password="x",
            tenant=cls.other_tenant, role=cls.other_pm_role,
        )
        cls.no_tenant_user = User.objects.create_user(
            username="dw-no-tenant", email="dw-no-tenant@test.local", password="x",
            tenant=None, role=cls.planner_role,
        )

        cls.client_obj = Client.objects.create(
            tenant=cls.tenant, full_name="Client", company_name="Client Co",
            email="dw-client@test.local",
        )
        cls.other_client = Client.objects.create(
            tenant=cls.other_tenant, full_name="Other Client", company_name="Other Co",
            email="dw-other-client@test.local",
        )
        cls.project = Project.objects.create(
            tenant=cls.tenant, code="DW-P1", name="Document Project",
            client=cls.client_obj, created_by=cls.planner,
            status=Project.Status.PUBLISHED,
        )
        cls.other_project = Project.objects.create(
            tenant=cls.other_tenant, code="DW-P2", name="Other Project",
            client=cls.other_client, created_by=cls.other_pm,
            status=Project.Status.PUBLISHED,
        )

    def setUp(self):
        self.document = Document.objects.create(
            project=self.project, name="Workflow Doc",
            visibility=Document.Visibility.INTERNAL,
        )

    def api(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def logs(self, doc=None):
        doc = doc or self.document
        return WorkflowLog.objects.filter(
            entity_type="document", entity_id=str(doc.id)
        )

    def test_status_choices_match_workflow_and_default_is_draft(self):
        wf = Workflow.objects.get(
            entity_type="document", tenant__isnull=True, is_active=True
        )
        self.assertEqual(
            list(Document.Status.values),
            [s["code"] for s in wf.states],
        )
        self.assertEqual(self.document.status, Document.Status.DRAFT)
        self.assertEqual(Document._meta.get_field("status").default, "draft")

    def test_full_lifecycle_via_transition(self):
        r = self.api(self.planner).post(
            f"/api/documents/{self.document.id}/transition/",
            {"action": "submit"}, format="json",
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["document"]["status"], "pending_pm")

        r = self.api(self.pm).post(
            f"/api/documents/{self.document.id}/transition/",
            {"action": "approve_pm"}, format="json",
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["document"]["status"], "pending_pmo")

        r = self.api(self.pmo).post(
            f"/api/documents/{self.document.id}/transition/",
            {"action": "approve_pmo"}, format="json",
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["document"]["status"], "approved")

        r = self.api(self.pmo).post(
            f"/api/documents/{self.document.id}/transition/",
            {"action": "publish"}, format="json",
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["document"]["status"], "published")

        self.document.refresh_from_db()
        self.assertEqual(self.document.status, Document.Status.PUBLISHED)
        logs = list(self.logs().order_by("id"))
        self.assertEqual(
            [log.action for log in logs],
            ["submit", "approve_pm", "approve_pmo", "publish"],
        )
        self.assertEqual(logs[-1].to_state, "published")

    def test_reject_pm_with_reason_returns_to_draft(self):
        self.api(self.planner).post(
            f"/api/documents/{self.document.id}/transition/",
            {"action": "submit"}, format="json",
        )
        r = self.api(self.pm).post(
            f"/api/documents/{self.document.id}/transition/",
            {"action": "reject_pm", "reason": "Fix section 2"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.document.refresh_from_db()
        self.assertEqual(self.document.status, Document.Status.DRAFT)
        log = self.logs().order_by("-id").first()
        self.assertEqual(log.action, "reject_pm")
        self.assertEqual(log.reason, "Fix section 2")
        self.assertEqual(log.to_state, "draft")

    def test_reject_without_reason_returns_400_and_changes_nothing(self):
        self.api(self.planner).post(
            f"/api/documents/{self.document.id}/transition/",
            {"action": "submit"}, format="json",
        )
        before = self.logs().count()
        r = self.api(self.pm).post(
            f"/api/documents/{self.document.id}/transition/",
            {"action": "reject_pm"}, format="json",
        )
        self.assertEqual(r.status_code, 400)
        self.assertIn("Reason is required", r.json()["detail"])
        self.document.refresh_from_db()
        self.assertEqual(self.document.status, Document.Status.PENDING_PM)
        self.assertEqual(self.logs().count(), before)

    def test_forbidden_role_returns_400_and_changes_nothing(self):
        self.api(self.planner).post(
            f"/api/documents/{self.document.id}/transition/",
            {"action": "submit"}, format="json",
        )
        before = self.logs().count()
        r = self.api(self.planner).post(
            f"/api/documents/{self.document.id}/transition/",
            {"action": "approve_pm"}, format="json",
        )
        self.assertEqual(r.status_code, 400)
        self.document.refresh_from_db()
        self.assertEqual(self.document.status, Document.Status.PENDING_PM)
        self.assertEqual(self.logs().count(), before)

    def test_invalid_action_returns_400(self):
        r = self.api(self.pm).post(
            f"/api/documents/{self.document.id}/transition/",
            {"action": "approve_pm"}, format="json",
        )
        self.assertEqual(r.status_code, 400)
        self.document.refresh_from_db()
        self.assertEqual(self.document.status, Document.Status.DRAFT)
        self.assertEqual(self.logs().count(), 0)

    def test_cross_tenant_transition_returns_404(self):
        r = self.api(self.other_pm).post(
            f"/api/documents/{self.document.id}/transition/",
            {"action": "submit"}, format="json",
        )
        self.assertEqual(r.status_code, 404)
        self.document.refresh_from_db()
        self.assertEqual(self.document.status, Document.Status.DRAFT)
        self.assertEqual(self.logs().count(), 0)

    def test_available_actions_reflect_state_and_role(self):
        r = self.api(self.planner).get(
            f"/api/documents/{self.document.id}/available-actions/"
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["actions"], ["submit"])
        self.assertEqual(r.json()["preview"], {"submit": "pending_pm"})

        r = self.api(self.accountant).get(
            f"/api/documents/{self.document.id}/available-actions/"
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["actions"], [])

    def _list_results(self, response):
        data = response.json()
        return data if isinstance(data, list) else data.get("results", [])

    def test_document_list_is_tenant_scoped_and_missing_tenant_is_empty(self):
        other_doc = Document.objects.create(
            project=self.other_project, name="Other Tenant Doc",
        )

        r = self.api(self.planner).get("/api/documents/")
        self.assertEqual(r.status_code, 200)
        ids = [d["id"] for d in self._list_results(r)]
        self.assertIn(self.document.id, ids)
        self.assertNotIn(other_doc.id, ids)

        r = self.api(self.no_tenant_user).get("/api/documents/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self._list_results(r), [])

    def test_non_internal_role_cannot_access_documents(self):
        r = self.api(self.client_user).get("/api/documents/")
        self.assertEqual(r.status_code, 403)
        r = self.api(self.client_user).post(
            f"/api/documents/{self.document.id}/transition/",
            {"action": "submit"}, format="json",
        )
        self.assertEqual(r.status_code, 403)

    def test_portal_documents_only_published_client_visible(self):
        Document.objects.create(
            project=self.project, name="pub-client",
            visibility=Document.Visibility.CLIENT, status=Document.Status.PUBLISHED,
        )
        Document.objects.create(
            project=self.project, name="draft-client",
            visibility=Document.Visibility.CLIENT, status=Document.Status.DRAFT,
        )
        Document.objects.create(
            project=self.project, name="pub-internal",
            visibility=Document.Visibility.INTERNAL, status=Document.Status.PUBLISHED,
        )

        tokens = create_client_tokens(self.client_obj)
        portal = APIClient()
        portal.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

        r = portal.get(f"/api/portal/projects/{self.project.code}/documents/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual([d["name"] for d in r.json()], ["pub-client"])

        detail = portal.get(f"/api/portal/projects/{self.project.code}/")
        self.assertEqual(detail.status_code, 200, detail.content)
        self.assertEqual(detail.json()["documents_count"], 1)
        self.assertEqual(detail.json()["documents_client_count"], 1)
