from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from io import StringIO
from rest_framework.test import APIClient

from apps.crm.models import Lead
from apps.projects.models import Document, Milestone, Payment, Project, Ticket
from core.client_auth import create_client_tokens
from core.models import AuditLog, Client, Role, Tenant

User = get_user_model()


class PatchRegressionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_workflows", verbosity=0, stdout=StringIO())

        cls.brd = Tenant.objects.create(code="BRD", name="Bordeou")
        cls.pts = Tenant.objects.create(code="PTS", name="PTS Client Tenant")
        cls.role_planner = Role.objects.get_or_create(tenant=cls.brd, code="planner", defaults={"name":"Planner"})[0]
        cls.role_client = Role.objects.get_or_create(tenant=cls.pts, code="client", defaults={"name":"Client"})[0]
        cls.role_other = Role.objects.get_or_create(tenant=cls.brd, code="other", defaults={"name":"Other"})[0]
        cls.role_accountant = Role.objects.get_or_create(tenant=cls.brd, code="accountant", defaults={"name":"Accountant","can_view_all_money":True})[0]
        cls.planner = User.objects.create_user(email="planner@test.local", username="planner", password="x", tenant=cls.brd, role=cls.role_planner)
        cls.client_user = User.objects.create_user(email="cuser@test.local", username="cuser", password="x", tenant=cls.pts, role=cls.role_client)
        cls.other = User.objects.create_user(email="other@test.local", username="other", password="x", tenant=cls.brd, role=cls.role_other)
        cls.accountant = User.objects.create_user(email="acc@test.local", username="acc", password="x", tenant=cls.brd, role=cls.role_accountant)
        cls.superuser = User.objects.create_user(email="root@test.local", username="root", password="x", tenant=cls.brd, is_superuser=True, is_staff=True)
        cls.login_user = User.objects.create_user(email="login@test.local", username="loginuser", password="Test@12345", tenant=cls.brd, role=cls.role_planner)
        cls.client1 = Client.objects.create(tenant=cls.brd, full_name="C1", company_name="Co1", email="c1@test.local", is_active=True)
        cls.client2 = Client.objects.create(tenant=cls.brd, full_name="C2", company_name="Co2", email="c2@test.local", is_active=True)

    def setUp(self):
        self.draft = Project.objects.create(tenant=self.brd, code="REG-DRAFT", name="Draft", client=self.client1, created_by=self.planner, status=Project.Status.DRAFT)
        self.pub1 = Project.objects.create(tenant=self.brd, code="REG-PUB1", name="Pub1", client=self.client1, created_by=self.planner, status=Project.Status.PUBLISHED)
        self.pub2 = Project.objects.create(tenant=self.brd, code="REG-PUB2", name="Pub2", client=self.client2, created_by=self.planner, status=Project.Status.PUBLISHED)

    def api(self, user):
        c = APIClient()
        c.force_authenticate(user=user)
        return c

    def test_project_detail_counts_ok(self):
        Milestone.objects.create(project=self.draft, name="M1")
        Payment.objects.create(project=self.draft, amount=Decimal("100"))
        Document.objects.create(project=self.draft, name="D1", visibility="client")
        Ticket.objects.create(project=self.draft, source="internal", subject="S", body="B", created_by=self.planner)
        r = self.api(self.planner).get("/api/projects/REG-DRAFT/")
        self.assertEqual(r.status_code, 200, r.content)
        j = r.json()
        self.assertEqual(j["milestones_count"], 1)
        self.assertEqual(j["payments_count"], 1)
        self.assertEqual(j["documents_client_count"], 1)
        self.assertEqual(j["tickets_count"], 1)
        self.assertIn("overall_progress", j)

    def test_available_actions_superuser(self):
        r = self.api(self.superuser).get("/api/projects/REG-DRAFT/available-actions/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn("submit", r.json()["actions"])

    def test_user_with_role_client_cannot_access_portal(self):
        """Option B: User with role=client is REJECTED from portal.
        Portal requires Client JWT, not User JWT."""
        r = self.api(self.client_user).get("/api/portal/projects/")
        self.assertEqual(r.status_code, 403, r.content)

    def test_portal_jwt_scoped_to_own_client_and_creates_ticket(self):
        tokens = create_client_tokens(self.client2)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        r = c.get("/api/portal/projects/")
        self.assertEqual(r.status_code, 200, r.content)
        codes = [p["code"] for p in r.json()["results"]]
        self.assertEqual(codes, ["REG-PUB2"])
        r = c.post("/api/portal/projects/REG-PUB2/tickets/", {"subject": "Q", "body": "B"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        t = Ticket.objects.get(id=r.json()["id"])
        self.assertEqual(t.created_by_client_id, self.client2.id)

    def test_user_with_role_client_cannot_create_portal_ticket(self):
        """Option B: User with role=client cannot create portal tickets."""
        r = self.api(self.client_user).post(
            "/api/portal/projects/REG-PUB1/tickets/",
            {"subject": "Q", "body": "B"},
            format="json",
        )
        self.assertEqual(r.status_code, 403, r.content)

    def test_lead_create_ignores_project_fields_but_patch_keeps_them(self):
        c = self.api(self.planner)
        r = c.post("/api/crm/leads/", {
            "title": "New", "contact_name": "X", "phone": "09120000000",
            "contract_number": "NO-1", "progress_percent": 55,
            "start_date": "2026-01-01", "end_date": "2026-12-31",
        }, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        lead = Lead.objects.get(id=r.json()["id"])
        self.assertEqual(lead.contract_number, "")
        self.assertEqual(lead.progress_percent, 0)
        self.assertIsNone(lead.start_date)
        self.assertIsNone(lead.end_date)
        r = c.patch(f"/api/crm/leads/{lead.id}/", {"contract_number": "NO-1", "progress_percent": 55, "start_date": "2026-01-01", "end_date": "2026-12-31"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        lead.refresh_from_db()
        self.assertEqual(lead.contract_number, "NO-1")
        self.assertEqual(lead.progress_percent, 55)
        self.assertIsNotNone(lead.start_date)

    def test_rbac_low_role_blocked_and_accountant_allowed(self):
        other = self.api(self.other)
        self.assertEqual(other.get("/api/team/members/").status_code, 403)
        self.assertEqual(other.get("/api/projects/REG-DRAFT/payments/").status_code, 403)
        self.assertEqual(other.put("/api/currency-rate/", {"usd_free": 1, "usd_exchange": 1}, format="json").status_code, 403)
        self.assertEqual(other.patch("/api/tenant/branding/", {"primary_color": "#000000"}, format="json").status_code, 403)
        acc = self.api(self.accountant)
        self.assertEqual(acc.get("/api/projects/REG-DRAFT/payments/").status_code, 200)
        self.assertEqual(acc.put("/api/currency-rate/", {"usd_free": 100, "usd_exchange": 90}, format="json").status_code, 200)

    def test_login_writes_audit_log(self):
        c = APIClient()
        r = c.post("/api/token/", {"email": "login@test.local", "password": "Test@12345"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(AuditLog.objects.filter(action="login", actor_email="login@test.local").exists())
