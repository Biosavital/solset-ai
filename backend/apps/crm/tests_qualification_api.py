"""DEV-06: Qualification API tests (assessments, SLA, funnel, rulesets)."""
from copy import deepcopy
from datetime import timedelta
from decimal import Decimal

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from django.test import TestCase

from apps.crm.models import (
    InquirySite,
    Lead,
    PublicInquiry,
    QualificationAssessment,
    QualificationRuleSet,
)
from apps.crm.services.qualification import (
    DEFAULT_RULESET_CONFIG,
    assess_inquiry,
    create_ruleset_version,
)
from core.models import AuditLog, Role, Tenant, User


def config_variant(**overrides):
    config = deepcopy(DEFAULT_RULESET_CONFIG)
    config.update(overrides)
    return config


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class QualificationApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(code="QA", name="Qualification API Tenant")
        cls.other_tenant = Tenant.objects.create(code="QB", name="Other Qualification Tenant")

        sales_role = Role.objects.get(tenant=cls.tenant, code="sales")
        pm_role = Role.objects.get(tenant=cls.tenant, code="project_manager")
        accountant_role = Role.objects.get(tenant=cls.tenant, code="accountant")
        ceo_role = Role.objects.get(tenant=cls.tenant, code="ceo")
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
            username="qa-sales", email="qa-sales@test.local", password="x",
            tenant=cls.tenant, role=sales_role,
        )
        cls.pm = User.objects.create_user(
            username="qa-pm", email="qa-pm@test.local", password="x",
            tenant=cls.tenant, role=pm_role,
        )
        cls.accountant = User.objects.create_user(
            username="qa-accountant", email="qa-accountant@test.local", password="x",
            tenant=cls.tenant, role=accountant_role,
        )
        cls.ceo = User.objects.create_user(
            username="qa-ceo", email="qa-ceo@test.local", password="x",
            tenant=cls.tenant, role=ceo_role,
        )
        cls.editor = User.objects.create_user(
            username="qa-editor", email="qa-editor@test.local", password="x",
            tenant=cls.tenant, role=cls.editor_role,
        )
        cls.other_sales = User.objects.create_user(
            username="qa-other-sales", email="qa-other-sales@test.local", password="x",
            tenant=cls.other_tenant, role=other_sales_role,
        )
        cls.no_tenant = User.objects.create_user(
            username="qa-no-tenant", email="qa-no-tenant@test.local", password="x",
            tenant=None, role=None,
        )
        cls.superuser = User.objects.create_user(
            username="qa-root", email="qa-root@test.local", password="x",
            tenant=None, role=None, is_staff=True, is_superuser=True,
        )

    # ------------------------------------------------------------------ helpers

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
            "province": "Tehran",
            "city": "Tehran",
            "province_distribution": {"Tehran": 10},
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

    def assess(self, inquiry, user=None, **payload):
        return self.api(user or self.sales).post(
            f"/api/crm/inquiries/{inquiry.id}/assess/",
            payload, format="json",
        )

    def ruleset_payload(self, **overrides):
        return {"name": "Variant", "config": config_variant(**overrides)}

    # ------------------------------------------- 1-6 permissions and tenancy

    def test_01_anonymous_denied(self):
        inquiry = self.make_inquiry()
        anon = APIClient()
        self.assertIn(anon.get("/api/crm/inquiries/").status_code, (401, 403))
        self.assertIn(
            anon.post(f"/api/crm/inquiries/{inquiry.id}/assess/", {}, format="json").status_code,
            (401, 403),
        )
        self.assertIn(anon.get("/api/crm/inquiries/funnel/").status_code, (401, 403))
        self.assertIn(anon.get("/api/crm/qualification-rulesets/").status_code, (401, 403))
        self.assertIn(
            anon.post("/api/crm/qualification-rulesets/", self.ruleset_payload(), format="json").status_code,
            (401, 403),
        )
        self.assertEqual(QualificationAssessment.objects.count(), 0)

    def test_02_accountant_denied_on_inquiry_actions_but_can_read_rulesets(self):
        inquiry = self.make_inquiry()
        client = self.api(self.accountant)
        self.assertEqual(client.get("/api/crm/inquiries/").status_code, 403)
        self.assertEqual(client.get(f"/api/crm/inquiries/{inquiry.id}/").status_code, 403)
        self.assertEqual(
            client.post(f"/api/crm/inquiries/{inquiry.id}/assess/", {}, format="json").status_code,
            403,
        )
        self.assertEqual(client.get("/api/crm/inquiries/funnel/").status_code, 403)
        self.assertEqual(
            client.post("/api/crm/inquiries/bulk-assess/", {}, format="json").status_code, 403
        )
        self.assertEqual(client.get("/api/crm/qualification-rulesets/").status_code, 200)
        self.assertEqual(
            client.post("/api/crm/qualification-rulesets/", self.ruleset_payload(), format="json").status_code,
            403,
        )
        self.assertEqual(QualificationAssessment.objects.count(), 0)

    def test_03_no_tenant_denied(self):
        inquiry = self.make_inquiry()
        client = self.api(self.no_tenant)
        self.assertEqual(client.get("/api/crm/inquiries/").status_code, 403)
        self.assertEqual(
            client.post(f"/api/crm/inquiries/{inquiry.id}/assess/", {}, format="json").status_code,
            403,
        )
        self.assertEqual(client.get("/api/crm/inquiries/funnel/").status_code, 403)
        self.assertEqual(client.get("/api/crm/qualification-rulesets/").status_code, 403)
        self.assertEqual(
            client.post("/api/crm/qualification-rulesets/", self.ruleset_payload(), format="json").status_code,
            403,
        )
        self.assertEqual(QualificationAssessment.objects.count(), 0)

    def test_04_cross_tenant_isolation_and_global_rulesets(self):
        own = self.make_inquiry()
        other = self.make_inquiry(tenant=self.other_tenant, title="Other tenant")
        r = self.assess(other, user=self.sales)
        self.assertEqual(r.status_code, 404)
        self.assertEqual(QualificationAssessment.objects.count(), 0)

        r = self.assess(own, user=self.sales)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["assessment"]["inquiry_reference"], own.reference)

        funnel = self.api(self.sales).get("/api/crm/inquiries/funnel/")
        self.assertEqual(funnel.status_code, 200)
        self.assertEqual(funnel.json()["total_count"], 1)
        self.assertEqual(funnel.json()["stages"]["requested"]["count"], 1)

        # Superuser sees both tenants.
        root_funnel = self.api(self.superuser).get("/api/crm/inquiries/funnel/").json()
        self.assertEqual(root_funnel["total_count"], 2)

        # Bulk-assess on a foreign id is reported skipped, never leaked.
        bulk = self.api(self.sales).post(
            "/api/crm/inquiries/bulk-assess/", {"ids": [other.id]}, format="json"
        )
        self.assertEqual(bulk.status_code, 200)
        self.assertEqual(bulk.json()["assessed"], 0)
        self.assertEqual(bulk.json()["skipped"], [{"id": other.id, "reason": "not_found"}])
        other.refresh_from_db()
        self.assertEqual(other.qualification_status, "unassessed")

        # Global rulesets are readable by both tenants.
        self.assertEqual(self.api(self.other_sales).get("/api/crm/qualification-rulesets/").status_code, 200)

    def test_05_editor_and_sales_can_assess_but_cannot_create_ruleset(self):
        inquiry = self.make_inquiry()
        r = self.assess(inquiry, user=self.editor)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["assessment"]["ruleset_version"], 1)
        self.assertTrue(
            QualificationAssessment.objects.filter(
                inquiry=inquiry, assessed_by=self.editor
            ).exists()
        )

        second = self.make_inquiry(title="Second")
        self.assertEqual(self.assess(second, user=self.sales).status_code, 201)

        for user in (self.editor, self.sales, self.pm, self.accountant):
            with self.subTest(user=user.username):
                resp = self.api(user).post(
                    "/api/crm/qualification-rulesets/", self.ruleset_payload(), format="json"
                )
                self.assertEqual(resp.status_code, 403)
        self.assertEqual(QualificationRuleSet.objects.count(), 1)

    def test_06_ceo_and_superuser_can_create_ruleset_versions(self):
        r1 = self.api(self.ceo).post(
            "/api/crm/qualification-rulesets/",
            self.ruleset_payload(name="CEO v2"),
            format="json",
        )
        self.assertEqual(r1.status_code, 201)
        self.assertEqual(r1.json()["version"], 2)
        self.assertTrue(r1.json()["is_active"])
        v1 = QualificationRuleSet.objects.get(version=1)
        self.assertFalse(v1.is_active)

        r2 = self.api(self.superuser).post(
            "/api/crm/qualification-rulesets/",
            self.ruleset_payload(name="Root v3"),
            format="json",
        )
        self.assertEqual(r2.status_code, 201)
        self.assertEqual(r2.json()["version"], 3)
        self.assertEqual(QualificationRuleSet.objects.filter(is_active=True).count(), 1)
        active = QualificationRuleSet.objects.get(is_active=True)
        self.assertEqual(active.version, 3)
        self.assertEqual(active.created_by, self.superuser)

        logs = AuditLog.objects.filter(
            model_name="QualificationRuleSet", action="create"
        )
        self.assertEqual(logs.count(), 2)
        ceo_log = logs.get(object_id=r1.json()["id"])
        self.assertEqual(ceo_log.tenant_id, self.tenant.id)
        self.assertEqual(ceo_log.actor_type, "user")
        self.assertEqual(ceo_log.actor_email, self.ceo.email)
        self.assertEqual(ceo_log.changes["version"], 2)
        self.assertTrue(ceo_log.changes["is_active"])

    # --------------------------------------------- 7-18 assess workflow/SLA

    def test_07_eligible_aggregate_updates_cache_status_and_audit(self):
        inquiry = self.make_inquiry()
        r = self.assess(inquiry, notes="  first pass  ")
        self.assertEqual(r.status_code, 201)
        body = r.json()
        self.assertTrue(body["status_changed"])
        self.assertEqual(body["assessment"]["eligibility_status"], "eligible")
        self.assertTrue(body["assessment"]["eligible"])
        self.assertEqual(body["assessment"]["notes"], "first pass")
        self.assertEqual(body["assessment"]["track"], "fast")
        self.assertEqual(body["assessment"]["priority_tier"], "medium")
        self.assertEqual(body["assessment"]["assessed_by"], self.sales.id)
        self.assertEqual(body["inquiry"]["status"], "triaged")
        self.assertEqual(body["inquiry"]["qualification_status"], "eligible")
        self.assertEqual(body["inquiry"]["ruleset_version"], 1)
        self.assertEqual(body["inquiry"]["track"], "fast")
        self.assertIsNotNone(body["inquiry"]["assessed_at"])
        self.assertEqual(body["inquiry"]["assessed_by"], self.sales.id)

        inquiry.refresh_from_db()
        self.assertEqual(inquiry.status, "triaged")
        self.assertEqual(inquiry.qualification_status, "eligible")
        self.assertEqual(inquiry.priority_score, Decimal("64.00"))
        self.assertEqual(inquiry.priority_tier, "medium")
        self.assertEqual(inquiry.complexity_tier, "low")
        assessment = QualificationAssessment.objects.get(inquiry=inquiry)
        self.assertEqual(assessment.notes, "first pass")
        self.assertEqual(assessment.assessed_by, self.sales)

        create_log = AuditLog.objects.get(
            model_name="QualificationAssessment", action="create"
        )
        self.assertEqual(create_log.object_id, assessment.id)
        self.assertEqual(create_log.object_code, inquiry.reference)
        self.assertEqual(create_log.tenant_id, self.tenant.id)
        self.assertEqual(create_log.actor_type, "user")
        self.assertEqual(create_log.actor_email, self.sales.email)
        self.assertEqual(create_log.changes["inquiry_id"], inquiry.id)
        self.assertEqual(create_log.changes["eligibility_status"], "eligible")
        self.assertEqual(create_log.changes["ruleset_version"], 1)
        self.assertEqual(create_log.changes["track"], "fast")
        update_log = AuditLog.objects.get(
            model_name="PublicInquiry", action="update", object_id=inquiry.id
        )
        self.assertEqual(update_log.changes["qualification_status"], "eligible")
        self.assertEqual(update_log.changes["status"], "triaged")
        self.assertEqual(update_log.actor_email, self.sales.email)

    def test_08_detailed_and_single_tracks(self):
        detailed = self.make_inquiry(
            intake_mode="detailed",
            capacity_per_unit_kw=None,
            unit_count=2,
            total_capacity_kw=Decimal("600.00"),
            site_count=2,
            province="",
            city="",
            province_distribution={},
            contract_type="turnkey",
            financing_type="crowd",
            title="Two sites mixed",
        )
        InquirySite.objects.create(
            inquiry=detailed, name="A", province="Tehran", city="Tehran",
            unit_count=1, capacity_per_unit_kw=Decimal("300.00"),
            installation_type="roof",
        )
        InquirySite.objects.create(
            inquiry=detailed, name="B", province="Isfahan", city="Isfahan",
            unit_count=1, capacity_per_unit_kw=Decimal("300.00"),
            installation_type="ground",
        )
        r = self.assess(detailed)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["inquiry"]["track"], "detailed")
        self.assertTrue(r.json()["assessment"]["requires_human_review"])
        self.assertEqual(r.json()["assessment"]["track_auto"], "detailed")

        single = self.make_inquiry(
            capacity_per_unit_kw=Decimal("200.00"),
            unit_count=1,
            total_capacity_kw=Decimal("200.00"),
            installation_type="roof",
            title="Single roof 200",
        )
        r2 = self.assess(single)
        self.assertEqual(r2.status_code, 201)
        self.assertEqual(r2.json()["inquiry"]["track"], "fast")
        self.assertFalse(r2.json()["assessment"]["requires_human_review"])
        self.assertEqual(r2.json()["assessment"]["complexity_tier"], "low")

    def test_09_missing_info_moves_to_awaiting_info(self):
        inquiry = self.make_inquiry(
            province="", city="", province_distribution={}, title="No province"
        )
        r = self.assess(inquiry)
        self.assertEqual(r.status_code, 201)
        body = r.json()
        self.assertEqual(body["assessment"]["eligibility_status"], "needs_information")
        self.assertIn("location", body["assessment"]["missing_fields"])
        self.assertEqual(body["inquiry"]["status"], "awaiting_info")
        self.assertEqual(body["inquiry"]["qualification_status"], "needs_information")
        self.assertEqual(body["inquiry"]["track"], "")
        self.assertIsNotNone(body["inquiry"]["awaiting_info_at"])
        self.assertTrue(
            AuditLog.objects.filter(model_name="QualificationAssessment", action="create").exists()
        )

    def test_10_ineligible_never_auto_rejected(self):
        inquiry = self.make_inquiry(consent_given=False)
        r = self.assess(inquiry)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["assessment"]["eligibility_status"], "ineligible")
        self.assertFalse(r.json()["assessment"]["eligible"])
        self.assertEqual(r.json()["inquiry"]["status"], "triaged")
        self.assertEqual(r.json()["inquiry"]["qualification_status"], "ineligible")
        self.assertEqual(r.json()["inquiry"]["track"], "")
        inquiry.refresh_from_db()
        self.assertNotIn(inquiry.status, ("rejected", "spam", "converted"))

        # Human decision remains possible through existing PATCH.
        patch = self.api(self.sales).patch(
            f"/api/crm/inquiries/{inquiry.id}/", {"status": "rejected"}, format="json"
        )
        self.assertEqual(patch.status_code, 200)
        inquiry.refresh_from_db()
        self.assertEqual(inquiry.status, "rejected")

    def test_11_reassessment_after_info_moves_back_to_triaged(self):
        inquiry = self.make_inquiry(
            province="", city="", province_distribution={}, title="Missing location"
        )
        self.assertEqual(self.assess(inquiry).json()["inquiry"]["status"], "awaiting_info")
        inquiry.refresh_from_db()
        self.assertIsNotNone(inquiry.awaiting_info_at)

        inquiry.province = "Tehran"
        inquiry.city = "Tehran"
        inquiry.province_distribution = {"Tehran": 10}
        inquiry.save(update_fields=["province", "city", "province_distribution"])

        r = self.assess(inquiry)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["assessment"]["eligibility_status"], "eligible")
        self.assertEqual(r.json()["inquiry"]["status"], "triaged")
        self.assertIsNone(r.json()["inquiry"]["awaiting_info_at"])
        inquiry.refresh_from_db()
        self.assertEqual(inquiry.status, "triaged")
        self.assertIsNone(inquiry.awaiting_info_at)
        self.assertEqual(inquiry.assessments.count(), 2)

    def test_12_history_and_detail_latest_assessment(self):
        inquiry = self.make_inquiry()
        first = self.assess(inquiry, notes="first").json()["assessment"]
        second = self.assess(inquiry, notes="second").json()["assessment"]
        self.assertGreater(second["id"], first["id"])

        detail = self.api(self.sales).get(f"/api/crm/inquiries/{inquiry.id}/").json()
        self.assertEqual(detail["latest_assessment"]["id"], second["id"])
        self.assertEqual(detail["latest_assessment"]["notes"], "second")
        self.assertEqual(
            [row["id"] for row in detail["assessments"]], [second["id"], first["id"]]
        )
        self.assertFalse(detail["latest_assessment"]["is_manual_override"])

        history = self.api(self.sales).get(f"/api/crm/inquiries/{inquiry.id}/assessments/")
        self.assertEqual(history.status_code, 200)
        rows = history.json() if isinstance(history.json(), list) else self.results(history)
        self.assertEqual([row["id"] for row in rows], [second["id"], first["id"]])
        self.assertEqual(rows[0]["inquiry_reference"], inquiry.reference)
        self.assertEqual(rows[0]["assessed_by_name"], self.sales.email)
        # Explicit ruleset + breakdowns are present in history rows.
        self.assertIn("priority_breakdown", rows[0])
        self.assertIn("complexity_breakdown", rows[0])
        self.assertIn("gates", rows[0])

    def test_13_manual_track_override(self):
        inquiry = self.make_inquiry(
            capacity_per_unit_kw=Decimal("200.00"),
            unit_count=1,
            total_capacity_kw=Decimal("200.00"),
            installation_type="roof",
            title="Auto fast overridden",
        )
        r = self.assess(inquiry, track_override="detailed", notes="manual")
        self.assertEqual(r.status_code, 201)
        a = r.json()["assessment"]
        self.assertEqual(a["track"], "detailed")
        self.assertEqual(a["track_auto"], "fast")
        self.assertEqual(a["track_reason"], "manual_override")
        self.assertTrue(a["is_manual_override"])
        self.assertTrue(a["requires_human_review"])
        self.assertEqual(r.json()["inquiry"]["track"], "detailed")
        inquiry.refresh_from_db()
        self.assertEqual(inquiry.track, "detailed")

    def test_14_invalid_override_rejected(self):
        ineligible = self.make_inquiry(
            capacity_per_unit_kw=Decimal("5.00"),
            unit_count=1,
            total_capacity_kw=Decimal("5.00"),
            title="Too small",
        )
        r = self.assess(ineligible, track_override="detailed")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(ineligible.assessments.count(), 0)

        eligible = self.make_inquiry(title="Valid eligible")
        r2 = self.assess(eligible, track_override="weird")
        self.assertEqual(r2.status_code, 400)
        self.assertEqual(eligible.assessments.count(), 0)
        eligible.refresh_from_db()
        self.assertEqual(eligible.qualification_status, "unassessed")

    def test_15_assign_to_sets_owner_sla_and_validates_tenant(self):
        inquiry = self.make_inquiry()
        r = self.assess(inquiry, assign_to=self.sales.id)
        self.assertEqual(r.status_code, 201)
        body = r.json()["inquiry"]
        self.assertEqual(body["assigned_to"], self.sales.id)
        self.assertIsNotNone(body["assigned_at"])
        self.assertIsNotNone(body["sla_due_at"])
        self.assertEqual(body["priority_tier"], "medium")
        inquiry.refresh_from_db()
        self.assertEqual(inquiry.assigned_to, self.sales)
        self.assertEqual(
            inquiry.sla_due_at - inquiry.assigned_at, timedelta(hours=72)
        )

        # Foreign-tenant or inactive assignee => 400, no assessment created.
        other = self.make_inquiry(title="Foreign assignee target")
        r2 = self.assess(other, assign_to=self.other_sales.id)
        self.assertEqual(r2.status_code, 400)
        inactive = User.objects.create_user(
            username="qa-inactive", email="qa-inactive@test.local", password="x",
            tenant=self.tenant, is_active=False,
        )
        r3 = self.assess(other, assign_to=inactive.id)
        self.assertEqual(r3.status_code, 400)
        self.assertEqual(other.assessments.count(), 0)
        other.refresh_from_db()
        self.assertIsNone(other.assigned_to)

    def test_16_blocked_statuses_cannot_be_assessed(self):
        rejected = self.make_inquiry(title="Rejected", status="rejected")
        spam = self.make_inquiry(title="Spam", status="spam")
        lead = Lead.objects.create(
            tenant=self.tenant, title="Converted lead", contact_name="X",
            phone="09120000000", owner=self.sales,
        )
        converted = self.make_inquiry(
            title="Converted", status="converted", converted_lead=lead
        )
        for inquiry in (rejected, spam, converted):
            with self.subTest(status=inquiry.status):
                r = self.assess(inquiry)
                self.assertEqual(r.status_code, 400)
                self.assertIn("detail", r.json())
                self.assertEqual(inquiry.assessments.count(), 0)
                inquiry.refresh_from_db()
                self.assertEqual(inquiry.qualification_status, "unassessed")

    def test_17_reassessment_uses_latest_ruleset_and_keeps_history(self):
        inquiry = self.make_inquiry()
        first = self.assess(inquiry).json()["assessment"]
        self.assertEqual(first["ruleset_version"], 1)

        r = self.api(self.ceo).post(
            "/api/crm/qualification-rulesets/",
            {"name": "v2", "config": config_variant(min_total_capacity_kw=500)},
            format="json",
        )
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["version"], 2)

        second = self.assess(inquiry).json()["assessment"]
        self.assertEqual(second["ruleset_version"], 2)
        self.assertEqual(second["eligibility_status"], "ineligible")
        inquiry.refresh_from_db()
        self.assertEqual(inquiry.ruleset_version, 2)
        self.assertEqual(inquiry.qualification_status, "ineligible")

        old = QualificationAssessment.objects.get(pk=first["id"])
        self.assertEqual(old.ruleset_version, 1)
        self.assertEqual(old.eligibility_status, "eligible")
        old_ruleset = QualificationRuleSet.objects.get(version=1)
        self.assertEqual(old.ruleset_id, old_ruleset.id)
        self.assertEqual(
            list(inquiry.assessments.values_list("ruleset_version", flat=True)), [2, 1]
        )

    def test_18_tier_change_recomputes_sla_from_assigned_at_and_audits(self):
        inquiry = self.make_inquiry()
        self.assertEqual(self.assess(inquiry, assign_to=self.sales.id).status_code, 201)
        inquiry.refresh_from_db()
        first_assigned_at = inquiry.assigned_at
        self.assertEqual(inquiry.priority_tier, "medium")
        self.assertEqual(inquiry.sla_due_at - first_assigned_at, timedelta(hours=72))

        v2_config = config_variant()
        v2_config["priority"]["weights"] = {"scale": 100}
        v2_config["sla_hours"] = {"high": 1, "medium": 2, "low": 5, "unassessed": 3}
        v2 = create_ruleset_version(v2_config, actor=self.ceo, name="Low tier SLA")

        r = self.assess(inquiry)
        self.assertEqual(r.status_code, 201)
        inquiry.refresh_from_db()
        self.assertEqual(inquiry.priority_tier, "low")
        self.assertEqual(inquiry.ruleset_version, v2.version)
        self.assertEqual(inquiry.priority_score, Decimal("20.00"))
        self.assertEqual(inquiry.assigned_to, self.sales)
        self.assertEqual(inquiry.sla_due_at - inquiry.assigned_at, timedelta(hours=5))

        latest_log = AuditLog.objects.filter(
            model_name="QualificationAssessment", action="create"
        ).order_by("-id").first()
        self.assertEqual(latest_log.actor_type, "user")
        self.assertEqual(latest_log.actor_email, self.sales.email)
        self.assertEqual(latest_log.tenant_id, self.tenant.id)
        self.assertEqual(latest_log.changes["ruleset_version"], 2)
        self.assertEqual(latest_log.changes["priority_tier"], "low")

    # ------------------------------------------------ 19-21 request-info

    def test_19_request_info_sets_awaiting_info_note_and_audit(self):
        inquiry = self.make_inquiry()
        r = self.api(self.sales).post(
            f"/api/crm/inquiries/{inquiry.id}/request-info/",
            {"note": "Need land documents", "fields": ["province", "deed"]},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        body = r.json()["inquiry"]
        self.assertEqual(body["status"], "awaiting_info")
        self.assertEqual(body["info_request_note"], "Need land documents")
        self.assertEqual(body["info_requested_fields"], ["province", "deed"])
        self.assertIsNotNone(body["awaiting_info_at"])

        inquiry.refresh_from_db()
        self.assertEqual(inquiry.status, "awaiting_info")
        self.assertEqual(inquiry.info_request_note, "Need land documents")
        self.assertEqual(inquiry.info_requested_fields, ["province", "deed"])
        self.assertEqual(inquiry.qualification_status, "unassessed")

        log = AuditLog.objects.filter(
            model_name="PublicInquiry", action="update", object_id=inquiry.id
        ).order_by("-id").first()
        self.assertEqual(log.actor_email, self.sales.email)
        self.assertEqual(log.tenant_id, self.tenant.id)
        self.assertEqual(log.changes["status"], "awaiting_info")
        self.assertEqual(log.changes["info_requested_fields"], ["province", "deed"])
        self.assertTrue(log.changes["info_request_note_changed"])

    def test_20_request_info_blocked_and_validation(self):
        inquiry = self.make_inquiry()
        blank = self.api(self.sales).post(
            f"/api/crm/inquiries/{inquiry.id}/request-info/",
            {"note": "   "}, format="json",
        )
        self.assertEqual(blank.status_code, 400)
        missing = self.api(self.sales).post(
            f"/api/crm/inquiries/{inquiry.id}/request-info/", {}, format="json"
        )
        self.assertEqual(missing.status_code, 400)

        lead = Lead.objects.create(
            tenant=self.tenant, title="L", contact_name="X", phone="09120000001",
            owner=self.sales,
        )
        blocked_cases = [
            self.make_inquiry(title="Rejected ri", status="rejected"),
            self.make_inquiry(title="Spam ri", status="spam"),
            self.make_inquiry(title="Converted ri", status="converted", converted_lead=lead),
        ]
        for obj in blocked_cases:
            with self.subTest(status=obj.status):
                r = self.api(self.sales).post(
                    f"/api/crm/inquiries/{obj.id}/request-info/",
                    {"note": "Docs"}, format="json",
                )
                self.assertEqual(r.status_code, 400)
                obj.refresh_from_db()
                self.assertNotEqual(obj.info_request_note, "Docs")
        inquiry.refresh_from_db()
        self.assertEqual(inquiry.status, "new")
        self.assertIsNone(inquiry.awaiting_info_at)

    def test_21_request_info_permissions_and_cross_tenant(self):
        inquiry = self.make_inquiry()
        url = f"/api/crm/inquiries/{inquiry.id}/request-info/"
        self.assertIn(APIClient().post(url, {"note": "x"}, format="json").status_code, (401, 403))
        self.assertEqual(
            self.api(self.accountant).post(url, {"note": "x"}, format="json").status_code, 403
        )
        self.assertEqual(
            self.api(self.other_sales).post(url, {"note": "x"}, format="json").status_code, 404
        )
        ok = self.api(self.editor).post(url, {"note": "x"}, format="json")
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["inquiry"]["status"], "awaiting_info")

    # --------------------------------------------------- 22-23 bulk-assess

    def test_22_bulk_assess_ids_and_skipped_reasons(self):
        eligible = self.make_inquiry(title="Bulk eligible")
        rejected = self.make_inquiry(title="Bulk rejected", status="rejected")
        lead = Lead.objects.create(
            tenant=self.tenant, title="Bulk lead", contact_name="X",
            phone="09120000002", owner=self.sales,
        )
        converted = self.make_inquiry(
            title="Bulk converted", status="converted", converted_lead=lead
        )
        other = self.make_inquiry(tenant=self.other_tenant, title="Foreign bulk")
        r = self.api(self.sales).post(
            "/api/crm/inquiries/bulk-assess/",
            {"ids": [eligible.id, rejected.id, converted.id, 987654, other.id]},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["assessed"], 1)
        self.assertEqual(len(body["results"]), 1)
        result = body["results"][0]
        self.assertEqual(result["id"], eligible.id)
        self.assertEqual(result["eligibility_status"], "eligible")
        self.assertEqual(result["track"], "fast")
        self.assertEqual(result["status"], "triaged")
        self.assertTrue(QualificationAssessment.objects.filter(pk=result["assessment_id"]).exists())

        skipped = {row["id"]: row["reason"] for row in body["skipped"]}
        self.assertEqual(skipped[rejected.id], "blocked_status")
        self.assertEqual(skipped[converted.id], "blocked_status")
        self.assertEqual(skipped[987654], "not_found")
        self.assertEqual(skipped[other.id], "not_found")
        self.assertEqual(rejected.assessments.count(), 0)
        self.assertEqual(other.assessments.count(), 0)

    def test_23_bulk_assess_default_unassessed_and_validation(self):
        first = self.make_inquiry(title="Unassessed 1")
        second = self.make_inquiry(title="Unassessed 2")
        already = self.make_inquiry(title="Already assessed")
        self.assertEqual(self.assess(already).status_code, 201)
        rejected = self.make_inquiry(title="Rejected skip", status="rejected")
        other = self.make_inquiry(tenant=self.other_tenant, title="Other unassessed")

        r = self.api(self.sales).post("/api/crm/inquiries/bulk-assess/", {}, format="json")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["assessed"], 2)
        self.assertEqual({row["id"] for row in body["results"]}, {first.id, second.id})
        self.assertEqual(body["skipped"], [])
        already.refresh_from_db()
        self.assertEqual(already.assessments.count(), 1)
        rejected.refresh_from_db()
        self.assertEqual(rejected.qualification_status, "unassessed")
        other.refresh_from_db()
        self.assertEqual(other.qualification_status, "unassessed")

        empty = self.api(self.sales).post(
            "/api/crm/inquiries/bulk-assess/", {"ids": []}, format="json"
        )
        self.assertEqual(empty.status_code, 400)
        too_many = self.api(self.sales).post(
            "/api/crm/inquiries/bulk-assess/",
            {"ids": list(range(1, 102))},
            format="json",
        )
        self.assertEqual(too_many.status_code, 400)

    # -------------------------------------------------- 24-27 SLA/list/detail

    def test_24_patch_assignment_sets_resets_and_clears_sla(self):
        inquiry = self.make_inquiry()
        url = f"/api/crm/inquiries/{inquiry.id}/"
        client = self.api(self.sales)

        r1 = client.patch(url, {"assigned_to": self.sales.id}, format="json")
        self.assertEqual(r1.status_code, 200)
        inquiry.refresh_from_db()
        self.assertEqual(inquiry.assigned_to, self.sales)
        self.assertIsNotNone(inquiry.assigned_at)
        self.assertEqual(inquiry.sla_due_at - inquiry.assigned_at, timedelta(hours=72))
        first_assigned = inquiry.assigned_at

        r2 = client.patch(url, {"assigned_to": self.pm.id}, format="json")
        self.assertEqual(r2.status_code, 200)
        inquiry.refresh_from_db()
        self.assertEqual(inquiry.assigned_to, self.pm)
        self.assertGreaterEqual(inquiry.assigned_at, first_assigned)
        self.assertEqual(inquiry.sla_due_at - inquiry.assigned_at, timedelta(hours=72))

        log = AuditLog.objects.filter(
            model_name="PublicInquiry", action="update", object_id=inquiry.id
        ).order_by("-id").first()
        self.assertEqual(log.changes["assigned_to"], self.pm.id)
        self.assertIsNotNone(log.changes["assigned_at"])
        self.assertIsNotNone(log.changes["sla_due_at"])

        r3 = client.patch(url, {"assigned_to": None}, format="json")
        self.assertEqual(r3.status_code, 200)
        inquiry.refresh_from_db()
        self.assertIsNone(inquiry.assigned_to)
        self.assertIsNone(inquiry.assigned_at)
        self.assertIsNone(inquiry.sla_due_at)

    def test_25_overdue_derivation_and_filter_excludes_closed_and_awaiting(self):
        now = timezone.now()
        overdue = self.make_inquiry(title="Overdue", status="triaged")
        PublicInquiry.objects.filter(pk=overdue.pk).update(
            assigned_to=self.sales,
            assigned_at=now - timedelta(hours=100),
            sla_due_at=now - timedelta(hours=1),
        )
        due_soon = self.make_inquiry(title="Due soon", status="triaged")
        PublicInquiry.objects.filter(pk=due_soon.pk).update(
            assigned_to=self.sales,
            assigned_at=now,
            sla_due_at=now + timedelta(hours=2),
        )
        awaiting = self.make_inquiry(title="Awaiting overdue", status="awaiting_info")
        PublicInquiry.objects.filter(pk=awaiting.pk).update(
            assigned_to=self.sales,
            assigned_at=now - timedelta(hours=100),
            sla_due_at=now - timedelta(hours=1),
            awaiting_info_at=now - timedelta(hours=100),
        )
        rejected = self.make_inquiry(title="Rejected overdue", status="rejected")
        PublicInquiry.objects.filter(pk=rejected.pk).update(
            assigned_to=self.sales,
            assigned_at=now - timedelta(hours=100),
            sla_due_at=now - timedelta(hours=1),
        )
        unassigned = self.make_inquiry(title="Unassigned", status="triaged")

        client = self.api(self.sales)
        rows = {row["id"]: row for row in self.results(client.get("/api/crm/inquiries/"))}
        self.assertTrue(rows[overdue.id]["is_overdue"])
        self.assertEqual(rows[overdue.id]["sla_state"], "overdue")
        self.assertFalse(rows[due_soon.id]["is_overdue"])
        self.assertEqual(rows[due_soon.id]["sla_state"], "due_soon")
        self.assertFalse(rows[awaiting.id]["is_overdue"])
        self.assertEqual(rows[awaiting.id]["sla_state"], "closed")
        self.assertFalse(rows[rejected.id]["is_overdue"])
        self.assertEqual(rows[rejected.id]["sla_state"], "closed")
        self.assertFalse(rows[unassigned.id]["is_overdue"])
        self.assertEqual(rows[unassigned.id]["sla_state"], "not_started")

        overdue_rows = self.results(client.get("/api/crm/inquiries/?overdue=true"))
        self.assertEqual([row["id"] for row in overdue_rows], [overdue.id])
        not_overdue_ids = {
            row["id"] for row in self.results(client.get("/api/crm/inquiries/?overdue=false"))
        }
        self.assertNotIn(overdue.id, not_overdue_ids)
        self.assertIn(awaiting.id, not_overdue_ids)
        self.assertIn(rejected.id, not_overdue_ids)
        self.assertIn(due_soon.id, not_overdue_ids)

    def test_26_filters_and_ordering(self):
        fast = self.make_inquiry(title="Fast low")
        detailed = self.make_inquiry(
            intake_mode="detailed",
            capacity_per_unit_kw=None,
            unit_count=6,
            total_capacity_kw=Decimal("6000.00"),
            site_count=6,
            province="",
            city="",
            province_distribution={},
            installation_type="roof",
            contract_type="turnkey",
            financing_type="crowd",
            title="Heavy detailed",
        )
        site_provinces = ["Tehran", "Isfahan", "Fars", "Kerman", "Yazd", "Gilan"]
        for index, province in enumerate(site_provinces, start=1):
            InquirySite.objects.create(
                inquiry=detailed,
                name=f"D{index}",
                province=province,
                city=f"City {index}",
                unit_count=1,
                capacity_per_unit_kw=Decimal("1000.00"),
                installation_type="roof" if index % 2 else "ground",
            )
        self.assertEqual(self.assess(fast).status_code, 201)
        self.assertEqual(self.assess(detailed).status_code, 201)
        unassessed = self.make_inquiry(title="Still unassessed")

        lead = Lead.objects.create(
            tenant=self.tenant, title="Linked lead", contact_name="X",
            phone="09120000003", owner=self.sales,
        )
        linked = self.make_inquiry(title="Linked converted", status="converted", converted_lead=lead)

        client = self.api(self.sales)

        def ids(query):
            return [row["id"] for row in self.results(client.get(f"/api/crm/inquiries/?{query}"))]

        self.assertEqual(set(ids("qualification_status=unassessed")), {unassessed.id, linked.id})
        self.assertEqual(ids("qualification_status=eligible"), [detailed.id, fast.id])
        self.assertEqual(ids("track=fast"), [fast.id])
        self.assertEqual(ids("track=detailed"), [detailed.id])
        self.assertEqual(ids("priority_tier=high"), [detailed.id])
        self.assertEqual(ids("priority_tier=medium"), [fast.id])
        self.assertEqual(ids("complexity_tier=high"), [detailed.id])
        self.assertEqual(ids("complexity_tier=low"), [fast.id])
        self.assertEqual(ids(f"lead={lead.id}"), [linked.id])
        self.assertEqual(ids("priority_tier=all&track=all"), ids(""))

        asc = ids("ordering=priority_score")
        self.assertEqual(set(asc[:2]), {unassessed.id, linked.id})
        self.assertEqual(asc[-1], detailed.id)
        desc = ids("ordering=-priority_score")
        self.assertEqual(desc[0], detailed.id)

    def test_27_list_and_detail_snapshot_fields_smoke(self):
        inquiry = self.make_inquiry()
        self.assertEqual(self.assess(inquiry).status_code, 201)
        client = self.api(self.sales)
        row = self.results(client.get("/api/crm/inquiries/"))[0]
        for key in (
            "id", "reference", "title", "full_name", "company", "email", "phone",
            "status", "source", "intake_mode", "total_capacity_kw", "unit_count",
            "site_count", "province", "installation_type", "contract_type",
            "financing_type", "assigned_to", "assigned_to_name", "converted_lead",
            "converted_lead_code", "created_at", "updated_at",
            "qualification_status", "priority_score", "priority_tier",
            "complexity_score", "complexity_tier", "track", "ruleset_version",
            "assessed_at", "assigned_at", "sla_due_at", "is_overdue", "sla_state",
        ):
            self.assertIn(key, row, key)
        detail = client.get(f"/api/crm/inquiries/{inquiry.id}/").json()
        for key in (
            "description", "capacity_per_unit_kw", "city", "province_distribution",
            "sites", "consent_given", "consent_version", "consent_at",
            "consent_policy_url", "admin_notes", "converted_by", "converted_by_name",
            "converted_at", "awaiting_info_at", "info_request_note",
            "info_requested_fields", "latest_assessment", "assessments",
        ):
            self.assertIn(key, detail, key)
        self.assertEqual(detail["latest_assessment"]["eligibility_status"], "eligible")
        self.assertEqual(len(detail["assessments"]), 1)
        self.assertEqual(detail["sites"], [])
        self.assertEqual(detail["qualification_status"], "eligible")

    # --------------------------------------------------------- 28-31 funnel

    def test_28_funnel_stages_and_capacity_with_mixed_pipeline(self):
        client = self.api(self.sales)
        assessed = self.make_inquiry(title="Assessed only", total_capacity_kw=Decimal("100.00"))
        self.assertEqual(self.assess(assessed).status_code, 201)
        unassessed = self.make_inquiry(
            title="Unassessed requested",
            capacity_per_unit_kw=Decimal("5.00"),
            unit_count=10,
            total_capacity_kw=Decimal("50.00"),
            province_distribution={"Tehran": 10},
        )
        self.make_inquiry(
            title="Rejected excluded",
            capacity_per_unit_kw=Decimal("3.00"),
            unit_count=10,
            total_capacity_kw=Decimal("30.00"),
            status="rejected",
        )

        lost = self.make_inquiry(
            title="Lost lead", capacity_per_unit_kw=Decimal("100.00"),
            unit_count=2, total_capacity_kw=Decimal("200.00"),
        )
        proposed = self.make_inquiry(
            title="Proposed", capacity_per_unit_kw=Decimal("100.00"),
            unit_count=3, total_capacity_kw=Decimal("300.00"),
        )
        contracted = self.make_inquiry(
            title="Contracted", capacity_per_unit_kw=Decimal("100.00"),
            unit_count=4, total_capacity_kw=Decimal("400.00"),
        )
        leads = {}
        for obj in (lost, proposed, contracted):
            self.assertEqual(self.assess(obj).status_code, 201)
            r = client.post(f"/api/crm/inquiries/{obj.id}/convert/", {}, format="json")
            self.assertEqual(r.status_code, 201)
            leads[obj.id] = r.json()["lead"]["id"]
        Lead.objects.filter(pk=leads[lost.id]).update(status="lost")
        Lead.objects.filter(pk=leads[contracted.id]).update(contract_number="CT-400")

        data = client.get("/api/crm/inquiries/funnel/").json()
        stages = data["stages"]
        self.assertEqual(stages["requested"], {"count": 5, "capacity_kw": "1050.00"})
        self.assertEqual(stages["assessed"], {"count": 4, "capacity_kw": "1000.00"})
        self.assertEqual(stages["proposed"], {"count": 2, "capacity_kw": "700.00"})
        self.assertEqual(stages["contracted"], {"count": 1, "capacity_kw": "400.00"})
        self.assertEqual(data["total_count"], 6)
        self.assertEqual(data["by_status"]["new"], 1)
        self.assertEqual(data["by_status"]["triaged"], 1)
        self.assertEqual(data["by_status"]["converted"], 3)
        self.assertEqual(data["by_status"]["rejected"], 1)
        self.assertEqual(data["by_qualification_status"]["eligible"], 4)
        self.assertEqual(data["by_qualification_status"]["unassessed"], 2)
        self.assertEqual(data["by_track"]["fast"], 4)
        self.assertEqual(data["by_track"]["detailed"], 0)
        self.assertEqual(data["by_priority_tier"]["medium"], 4)
        self.assertEqual(set(data["by_complexity_tier"]), {"high", "medium", "low"})

    def test_29_funnel_overdue_awaiting_unassigned_counters(self):
        client = self.api(self.sales)
        overdue = self.make_inquiry(title="Overdue funnel")
        self.assertEqual(self.assess(overdue).status_code, 201)
        now = timezone.now()
        PublicInquiry.objects.filter(pk=overdue.pk).update(
            assigned_to=self.sales,
            assigned_at=now - timedelta(hours=90),
            sla_due_at=now - timedelta(hours=1),
        )

        awaiting = self.make_inquiry(title="Awaiting funnel")
        with_assigned = self.api(self.sales).patch(
            f"/api/crm/inquiries/{awaiting.id}/", {"assigned_to": self.sales.id}, format="json"
        )
        self.assertEqual(with_assigned.status_code, 200)
        ri = self.api(self.sales).post(
            f"/api/crm/inquiries/{awaiting.id}/request-info/",
            {"note": "Need docs"}, format="json",
        )
        self.assertEqual(ri.status_code, 200)

        open_unassigned = self.make_inquiry(title="Open unassigned")
        lead = Lead.objects.create(
            tenant=self.tenant, title="Closed lead", contact_name="X",
            phone="09120000004", owner=self.sales,
        )
        self.make_inquiry(title="Converted unassigned", status="converted", converted_lead=lead)

        data = client.get("/api/crm/inquiries/funnel/").json()
        self.assertEqual(data["overdue_count"], 1)
        self.assertEqual(data["awaiting_info_count"], 1)
        self.assertEqual(data["unassigned_count"], 1)
        self.assertEqual(data["by_track"]["fast"], 1)
        self.assertEqual(data["by_track"]["detailed"], 0)
        self.assertGreaterEqual(data["total_count"], 4)

    def test_30_funnel_tenant_scope_and_query_filters(self):
        eligible = self.make_inquiry(title="Eligible 100")
        self.assertEqual(self.assess(eligible, user=self.sales).status_code, 201)
        unassessed = self.make_inquiry(
            title="Unassessed 50",
            capacity_per_unit_kw=Decimal("5.00"),
            unit_count=10,
            total_capacity_kw=Decimal("50.00"),
            province_distribution={"Tehran": 10},
        )
        other = self.make_inquiry(
            tenant=self.other_tenant, title="Foreign 500", capacity_per_unit_kw=Decimal("100.00"),
            unit_count=5, total_capacity_kw=Decimal("500.00"),
        )
        self.assertEqual(assess_inquiry(other, actor=self.other_sales)[0].eligibility_status, "eligible")

        data = self.api(self.sales).get("/api/crm/inquiries/funnel/").json()
        self.assertEqual(data["total_count"], 2)
        self.assertEqual(data["stages"]["requested"], {"count": 2, "capacity_kw": "150.00"})
        self.assertEqual(data["stages"]["assessed"], {"count": 1, "capacity_kw": "100.00"})

        filtered = self.api(self.sales).get("/api/crm/inquiries/funnel/?status=triaged").json()
        self.assertEqual(filtered["total_count"], 1)
        self.assertEqual(filtered["stages"]["requested"], {"count": 1, "capacity_kw": "100.00"})
        self.assertEqual(filtered["total_count"], 1)

        by_qual = self.api(self.sales).get(
            "/api/crm/inquiries/funnel/?qualification_status=eligible"
        ).json()
        self.assertEqual(by_qual["total_count"], 1)
        self.assertEqual(by_qual["by_qualification_status"]["eligible"], 1)
        self.assertEqual(by_qual["by_qualification_status"]["unassessed"], 0)

        other_data = self.api(self.other_sales).get("/api/crm/inquiries/funnel/").json()
        self.assertEqual(other_data["total_count"], 1)
        self.assertEqual(other_data["stages"]["requested"], {"count": 1, "capacity_kw": "500.00"})

        root_data = self.api(self.superuser).get("/api/crm/inquiries/funnel/").json()
        self.assertEqual(root_data["total_count"], 3)
        self.assertEqual(root_data["stages"]["requested"]["capacity_kw"], "650.00")

    def test_31_conversion_and_contract_move_funnel_stages(self):
        client = self.api(self.sales)
        inquiry = self.make_inquiry(title="Pipeline journey")
        self.assertEqual(self.assess(inquiry).status_code, 201)

        before = client.get("/api/crm/inquiries/funnel/").json()
        self.assertEqual(before["stages"]["requested"]["count"], 1)
        self.assertEqual(before["stages"]["assessed"]["count"], 1)
        self.assertEqual(before["stages"]["proposed"]["count"], 0)
        self.assertEqual(before["stages"]["contracted"]["count"], 0)

        converted = client.post(
            f"/api/crm/inquiries/{inquiry.id}/convert/", {}, format="json"
        )
        self.assertEqual(converted.status_code, 201)
        lead = Lead.objects.get(pk=converted.json()["lead"]["id"])
        after_convert = client.get("/api/crm/inquiries/funnel/").json()
        self.assertEqual(after_convert["stages"]["proposed"], {"count": 1, "capacity_kw": "100.00"})
        self.assertEqual(after_convert["stages"]["contracted"]["count"], 0)

        lead.contract_number = "CT-100"
        lead.save(update_fields=["contract_number"])
        after_contract = client.get("/api/crm/inquiries/funnel/").json()
        self.assertEqual(after_contract["stages"]["proposed"]["count"], 1)
        self.assertEqual(after_contract["stages"]["contracted"], {"count": 1, "capacity_kw": "100.00"})

        lead.status = "lost"
        lead.save(update_fields=["status"])
        after_lost = client.get("/api/crm/inquiries/funnel/").json()
        self.assertEqual(after_lost["stages"]["proposed"]["count"], 0)
        self.assertEqual(after_lost["stages"]["contracted"]["count"], 0)
        # Requested/assessed remain cumulative.
        self.assertEqual(after_lost["stages"]["requested"]["count"], 1)
        self.assertEqual(after_lost["stages"]["assessed"]["count"], 1)

    # -------------------------------------------------- 32-35 convert/rulesets

    def test_32_convert_after_assessment_keeps_semantics_and_returns_snapshot(self):
        inquiry = self.make_inquiry()
        self.assertEqual(self.assess(inquiry).status_code, 201)
        client = self.api(self.sales)
        first = client.post(f"/api/crm/inquiries/{inquiry.id}/convert/", {}, format="json")
        self.assertEqual(first.status_code, 201)
        body = first.json()
        self.assertTrue(body["created"])
        self.assertEqual(body["inquiry"]["status"], "converted")
        self.assertEqual(body["inquiry"]["qualification_status"], "eligible")
        self.assertEqual(body["inquiry"]["track"], "fast")
        self.assertIsNotNone(body["inquiry"]["latest_assessment"])

        second = client.post(
            f"/api/crm/inquiries/{inquiry.id}/convert/", {}, format="json"
        )
        self.assertEqual(second.status_code, 200)
        self.assertFalse(second.json()["created"])
        self.assertEqual(second.json()["sites_created"], 0)
        self.assertEqual(second.json()["inquiry"]["qualification_status"], "eligible")
        self.assertEqual(Lead.objects.filter(tenant=self.tenant).count(), 1)

    def test_33_ruleset_read_only_list_and_retrieve(self):
        v2 = create_ruleset_version(config_variant(min_total_capacity_kw=25), actor=self.ceo, name="v2")
        client = self.api(self.sales)
        r = client.get("/api/crm/qualification-rulesets/")
        self.assertEqual(r.status_code, 200)
        rows = self.results(r)
        self.assertEqual([row["version"] for row in rows], [2, 1])
        self.assertTrue(rows[0]["is_active"])
        self.assertFalse(rows[1]["is_active"])
        self.assertEqual(rows[0]["name"], "v2")
        self.assertEqual(rows[0]["ruleset_version"], 2)
        self.assertEqual(rows[0]["config"]["min_total_capacity_kw"], 25)
        self.assertEqual(rows[0]["created_by"], self.ceo.id)
        self.assertEqual(rows[0]["created_by_name"], self.ceo.email)

        single = client.get(f"/api/crm/qualification-rulesets/{v2.id}/")
        self.assertEqual(single.status_code, 200)
        self.assertEqual(single.json()["version"], 2)
        self.assertEqual(single.json()["config"]["track"]["fast_max_complexity"], 35)

        # Any authenticated tenant user can read (accountant included).
        self.assertEqual(self.api(self.accountant).get("/api/crm/qualification-rulesets/").status_code, 200)

    def test_34_ruleset_create_validation_and_versioning(self):
        client = self.api(self.ceo)
        invalid_payloads = []
        missing_key = config_variant()
        missing_key.pop("sla_hours")
        invalid_payloads.append({"name": "missing", "config": missing_key})
        bad_weight = config_variant()
        bad_weight["priority"]["weights"]["scale"] = 0
        invalid_payloads.append({"name": "bad weight", "config": bad_weight})
        bad_tiers = config_variant()
        bad_tiers["complexity"]["tiers"] = {"high": 10, "medium": 20}
        invalid_payloads.append({"name": "bad tiers", "config": bad_tiers})
        bad_sla = config_variant()
        bad_sla["sla_hours"] = {"high": 0, "medium": 72, "low": 168}
        invalid_payloads.append({"name": "bad sla", "config": bad_sla})
        invalid_payloads.append({"name": "not object", "config": []})
        invalid_payloads.append({"name": "min gt max", "config": config_variant(min_total_capacity_kw=100, max_total_capacity_kw=10)})
        bad_provinces = config_variant(supported_provinces="Tehran")
        invalid_payloads.append({"name": "bad provinces", "config": bad_provinces})

        for payload in invalid_payloads:
            with self.subTest(payload["name"]):
                r = client.post("/api/crm/qualification-rulesets/", payload, format="json")
                self.assertEqual(r.status_code, 400)
        self.assertEqual(QualificationRuleSet.objects.count(), 1)

        r = client.post(
            "/api/crm/qualification-rulesets/",
            {"name": "Valid v2", "config": config_variant(min_total_capacity_kw=20)},
            format="json",
        )
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["version"], 2)
        active = QualificationRuleSet.objects.get(is_active=True)
        self.assertEqual(active.version, 2)
        self.assertEqual(active.config["min_total_capacity_kw"], 20)
        first = QualificationRuleSet.objects.get(version=1)
        self.assertFalse(first.is_active)

        log = AuditLog.objects.get(
            model_name="QualificationRuleSet", action="create", object_id=active.id
        )
        self.assertEqual(log.actor_email, self.ceo.email)
        self.assertEqual(log.tenant_id, self.tenant.id)
        self.assertEqual(log.changes["version"], 2)

    def test_35_ruleset_immutable_methods_and_create_permissions(self):
        ruleset = QualificationRuleSet.objects.get(version=1)
        url = f"/api/crm/qualification-rulesets/{ruleset.id}/"
        client = self.api(self.ceo)
        self.assertEqual(client.put(url, self.ruleset_payload(), format="json").status_code, 405)
        self.assertEqual(client.patch(url, {"name": "x"}, format="json").status_code, 405)
        self.assertEqual(client.delete(url).status_code, 405)
        self.assertEqual(ruleset.name, "Default v1")
        self.assertEqual(QualificationRuleSet.objects.count(), 1)

        for user in (self.sales, self.editor, self.accountant, self.pm):
            with self.subTest(user=user.username):
                r = self.api(user).post(
                    "/api/crm/qualification-rulesets/", self.ruleset_payload(), format="json"
                )
                self.assertEqual(r.status_code, 403)
        self.assertEqual(
            self.api(self.no_tenant).post(
                "/api/crm/qualification-rulesets/", self.ruleset_payload(), format="json"
            ).status_code,
            403,
        )
        self.assertIn(
            APIClient().post(
                "/api/crm/qualification-rulesets/", self.ruleset_payload(), format="json"
            ).status_code,
            (401, 403),
        )
        self.assertEqual(QualificationRuleSet.objects.count(), 1)
