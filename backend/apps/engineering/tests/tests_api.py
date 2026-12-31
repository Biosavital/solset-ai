"""DEV-07a: Engineering API tests (17 API tests)."""
import atexit
import shutil
import tempfile
from decimal import Decimal

from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.crm.models import Lead, PublicInquiry
from apps.engineering.models import (
    EngineeringAssessment,
    EngineeringAttachment,
    EngineeringReportVersion,
)
from apps.projects.models import Project, Site
from core.models import AuditLog, Client, Role, Tenant, User

_TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix="solset-eng-api-test-")
atexit.register(shutil.rmtree, _TEST_MEDIA_ROOT, True)


@override_settings(
    MEDIA_ROOT=_TEST_MEDIA_ROOT,
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class EngineeringApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(code="ENG-A1", name="Engineering API One")
        cls.other_tenant = Tenant.objects.create(code="ENG-A2", name="Engineering API Two")

        designer_role = Role.objects.get(tenant=cls.tenant, code="design_engineer")
        sales_role = Role.objects.get(tenant=cls.tenant, code="sales")
        cto_role = Role.objects.get(tenant=cls.tenant, code="CTO")
        pmo_role = Role.objects.get(tenant=cls.tenant, code="pmo")
        director_role = Role.objects.get(tenant=cls.tenant, code="project_director")
        ceo_role = Role.objects.get(tenant=cls.tenant, code="ceo")
        accountant_role = Role.objects.get(tenant=cls.tenant, code="accountant")
        supervisor_role = Role.objects.get(tenant=cls.tenant, code="site_supervisor")
        other_designer_role = Role.objects.get(
            tenant=cls.other_tenant, code="design_engineer",
        )
        client_role, _ = Role.objects.update_or_create(
            tenant=cls.tenant, code="client",
            defaults={
                "name": "Client Portal", "can_view_all_projects": True,
                "can_create_project": True, "can_edit_project": True,
            },
        )

        cls.designer = User.objects.create_user(
            username="eng-designer", email="eng-designer@test.local",
            password="x", tenant=cls.tenant, role=designer_role,
        )
        cls.sales = User.objects.create_user(
            username="eng-sales", email="eng-sales@test.local",
            password="x", tenant=cls.tenant, role=sales_role,
        )
        cls.cto = User.objects.create_user(
            username="eng-cto", email="eng-cto@test.local",
            password="x", tenant=cls.tenant, role=cto_role,
        )
        cls.pmo = User.objects.create_user(
            username="eng-pmo", email="eng-pmo@test.local",
            password="x", tenant=cls.tenant, role=pmo_role,
        )
        cls.director = User.objects.create_user(
            username="eng-director", email="eng-director@test.local",
            password="x", tenant=cls.tenant, role=director_role,
        )
        cls.ceo = User.objects.create_user(
            username="eng-ceo", email="eng-ceo@test.local",
            password="x", tenant=cls.tenant, role=ceo_role,
        )
        cls.accountant = User.objects.create_user(
            username="eng-accountant", email="eng-accountant@test.local",
            password="x", tenant=cls.tenant, role=accountant_role,
        )
        cls.supervisor = User.objects.create_user(
            username="eng-supervisor", email="eng-supervisor@test.local",
            password="x", tenant=cls.tenant, role=supervisor_role,
        )
        cls.client_user = User.objects.create_user(
            username="eng-client", email="eng-client@test.local",
            password="x", tenant=cls.tenant, role=client_role,
        )
        cls.other_designer = User.objects.create_user(
            username="eng-other-designer", email="eng-other-designer@test.local",
            password="x", tenant=cls.other_tenant, role=other_designer_role,
        )
        cls.no_tenant = User.objects.create_user(
            username="eng-no-tenant", email="eng-no-tenant@test.local",
            password="x", tenant=None, role=None,
        )
        cls.superuser = User.objects.create_user(
            username="eng-root", email="eng-root@test.local",
            password="x", tenant=None, role=None,
            is_staff=True, is_superuser=True,
        )

    def setUp(self):
        self.client_obj = Client.objects.create(
            tenant=self.tenant, full_name="Eng Client",
            company_name="Eng Co", email="eng-client-obj@test.local",
        )
        self.inquiry = PublicInquiry.objects.create(
            tenant=self.tenant, full_name="Ali", email="ali@test.local",
            phone="09120000111", title="10kW rooftop", unit_count=2,
            capacity_per_unit_kw=Decimal("5.00"),
            total_capacity_kw=Decimal("10.00"), site_count=1,
            installation_type="roof", contract_type="epc",
            financing_type="self", consent_given=True,
        )
        self.lead = Lead.objects.create(
            tenant=self.tenant, title="Eng Lead", contact_name="Sara",
            phone="09120000112", owner=self.designer,
        )
        self.other_lead = Lead.objects.create(
            tenant=self.other_tenant, title="Other Lead", contact_name="Reza",
            phone="09120000113", owner=self.other_designer,
        )
        self.project = Project.objects.create(
            tenant=self.tenant, code="ENG-P1", name="Eng Project",
            client=self.client_obj, created_by=self.designer,
        )
        self.site = Site.objects.create(
            tenant=self.tenant, lead=self.lead, province="Tehran",
            city="Tehran", unit_count=10,
            capacity_per_unit_kw=Decimal("5.00"),
        )

    # ---------------------------------------------------------------- helpers
    def api(self, user=None):
        client = APIClient()
        if user is not None:
            client.force_authenticate(user=user)
        return client

    def results(self, response):
        data = response.json()
        return data if isinstance(data, list) else data.get("results", [])

    def payload(self, **overrides):
        data = {
            "inquiry": self.inquiry.id,
            "title": "ارزیابی فنی ۱۰ کیلووات",
            "responsible_engineer": self.designer.id,
            "assigned_approver": self.cto.id,
            "assumptions": "فرض اولیه",
            "inputs": {"area_m2": 100},
            "checklist": {"ownership": {"status": "ok", "note": "سند موجود"}},
        }
        data.update(overrides)
        return data

    def make_assessment(self, **overrides):
        data = {
            "tenant": self.tenant,
            "inquiry": self.inquiry,
            "title": "ارزیابی فنی",
            "scope_summary": "محدوده ارزیابی",
            "assumptions": "فرض اولیه",
            "inputs": {"area_m2": 500, "tilt": 30},
            "checklist": {"grid": {"status": "missing", "note": "نیاز به استعلام"}},
            "responsible_engineer": self.designer,
            "assigned_approver": self.cto,
            "created_by": self.designer,
        }
        data.update(overrides)
        return EngineeringAssessment.objects.create(**data)

    def make_report(self, assessment=None, **overrides):
        assessment = assessment or self.make_assessment()
        last = (
            assessment.report_versions.order_by("-version")
            .values_list("version", flat=True).first()
            or 0
        )
        data = {
            "assessment": assessment,
            "version": last + 1,
            "summary": "خلاصه گزارش مهندسی",
            "assumptions_snapshot": assessment.assumptions,
            "inputs_snapshot": assessment.inputs,
            "checklist_snapshot": assessment.checklist,
            "created_by": self.designer,
        }
        data.update(overrides)
        return EngineeringReportVersion.objects.create(**data)

    # 1
    def test_create_assessment_on_inquiry_and_audit(self):
        resp = self.api(self.designer).post(
            "/api/engineering/assessments/", self.payload(), format="json",
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        data = resp.json()
        self.assertEqual(data["title"], "ارزیابی فنی ۱۰ کیلووات")
        self.assertEqual(data["tenant"], self.tenant.id)
        self.assertEqual(data["inquiry"], self.inquiry.id)
        self.assertEqual(data["responsible_engineer"], self.designer.id)
        self.assertEqual(data["assigned_approver"], self.cto.id)
        self.assertIsNone(data["latest_report_status"])
        self.assertIsNone(data["latest_report_version"])
        self.assertTrue(data["can_edit"])
        self.assertEqual(data["checklist"]["ownership"]["status"], "ok")
        self.assertTrue(AuditLog.objects.filter(
            model_name="EngineeringAssessment", action="create",
            object_id=data["id"], tenant=self.tenant,
        ).exists())

    # 2
    def test_create_on_lead_project_site_and_anchor_validation(self):
        resp = self.api(self.sales).post(
            "/api/engineering/assessments/",
            self.payload(inquiry=None, lead=self.lead.id),
            format="json",
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertEqual(resp.json()["lead"], self.lead.id)

        resp = self.api(self.designer).post(
            "/api/engineering/assessments/",
            self.payload(
                inquiry=None, project=self.project.id, site=self.site.id,
                title="ارزیابی پروژه",
            ),
            format="json",
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        data = resp.json()
        self.assertEqual(data["project"], str(self.project.id))
        self.assertEqual(data["site"], self.site.id)

        resp = self.api(self.designer).post(
            "/api/engineering/assessments/",
            {
                "title": "بدون لنگر",
                "responsible_engineer": self.designer.id,
                "assigned_approver": self.cto.id,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn("anchor", resp.json())

    # 3
    def test_cross_tenant_anchor_and_tenant_isolation(self):
        resp = self.api(self.designer).post(
            "/api/engineering/assessments/",
            self.payload(inquiry=None, lead=self.other_lead.id),
            format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)

        assessment = self.make_assessment()
        resp = self.api(self.designer).get("/api/engineering/assessments/")
        self.assertEqual(resp.status_code, 200)
        ids = [row["id"] for row in self.results(resp)]
        self.assertIn(assessment.id, ids)

        resp = self.api(self.other_designer).get("/api/engineering/assessments/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(self.results(resp), [])

        resp = self.api(self.other_designer).get(
            f"/api/engineering/assessments/{assessment.id}/",
        )
        self.assertEqual(resp.status_code, 404, resp.content)

    # 4
    def test_client_no_tenant_anonymous_access_denied(self):
        assessment = self.make_assessment()
        anon = self.api()
        self.assertIn(
            anon.get("/api/engineering/assessments/").status_code, (401, 403),
        )
        self.assertIn(
            anon.get(f"/api/engineering/assessments/{assessment.id}/").status_code,
            (401, 403),
        )
        self.assertIn(
            anon.get(f"/api/engineering/assessments/{assessment.id}/reports/").status_code,
            (401, 403),
        )
        self.assertEqual(
            self.api(self.no_tenant).get("/api/engineering/assessments/").status_code,
            403,
        )
        for method, url in (
            ("get", "/api/engineering/assessments/"),
            ("get", f"/api/engineering/assessments/{assessment.id}/"),
            ("get", "/api/engineering/members/"),
            ("post", "/api/engineering/assessments/"),
        ):
            resp = getattr(self.api(self.client_user), method)(
                url, self.payload() if method == "post" else None,
                format="json" if method == "post" else None,
            )
            self.assertEqual(resp.status_code, 403, f"{method} {url}: {resp.content}")

    # 5
    def test_base_read_only_design_engineer_write_and_members(self):
        assessment = self.make_assessment()
        for reader in (self.supervisor, self.accountant):
            resp = self.api(reader).get("/api/engineering/assessments/")
            self.assertEqual(resp.status_code, 200, resp.content)
            self.assertIn(assessment.id, [r["id"] for r in self.results(resp)])
            resp = self.api(reader).post(
                "/api/engineering/assessments/", self.payload(), format="json",
            )
            self.assertEqual(resp.status_code, 403, resp.content)
            resp = self.api(reader).patch(
                f"/api/engineering/assessments/{assessment.id}/",
                {"title": "تغییر غیرمجاز"}, format="json",
            )
            self.assertEqual(resp.status_code, 403, resp.content)

        resp = self.api(self.designer).patch(
            f"/api/engineering/assessments/{assessment.id}/",
            {"title": "عنوان ویرایش‌شده"}, format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json()["title"], "عنوان ویرایش‌شده")

        resp = self.api(self.designer).get("/api/engineering/members/")
        self.assertEqual(resp.status_code, 200, resp.content)
        members = resp.json()
        self.assertIsInstance(members, list)
        ids = {row["id"] for row in members}
        self.assertIn(self.designer.id, ids)
        self.assertIn(self.cto.id, ids)
        self.assertNotIn(self.other_designer.id, ids)
        self.assertNotIn(self.client_user.id, ids)
        self.assertTrue(all("role_code" in row for row in members))

    # 6
    def test_checklist_and_inputs_validation(self):
        api = self.api(self.designer)
        resp = api.post(
            "/api/engineering/assessments/",
            self.payload(checklist=["bad"]), format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)
        resp = api.post(
            "/api/engineering/assessments/",
            self.payload(checklist={"grid": {"status": "bad"}}), format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)
        resp = api.post(
            "/api/engineering/assessments/",
            self.payload(inputs="not-a-dict"), format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)
        resp = api.post(
            "/api/engineering/assessments/",
            self.payload(
                checklist={"grid": {"status": "missing", "note": "استعلام"}},
                inputs={"area_m2": 1234, "tilt": 25},
            ),
            format="json",
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        data = resp.json()
        self.assertEqual(data["checklist"]["grid"]["status"], "missing")
        self.assertEqual(data["inputs"], {"area_m2": 1234, "tilt": 25})

    # 7
    def test_update_assessment_user_tenant_validation_and_audit(self):
        assessment = self.make_assessment()
        resp = self.api(self.designer).patch(
            f"/api/engineering/assessments/{assessment.id}/",
            {
                "title": "به‌روزرسانی ارزیابی",
                "responsible_engineer": self.sales.id,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertEqual(data["title"], "به‌روزرسانی ارزیابی")
        self.assertEqual(data["responsible_engineer"], self.sales.id)
        self.assertTrue(AuditLog.objects.filter(
            model_name="EngineeringAssessment", action="update",
            object_id=assessment.id,
        ).exists())

        resp = self.api(self.designer).patch(
            f"/api/engineering/assessments/{assessment.id}/",
            {"responsible_engineer": self.other_designer.id}, format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)

        resp = self.api(self.designer).patch(
            f"/api/engineering/assessments/{assessment.id}/",
            {"responsible_engineer": self.cto.id, "assigned_approver": self.cto.id},
            format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)

        resp = self.api(self.other_designer).patch(
            f"/api/engineering/assessments/{assessment.id}/",
            {"title": "cross tenant"}, format="json",
        )
        self.assertEqual(resp.status_code, 404, resp.content)

    # 8
    def test_escalate_requires_reason_same_tenant_and_writes_audit(self):
        assessment = self.make_assessment()
        url = f"/api/engineering/assessments/{assessment.id}/escalate/"
        resp = self.api(self.designer).post(
            url, {"escalated_to": self.cto.id, "reason": "خارج از قاعده استاندارد"},
            format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertEqual(data["escalated_to"], self.cto.id)
        self.assertEqual(data["escalated_by"], self.designer.id)
        self.assertEqual(data["escalation_reason"], "خارج از قاعده استاندارد")
        self.assertIsNotNone(data["escalated_at"])
        self.assertTrue(AuditLog.objects.filter(
            model_name="EngineeringAssessment", action="update",
            object_id=assessment.id,
            changes__escalated_to=self.cto.id,
        ).exists())

        resp = self.api(self.designer).post(
            url, {"escalated_to": self.cto.id, "reason": "   "}, format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)

        resp = self.api(self.designer).post(
            url, {"escalated_to": self.other_designer.id, "reason": "دلیل"},
            format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)

        resp = self.api(self.supervisor).post(
            url, {"escalated_to": self.cto.id, "reason": "دلیل"}, format="json",
        )
        self.assertEqual(resp.status_code, 403, resp.content)

        resp = self.api(self.other_designer).post(
            url, {"escalated_to": self.other_designer.id, "reason": "دلیل"},
            format="json",
        )
        self.assertEqual(resp.status_code, 404, resp.content)

    # 9
    def test_create_report_version_snapshots_and_audit(self):
        assessment = self.make_assessment(
            assumptions="فرض ذخیره‌شده",
            inputs={"area_m2": 777, "tilt": 32},
            checklist={"grid": {"status": "missing", "note": "استعلام"}},
        )
        resp = self.api(self.designer).post(
            f"/api/engineering/assessments/{assessment.id}/reports/",
            {"summary": "خلاصه نسخه اول", "change_note": "ایجاد نسخه"},
            format="json",
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        data = resp.json()
        self.assertEqual(data["version"], 1)
        self.assertEqual(data["status"], "draft")
        self.assertEqual(data["assumptions_snapshot"], "فرض ذخیره‌شده")
        self.assertEqual(data["inputs_snapshot"], {"area_m2": 777, "tilt": 32})
        self.assertEqual(data["checklist_snapshot"]["grid"]["status"], "missing")
        self.assertIn("submit", data["available_actions"])
        self.assertTrue(AuditLog.objects.filter(
            model_name="EngineeringReportVersion", action="create",
            object_id=data["id"], tenant=self.tenant,
        ).exists())

        resp = self.api(self.designer).get(
            f"/api/engineering/assessments/{assessment.id}/",
        )
        self.assertEqual(resp.status_code, 200)
        detail = resp.json()
        self.assertEqual(detail["latest_report_status"], "draft")
        self.assertEqual(detail["latest_report_version"], 1)
        self.assertEqual(detail["reports_count"], 1)

        resp = self.api(self.designer).get(
            f"/api/engineering/assessments/{assessment.id}/reports/",
        )
        self.assertEqual(resp.status_code, 200)
        rows = resp.json()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], data["id"])

    # 10
    def test_submit_requires_responsible_approver_role_and_content(self):
        assessment = self.make_assessment()
        report = self.make_report(assessment)
        url = f"/api/engineering/report-versions/{report.id}/submit/"

        # Missing approver
        no_approver = self.make_assessment(
            inquiry=None, lead=self.lead, title="بدون تأییدکننده",
            assigned_approver=None,
        )
        r = self.make_report(no_approver, summary="ok")
        resp = self.api(self.designer).post(
            f"/api/engineering/report-versions/{r.id}/submit/", {}, format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)
        r.refresh_from_db()
        self.assertEqual(r.status, "draft")

        # Missing responsible engineer
        no_responsible = self.make_assessment(
            inquiry=None, lead=self.lead, title="بدون مهندس",
            responsible_engineer=None,
        )
        r = self.make_report(no_responsible, summary="ok")
        resp = self.api(self.designer).post(
            f"/api/engineering/report-versions/{r.id}/submit/", {}, format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)

        # Approver without an approver role
        bad_approver = self.make_assessment(
            inquiry=None, lead=self.lead, title="تأییدکننده نامعتبر",
            assigned_approver=self.ceo,
        )
        r = self.make_report(bad_approver, summary="ok")
        resp = self.api(self.designer).post(
            f"/api/engineering/report-versions/{r.id}/submit/", {}, format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)

        # Same person as responsible and approver
        same = self.make_assessment(
            inquiry=None, lead=self.lead, title="یکسان",
            responsible_engineer=self.cto, assigned_approver=self.cto,
        )
        r = self.make_report(same, summary="ok")
        resp = self.api(self.cto).post(
            f"/api/engineering/report-versions/{r.id}/submit/", {}, format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)

        # Empty summary and no file
        empty = self.make_assessment(
            inquiry=None, lead=self.lead, title="خالی",
        )
        r = self.make_report(empty, summary="")
        resp = self.api(self.designer).post(
            f"/api/engineering/report-versions/{r.id}/submit/", {}, format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)

        # Valid submit
        resp = self.api(self.designer).post(url, {}, format="json")
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertEqual(data["status"], "pending_approval")
        self.assertEqual(data["submitted_by"], self.designer.id)
        self.assertIsNotNone(data["submitted_at"])
        self.assertEqual(data["available_actions"], [])

        resp = self.api(self.cto).get(
            f"/api/engineering/report-versions/{report.id}/",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("approve", resp.json()["available_actions"])
        self.assertIn("reject", resp.json()["available_actions"])

        # Cannot submit twice
        resp = self.api(self.designer).post(url, {}, format="json")
        self.assertEqual(resp.status_code, 400, resp.content)

    # 11
    def test_approve_only_designated_approver_and_no_self_approval(self):
        assessment = self.make_assessment()
        report = self.make_report(assessment, summary="گزارش قابل تأیید")
        resp = self.api(self.designer).post(
            f"/api/engineering/report-versions/{report.id}/submit/",
            {}, format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        approve_url = f"/api/engineering/report-versions/{report.id}/approve/"

        for user in (self.pmo, self.sales, self.designer):
            resp = self.api(user).post(
                approve_url, {"comment": "تلاش"}, format="json",
            )
            self.assertEqual(resp.status_code, 403, f"{user.email}: {resp.content}")
        report.refresh_from_db()
        self.assertEqual(report.status, "pending_approval")

        resp = self.api(self.cto).post(
            approve_url, {"comment": "تأیید فنی"}, format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertEqual(data["status"], "approved")
        self.assertEqual(data["approved_by"], self.cto.id)
        self.assertIsNotNone(data["approved_at"])
        self.assertEqual(data["decision_note"], "تأیید فنی")
        self.assertIn("publish", data["available_actions"])
        self.assertTrue(AuditLog.objects.filter(
            model_name="EngineeringReportVersion", action="update",
            object_id=report.id, changes__decision="approved",
        ).exists())

        resp = self.api(self.cto).post(approve_url, {}, format="json")
        self.assertEqual(resp.status_code, 400, resp.content)

        # Responsible engineer cannot self-approve even if assigned as approver.
        self_assessment = self.make_assessment(
            inquiry=None, lead=self.lead, title="خودتأییدی",
            responsible_engineer=self.cto, assigned_approver=self.cto,
        )
        self_report = self.make_report(
            self_assessment, summary="x", status="pending_approval",
            submitted_by=self.cto, submitted_at=timezone.now(),
        )
        resp = self.api(self.cto).post(
            f"/api/engineering/report-versions/{self_report.id}/approve/",
            {}, format="json",
        )
        self.assertEqual(resp.status_code, 403, resp.content)
        self_report.refresh_from_db()
        self.assertEqual(self_report.status, "pending_approval")

        # Superuser bypass works.
        super_report = self.make_report(
            self.make_assessment(
                inquiry=None, lead=self.lead, title="مدیر سیستم",
            ),
            summary="y", status="pending_approval",
            submitted_by=self.designer, submitted_at=timezone.now(),
        )
        resp = self.api(self.superuser).post(
            f"/api/engineering/report-versions/{super_report.id}/approve/",
            {"comment": "bypass"}, format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json()["approved_by"], self.superuser.id)

    # 12
    def test_reject_requires_note_and_allows_new_version_with_snapshot(self):
        assessment = self.make_assessment(
            assumptions="فرض نسخه اول", inputs={"area_m2": 100},
        )
        report = self.make_report(assessment, summary="نسخه اول")
        resp = self.api(self.designer).post(
            f"/api/engineering/report-versions/{report.id}/submit/",
            {}, format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)

        # New version blocked while one is pending.
        resp = self.api(self.designer).post(
            f"/api/engineering/assessments/{assessment.id}/reports/",
            {"summary": "تلاش دوم"}, format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)

        reject_url = f"/api/engineering/report-versions/{report.id}/reject/"
        resp = self.api(self.cto).post(reject_url, {}, format="json")
        self.assertEqual(resp.status_code, 400, resp.content)
        resp = self.api(self.cto).post(reject_url, {"comment": "  "}, format="json")
        self.assertEqual(resp.status_code, 400, resp.content)

        resp = self.api(self.cto).post(
            reject_url, {"comment": "نیاز به اصلاح ورودی‌ها"}, format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertEqual(data["status"], "rejected")
        self.assertEqual(data["rejected_by"], self.cto.id)
        self.assertIsNotNone(data["rejected_at"])
        self.assertEqual(data["decision_note"], "نیاز به اصلاح ورودی‌ها")
        self.assertTrue(AuditLog.objects.filter(
            model_name="EngineeringReportVersion", action="update",
            object_id=report.id, changes__decision="rejected",
        ).exists())

        resp = self.api(self.cto).post(reject_url, {"comment": "دوباره"}, format="json")
        self.assertEqual(resp.status_code, 400, resp.content)

        resp = self.api(self.designer).patch(
            f"/api/engineering/assessments/{assessment.id}/",
            {"assumptions": "فرض اصلاح‌شده", "inputs": {"area_m2": 200}},
            format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)

        resp = self.api(self.designer).post(
            f"/api/engineering/assessments/{assessment.id}/reports/",
            {"summary": "نسخه دوم", "change_note": "اصلاح فرض"}, format="json",
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        v2 = resp.json()
        self.assertEqual(v2["version"], 2)
        self.assertEqual(v2["status"], "draft")
        self.assertEqual(v2["assumptions_snapshot"], "فرض اصلاح‌شده")
        self.assertEqual(v2["inputs_snapshot"], {"area_m2": 200})
        report.refresh_from_db()
        self.assertEqual(report.assumptions_snapshot, "فرض نسخه اول")

        resp = self.api(self.designer).get(
            f"/api/engineering/assessments/{assessment.id}/reports/",
        )
        self.assertEqual(len(resp.json()), 2)

    # 13
    def test_publish_requires_approved_and_supersedes_previous(self):
        assessment = self.make_assessment()
        now = timezone.now()
        v1 = EngineeringReportVersion.objects.create(
            assessment=assessment, version=1, status="approved",
            summary="v1", approved_by=self.cto, approved_at=now,
            created_by=self.designer,
        )
        v2 = EngineeringReportVersion.objects.create(
            assessment=assessment, version=2, status="approved",
            summary="v2", approved_by=self.cto, approved_at=now,
            created_by=self.designer,
        )
        draft = self.make_report(assessment, version=3, summary="draft")

        resp = self.api(self.sales).post(
            f"/api/engineering/report-versions/{v1.id}/publish/", {}, format="json",
        )
        self.assertEqual(resp.status_code, 403, resp.content)

        resp = self.api(self.cto).post(
            f"/api/engineering/report-versions/{draft.id}/publish/", {}, format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)

        resp = self.api(self.cto).post(
            f"/api/engineering/report-versions/{v1.id}/publish/", {}, format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertEqual(data["status"], "published")
        self.assertEqual(data["published_by"], self.cto.id)
        self.assertIsNotNone(data["published_at"])

        resp = self.api(self.pmo).post(
            f"/api/engineering/report-versions/{v2.id}/publish/", {}, format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        v1.refresh_from_db()
        v2.refresh_from_db()
        self.assertEqual(v1.status, "superseded")
        self.assertEqual(v2.status, "published")
        self.assertEqual(
            EngineeringReportVersion.objects.filter(
                assessment=assessment, status="published",
            ).count(),
            1,
        )
        self.assertTrue(AuditLog.objects.filter(
            model_name="EngineeringReportVersion", action="update",
            object_id=v2.id,
            changes__status=["approved", "published"],
        ).exists())

        resp = self.api(self.designer).get(
            f"/api/engineering/assessments/{assessment.id}/",
        )
        self.assertEqual(resp.json()["published_report_version"], 2)

    # 14
    def test_no_automatic_or_serializer_status_bypass(self):
        assessment = self.make_assessment()
        report = self.make_report(assessment, summary="draft")
        api = self.api(self.cto)

        resp = api.patch(
            f"/api/engineering/report-versions/{report.id}/",
            {"status": "approved", "approved_by": self.cto.id},
            format="json",
        )
        self.assertIn(resp.status_code, (403, 405), resp.content)
        report.refresh_from_db()
        self.assertEqual(report.status, "draft")
        self.assertIsNone(report.approved_by_id)

        resp = api.post(
            f"/api/engineering/report-versions/{report.id}/approve/",
            {}, format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)
        resp = api.post(
            f"/api/engineering/report-versions/{report.id}/publish/",
            {}, format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)

        resp = self.api(self.designer).patch(
            f"/api/engineering/assessments/{assessment.id}/",
            {
                "escalated_to": self.cto.id,
                "escalated_by": self.cto.id,
                "escalated_at": "2026-01-01T00:00:00Z",
                "escalation_reason": "تلاش دور زدن",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        data = resp.json()
        self.assertIsNone(data["escalated_to"])
        self.assertIsNone(data["escalated_at"])
        self.assertEqual(data["escalation_reason"], "")
        report.refresh_from_db()
        self.assertEqual(report.status, "draft")
        self.assertIsNone(report.published_by_id)

    # 15
    def test_attachment_upload_list_download_delete_permissions(self):
        assessment = self.make_assessment()
        upload = SimpleUploadedFile(
            "drawing.pdf", b"%PDF-1.4 drawing content",
            content_type="application/pdf",
        )
        resp = self.api(self.designer).post(
            "/api/engineering/attachments/",
            {
                "assessment": assessment.id,
                "kind": "drawing",
                "description": "نقشه چیدمان",
                "file": upload,
            },
            format="multipart",
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        data = resp.json()
        self.assertEqual(data["file_name"], "drawing.pdf")
        self.assertEqual(data["file_size"], len(b"%PDF-1.4 drawing content"))
        self.assertEqual(data["kind"], "drawing")
        self.assertEqual(data["uploaded_by"], self.designer.id)
        self.assertIn(f"/api/engineering/attachments/{data['id']}/download/", data["download_url"])
        self.assertNotIn("file", data)
        attachment = EngineeringAttachment.objects.get(pk=data["id"])
        media_name = attachment.file.name

        resp = self.api(self.supervisor).get(
            "/api/engineering/attachments/", {"assessment": assessment.id},
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        rows = self.results(resp)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], data["id"])
        self.assertNotIn("file", rows[0])

        resp = self.api(self.sales).get(
            f"/api/engineering/attachments/{data['id']}/download/",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("attachment", resp["Content-Disposition"].lower())
        self.assertEqual(
            b"".join(resp.streaming_content), b"%PDF-1.4 drawing content",
        )

        # Media path is not publicly served.
        self.assertEqual(self.api().get(f"/media/{media_name}").status_code, 404)

        self.assertEqual(
            self.api(self.other_designer).get(
                f"/api/engineering/attachments/{data['id']}/download/",
            ).status_code,
            404,
        )
        resp = self.api(self.other_designer).get(
            "/api/engineering/attachments/", {"assessment": assessment.id},
        )
        self.assertEqual(self.results(resp), [])
        self.assertEqual(
            self.api(self.client_user).get(
                f"/api/engineering/attachments/{data['id']}/download/",
            ).status_code,
            403,
        )
        self.assertEqual(
            self.api(self.supervisor).delete(
                f"/api/engineering/attachments/{data['id']}/",
            ).status_code,
            403,
        )
        resp = self.api(self.designer).delete(
            f"/api/engineering/attachments/{data['id']}/",
        )
        self.assertEqual(resp.status_code, 204, resp.content)
        self.assertFalse(EngineeringAttachment.objects.filter(pk=data["id"]).exists())
        self.assertTrue(AuditLog.objects.filter(
            model_name="EngineeringAttachment", action="delete",
            object_id=data["id"], tenant=self.tenant,
        ).exists())

    # 16
    def test_invalid_upload_extensions_and_size_rejected(self):
        assessment = self.make_assessment()
        api = self.api(self.designer)
        bad_ext = SimpleUploadedFile("notes.exe", b"mz", content_type="application/octet-stream")
        resp = api.post(
            "/api/engineering/attachments/",
            {"assessment": assessment.id, "kind": "other", "file": bad_ext},
            format="multipart",
        )
        self.assertEqual(resp.status_code, 400, resp.content)

        big = SimpleUploadedFile(
            "big.pdf", b"x" * (10 * 1024 * 1024 + 1),
            content_type="application/pdf",
        )
        resp = api.post(
            "/api/engineering/attachments/",
            {"assessment": assessment.id, "kind": "document", "file": big},
            format="multipart",
        )
        self.assertEqual(resp.status_code, 400, resp.content)

        bad_report = SimpleUploadedFile(
            "report.exe", b"mz", content_type="application/octet-stream",
        )
        resp = api.post(
            f"/api/engineering/assessments/{assessment.id}/reports/",
            {"summary": "گزارش", "file": bad_report},
            format="multipart",
        )
        self.assertEqual(resp.status_code, 400, resp.content)

        good_report = SimpleUploadedFile(
            "plan.pdf", b"%PDF-1.4 report", content_type="application/pdf",
        )
        resp = api.post(
            f"/api/engineering/assessments/{assessment.id}/reports/",
            {"summary": "گزارش با فایل", "file": good_report},
            format="multipart",
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        data = resp.json()
        self.assertTrue(data["has_file"])
        self.assertEqual(data["file_name"], "plan.pdf")
        self.assertNotIn("file", data)

    # 17
    def test_report_file_download_auth_and_missing_file(self):
        assessment = self.make_assessment()
        with_file = EngineeringReportVersion.objects.create(
            assessment=assessment, version=1, status="draft",
            summary="گزارش دارای فایل", created_by=self.designer,
            file=ContentFile(b"%PDF-1.4 report bytes", name="report.pdf"),
            original_filename="report.pdf",
        )
        without_file = self.make_report(assessment, version=2, summary="بدون فایل")

        resp = self.api(self.designer).get(
            f"/api/engineering/report-versions/{without_file.id}/download/",
        )
        self.assertEqual(resp.status_code, 404, resp.content)

        resp = self.api(self.sales).get(
            f"/api/engineering/report-versions/{with_file.id}/download/",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("report.pdf", resp["Content-Disposition"])
        self.assertEqual(b"".join(resp.streaming_content), b"%PDF-1.4 report bytes")

        resp = self.api(self.sales).get(
            f"/api/engineering/report-versions/{with_file.id}/",
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        detail = resp.json()
        self.assertTrue(detail["has_file"])
        self.assertEqual(detail["file_name"], "report.pdf")
        self.assertNotIn("file", detail)

        self.assertEqual(
            self.api(self.other_designer).get(
                f"/api/engineering/report-versions/{with_file.id}/download/",
            ).status_code,
            404,
        )
        self.assertEqual(
            self.api(self.client_user).get(
                f"/api/engineering/report-versions/{with_file.id}/download/",
            ).status_code,
            403,
        )
        self.assertIn(
            self.api().get(
                f"/api/engineering/report-versions/{with_file.id}/download/",
            ).status_code,
            (401, 403),
        )
