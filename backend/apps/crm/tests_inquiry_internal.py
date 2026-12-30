"""DEV-04: Internal PublicInquiry management, triage and conversion tests."""
from decimal import Decimal
from unittest.mock import patch

from django.db import DatabaseError
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.crm.models import InquirySite, Lead, PublicInquiry
from core.models import AuditLog, Plan, Role, Tenant, User


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class InquiryInternalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(code="I1", name="Inquiry Tenant One")
        cls.other_tenant = Tenant.objects.create(code="I2", name="Inquiry Tenant Two")

        sales_role = Role.objects.get(tenant=cls.tenant, code="sales")
        pm_role = Role.objects.get(tenant=cls.tenant, code="project_manager")
        accountant_role = Role.objects.get(tenant=cls.tenant, code="accountant")
        other_sales_role = Role.objects.get(tenant=cls.other_tenant, code="sales")
        cls.editor_role = Role.objects.create(
            tenant=cls.tenant,
            code="editor_only",
            name="Editor Only",
            can_view_all_projects=True,
            can_create_project=False,
            can_edit_project=True,
        )

        cls.sales = User.objects.create_user(
            username="inq-sales", email="inq-sales@test.local", password="x",
            tenant=cls.tenant, role=sales_role,
        )
        cls.pm = User.objects.create_user(
            username="inq-pm", email="inq-pm@test.local", password="x",
            tenant=cls.tenant, role=pm_role,
        )
        cls.accountant = User.objects.create_user(
            username="inq-accountant", email="inq-accountant@test.local", password="x",
            tenant=cls.tenant, role=accountant_role,
        )
        cls.editor = User.objects.create_user(
            username="inq-editor", email="inq-editor@test.local", password="x",
            tenant=cls.tenant, role=cls.editor_role,
        )
        cls.other_sales = User.objects.create_user(
            username="inq-other-sales", email="inq-other-sales@test.local", password="x",
            tenant=cls.other_tenant, role=other_sales_role,
        )
        cls.no_tenant = User.objects.create_user(
            username="inq-no-tenant", email="inq-no-tenant@test.local", password="x",
            tenant=None, role=None,
        )
        cls.superuser = User.objects.create_user(
            username="inq-root", email="inq-root@test.local", password="x",
            tenant=None, role=None, is_staff=True, is_superuser=True,
        )

    def setUp(self):
        self.inquiry = self.make_inquiry(title="Aggregate 100kW")

    def make_inquiry(self, **overrides):
        data = {
            "tenant": self.tenant,
            "full_name": "Sara Ahmadi",
            "email": "sara@example.com",
            "phone": "09121112233",
            "company": "Solar Co",
            "title": "Aggregate 100kW",
            "description": "Initial request description",
            "capacity_per_unit_kw": Decimal("10.00"),
            "unit_count": 10,
            "total_capacity_kw": Decimal("100.00"),
            "site_count": 1,
            "province": "تهران",
            "city": "تهران",
            "province_distribution": {"تهران": 10},
            "installation_type": "ground",
            "contract_type": "epc",
            "financing_type": "self",
            "consent_given": True,
            "consent_version": "v1.0",
            "consent_at": timezone.now(),
        }
        data.update(overrides)
        return PublicInquiry.objects.create(**data)

    def api(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def results(self, response):
        data = response.json()
        return data if isinstance(data, list) else data.get("results", [])

    # ----- Access -----

    def test_anonymous_access_rejected(self):
        anon = APIClient()
        r = anon.get("/api/crm/inquiries/")
        self.assertIn(r.status_code, (401, 403))
        r = anon.get(f"/api/crm/inquiries/{self.inquiry.id}/")
        self.assertIn(r.status_code, (401, 403))
        r = anon.patch(
            f"/api/crm/inquiries/{self.inquiry.id}/",
            {"status": "triaged"}, format="json",
        )
        self.assertIn(r.status_code, (401, 403))
        r = anon.post(
            f"/api/crm/inquiries/{self.inquiry.id}/convert/",
            {}, format="json",
        )
        self.assertIn(r.status_code, (401, 403))

    def test_list_is_tenant_scoped_and_cross_tenant_retrieve_404(self):
        other = self.make_inquiry(tenant=self.other_tenant, title="Other tenant")
        r = self.api(self.sales).get("/api/crm/inquiries/")
        self.assertEqual(r.status_code, 200)
        ids = [item["id"] for item in self.results(r)]
        self.assertIn(self.inquiry.id, ids)
        self.assertNotIn(other.id, ids)

        r = self.api(self.sales).get(f"/api/crm/inquiries/{other.id}/")
        self.assertEqual(r.status_code, 404)

    def test_superuser_sees_all_tenants(self):
        other = self.make_inquiry(tenant=self.other_tenant, title="Other tenant")
        r = self.api(self.superuser).get("/api/crm/inquiries/")
        self.assertEqual(r.status_code, 200)
        ids = {item["id"] for item in self.results(r)}
        self.assertEqual(ids, {self.inquiry.id, other.id})

    def test_user_without_tenant_gets_403(self):
        r = self.api(self.no_tenant).get("/api/crm/inquiries/")
        self.assertEqual(r.status_code, 403)

    def test_accountant_role_gets_403(self):
        api = self.api(self.accountant)
        self.assertEqual(api.get("/api/crm/inquiries/").status_code, 403)
        self.assertEqual(
            api.get(f"/api/crm/inquiries/{self.inquiry.id}/").status_code, 403
        )
        self.assertEqual(
            api.patch(
                f"/api/crm/inquiries/{self.inquiry.id}/",
                {"status": "triaged"}, format="json",
            ).status_code,
            403,
        )
        self.assertEqual(
            api.post(
                f"/api/crm/inquiries/{self.inquiry.id}/convert/",
                {}, format="json",
            ).status_code,
            403,
        )
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, PublicInquiry.Status.NEW)
        self.assertEqual(Lead.objects.count(), 0)

    def test_sales_can_list_and_retrieve(self):
        api = self.api(self.sales)
        r = api.get("/api/crm/inquiries/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(
            [item["id"] for item in self.results(r)], [self.inquiry.id]
        )
        r = api.get(f"/api/crm/inquiries/{self.inquiry.id}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["reference"], self.inquiry.reference)

    # ----- Triage -----

    def test_detail_includes_internal_fields_and_sites(self):
        InquirySite.objects.create(
            inquiry=self.inquiry,
            name="Roof A",
            province="تهران",
            city="تهران",
            unit_count=2,
            capacity_per_unit_kw=Decimal("20.00"),
        )
        r = self.api(self.sales).get(f"/api/crm/inquiries/{self.inquiry.id}/")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["email"], "sara@example.com")
        self.assertEqual(data["phone"], "09121112233")
        self.assertEqual(data["company"], "Solar Co")
        self.assertEqual(data["description"], "Initial request description")
        self.assertEqual(data["consent_version"], "v1.0")
        self.assertIn("admin_notes", data)
        self.assertEqual(len(data["sites"]), 1)
        self.assertEqual(data["sites"][0]["total_capacity_kw"], "40.00")

    def test_patch_triage_updates_and_audits(self):
        r = self.api(self.sales).patch(
            f"/api/crm/inquiries/{self.inquiry.id}/",
            {
                "status": "triaged",
                "assigned_to": self.sales.id,
                "admin_notes": "Call back tomorrow",
            },
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, PublicInquiry.Status.TRIAGED)
        self.assertEqual(self.inquiry.assigned_to_id, self.sales.id)
        self.assertEqual(self.inquiry.admin_notes, "Call back tomorrow")

        log = AuditLog.objects.get(
            model_name="PublicInquiry", object_id=self.inquiry.id, action="update"
        )
        self.assertEqual(log.tenant_id, self.tenant.id)
        self.assertEqual(log.actor_type, "user")
        self.assertEqual(log.actor_email, self.sales.email)
        self.assertEqual(log.changes["status"], "triaged")
        self.assertEqual(log.changes["assigned_to"], self.sales.id)
        self.assertTrue(log.changes["admin_notes_changed"])

    def test_patch_cannot_set_converted_or_new(self):
        api = self.api(self.sales)
        for value in ("converted", "new"):
            with self.subTest(status=value):
                r = api.patch(
                    f"/api/crm/inquiries/{self.inquiry.id}/",
                    {"status": value}, format="json",
                )
                self.assertEqual(r.status_code, 400)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, PublicInquiry.Status.NEW)

    def test_patch_cannot_assign_cross_tenant_user(self):
        r = self.api(self.sales).patch(
            f"/api/crm/inquiries/{self.inquiry.id}/",
            {"assigned_to": self.other_sales.id}, format="json",
        )
        self.assertEqual(r.status_code, 400)
        self.assertIn("assigned_to", r.json())
        self.inquiry.refresh_from_db()
        self.assertIsNone(self.inquiry.assigned_to_id)

    def test_filters_and_search(self):
        awaiting = self.make_inquiry(
            title="Roof farm",
            province="اصفهان",
            city="کاشان",
            status=PublicInquiry.Status.AWAITING_INFO,
            assigned_to=self.sales,
        )
        rejected = self.make_inquiry(
            title="Factory",
            province="فارس",
            city="شیراز",
            status=PublicInquiry.Status.REJECTED,
        )
        api = self.api(self.sales)
        base = "/api/crm/inquiries/"

        r = api.get(base, {"status": "awaiting_info"})
        self.assertEqual(
            [item["id"] for item in self.results(r)], [awaiting.id]
        )
        r = api.get(base, {"assigned_to": "me"})
        self.assertEqual(
            [item["id"] for item in self.results(r)], [awaiting.id]
        )
        r = api.get(base, {"assigned_to": "unassigned"})
        self.assertEqual(
            {item["id"] for item in self.results(r)},
            {self.inquiry.id, rejected.id},
        )
        r = api.get(base, {"search": "Roof"})
        self.assertEqual(
            [item["id"] for item in self.results(r)], [awaiting.id]
        )
        r = api.get(base, {"province": "فارس"})
        self.assertEqual(
            [item["id"] for item in self.results(r)], [rejected.id]
        )

    # ----- Conversion -----

    def test_conversion_creates_lead_maps_fields_and_updates_inquiry(self):
        InquirySite.objects.create(
            inquiry=self.inquiry,
            name="Site A",
            province="تهران",
            city="تهران",
            unit_count=4,
            capacity_per_unit_kw=Decimal("25.00"),
        )
        r = self.api(self.sales).post(
            f"/api/crm/inquiries/{self.inquiry.id}/convert/",
            {}, format="json",
        )
        self.assertEqual(r.status_code, 201, r.content)
        self.assertTrue(r.json()["created"])
        lead_id = r.json()["lead"]["id"]

        self.assertEqual(Lead.objects.count(), 1)
        lead = Lead.objects.get(pk=lead_id)
        self.assertEqual(lead.tenant_id, self.tenant.id)
        self.assertEqual(lead.title, self.inquiry.title)
        self.assertEqual(lead.contact_name, "Sara Ahmadi")
        self.assertEqual(lead.phone, "09121112233")
        self.assertEqual(lead.source, "public_inquiry")
        self.assertEqual(lead.status, "new")
        self.assertEqual(lead.owner_id, self.sales.id)
        self.assertIsNone(lead.client_id)
        self.assertTrue(lead.code.startswith("I1-LD-"))
        self.assertIn("sara@example.com", lead.notes)
        self.assertIn("Solar Co", lead.notes)
        self.assertIn("100.00", lead.notes)
        self.assertIn("تهران: 10", lead.notes)
        self.assertIn("v1.0", lead.notes)
        self.assertIn("Site A", lead.notes)

        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, PublicInquiry.Status.CONVERTED)
        self.assertEqual(self.inquiry.converted_lead_id, lead.id)
        self.assertEqual(self.inquiry.converted_by_id, self.sales.id)
        self.assertIsNotNone(self.inquiry.converted_at)

        lead_logs = AuditLog.objects.filter(
            model_name="Lead", object_id=lead.id, action="create"
        )
        self.assertGreaterEqual(lead_logs.count(), 1)
        self.assertTrue(
            lead_logs.filter(changes__public_inquiry_id=self.inquiry.id).exists()
        )

    def test_conversion_with_explicit_owner(self):
        r = self.api(self.sales).post(
            f"/api/crm/inquiries/{self.inquiry.id}/convert/",
            {"owner": self.pm.id}, format="json",
        )
        self.assertEqual(r.status_code, 201, r.content)
        lead = Lead.objects.get()
        self.assertEqual(lead.owner_id, self.pm.id)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.converted_by_id, self.sales.id)

    def test_conversion_is_idempotent(self):
        api = self.api(self.sales)
        url = f"/api/crm/inquiries/{self.inquiry.id}/convert/"
        first = api.post(url, {}, format="json")
        self.assertEqual(first.status_code, 201, first.content)
        lead_id = first.json()["lead"]["id"]
        audit_count = AuditLog.objects.count()

        second = api.post(url, {"owner": self.pm.id}, format="json")
        self.assertEqual(second.status_code, 200, second.content)
        self.assertFalse(second.json()["created"])
        self.assertEqual(second.json()["lead"]["id"], lead_id)
        self.assertEqual(Lead.objects.count(), 1)
        self.assertEqual(AuditLog.objects.count(), audit_count)

        lead = Lead.objects.get(pk=lead_id)
        self.assertEqual(lead.owner_id, self.sales.id)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.converted_by_id, self.sales.id)

    def test_conversion_requires_can_create_project(self):
        api = self.api(self.editor)
        self.assertEqual(api.get("/api/crm/inquiries/").status_code, 200)
        self.assertEqual(
            api.patch(
                f"/api/crm/inquiries/{self.inquiry.id}/",
                {"status": "triaged"}, format="json",
            ).status_code,
            200,
        )
        r = api.post(
            f"/api/crm/inquiries/{self.inquiry.id}/convert/",
            {}, format="json",
        )
        self.assertEqual(r.status_code, 403)
        self.assertEqual(Lead.objects.count(), 0)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, PublicInquiry.Status.TRIAGED)
        self.assertIsNone(self.inquiry.converted_lead_id)

    def test_conversion_blocked_for_rejected_and_spam(self):
        api = self.api(self.sales)
        url = f"/api/crm/inquiries/{self.inquiry.id}/convert/"
        for status_value in (
            PublicInquiry.Status.REJECTED, PublicInquiry.Status.SPAM,
        ):
            with self.subTest(status=status_value):
                PublicInquiry.objects.filter(pk=self.inquiry.pk).update(
                    status=status_value
                )
                r = api.post(url, {}, format="json")
                self.assertEqual(r.status_code, 400)
                self.inquiry.refresh_from_db()
                self.assertEqual(self.inquiry.status, status_value)
                self.assertIsNone(self.inquiry.converted_lead_id)
        self.assertEqual(Lead.objects.count(), 0)

    def test_conversion_respects_plan_limit_and_rolls_back(self):
        plan = Plan.objects.create(slug="tiny-inquiry", name="Tiny", max_leads=1)
        self.tenant.plan = plan
        self.tenant.save(update_fields=["plan"])
        Lead.objects.create(
            tenant=self.tenant, title="Existing", contact_name="X",
            phone="09120000000",
        )
        r = self.api(self.sales).post(
            f"/api/crm/inquiries/{self.inquiry.id}/convert/",
            {}, format="json",
        )
        self.assertEqual(r.status_code, 403)
        self.assertEqual(Lead.objects.filter(tenant=self.tenant).count(), 1)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, PublicInquiry.Status.NEW)
        self.assertIsNone(self.inquiry.converted_lead_id)

    def test_conversion_atomic_on_inquiry_save_failure(self):
        with patch.object(PublicInquiry, "save", side_effect=DatabaseError("boom")):
            with self.assertRaises(DatabaseError):
                self.api(self.sales).post(
                    f"/api/crm/inquiries/{self.inquiry.id}/convert/",
                    {}, format="json",
                )
        self.assertEqual(Lead.objects.count(), 0)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, PublicInquiry.Status.NEW)
        self.assertIsNone(self.inquiry.converted_lead_id)
        self.assertIsNone(self.inquiry.converted_by_id)
        self.assertFalse(
            AuditLog.objects.filter(model_name="Lead", action="create").exists()
        )

    def test_cross_tenant_patch_and_convert_return_404(self):
        api = self.api(self.other_sales)
        self.assertEqual(
            api.patch(
                f"/api/crm/inquiries/{self.inquiry.id}/",
                {"status": "triaged"}, format="json",
            ).status_code,
            404,
        )
        self.assertEqual(
            api.post(
                f"/api/crm/inquiries/{self.inquiry.id}/convert/",
                {}, format="json",
            ).status_code,
            404,
        )
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, PublicInquiry.Status.NEW)
        self.assertEqual(Lead.objects.count(), 0)
