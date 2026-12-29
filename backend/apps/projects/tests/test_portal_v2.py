import os
import tempfile
from datetime import date
from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from openpyxl import Workbook

from apps.projects.models import Milestone, ProcurementItem, ProgressSnapshot
from .test_api import BaseProjectTest


class PortalV2Tests(BaseProjectTest):
    def setUp(self):
        super().setUp()
        self.project.status = "published"
        self.project.save(update_fields=["status"])

        self.wbs_proc = Milestone.objects.create(
            project=self.project, name="DSP-3 — Procurement", progress=40,
            weight=Decimal("50"),
        )
        self.wbs_install = Milestone.objects.create(
            project=self.project, name="DSP-5 — Installation", progress=20,
            weight=Decimal("50"),
        )
        # Unweighted milestone (contractual) must be excluded from /wbs/
        self.contract = Milestone.objects.create(
            project=self.project, name="DSP-0-1 — Effective and start", progress=100,
        )

    def test_portal_wbs_weighted_progress(self):
        c = self.api_client(self.project.client)
        r = c.get("/api/portal/projects/TEST-DRAFT/wbs/")
        self.assertEqual(r.status_code, 200, r.content)
        data = r.json()
        self.assertEqual(data["weighted_progress"], 30.0)
        self.assertEqual(len(data["items"]), 2)
        names = [m["name"] for m in data["items"]]
        self.assertNotIn(self.contract.name, names)
        self.assertEqual(float(data["items"][0]["weight"]), 50.0)

    def test_portal_wbs_returns_null_when_no_weights(self):
        self.wbs_proc.weight = 0
        self.wbs_proc.save(update_fields=["weight"])
        self.wbs_install.weight = 0
        self.wbs_install.save(update_fields=["weight"])
        c = self.api_client(self.project.client)
        r = c.get("/api/portal/projects/TEST-DRAFT/wbs/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIsNone(r.json()["weighted_progress"])
        self.assertEqual(r.json()["items"], [])

    def test_portal_procurement_hides_internal_fields(self):
        ProcurementItem.objects.create(
            project=self.project, name="PRO-010 — PV Modules", wbs_code="DSP-3",
            vendor="Secret Vendor", po_number="PO-123", status="in_transit",
            po_date=date(2026, 10, 1), expected_delivery=date(2027, 1, 15),
        )
        ProcurementItem.objects.create(
            project=self.project, name="Internal small item", is_long_lead=False,
        )
        c = self.api_client(self.project.client)
        r = c.get("/api/portal/projects/TEST-DRAFT/procurement/")
        self.assertEqual(r.status_code, 200, r.content)
        items = r.json()
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(item["name"], "PRO-010 — PV Modules")
        self.assertEqual(item["status"], "in_transit")
        self.assertNotIn("vendor", item)
        self.assertNotIn("po_number", item)
        self.assertNotIn("is_long_lead", item)

    def test_portal_reports_ordered_newest_first(self):
        ProgressSnapshot.objects.create(
            project=self.project, period=date(2026, 11, 1),
            e_progress=10, p_progress=10, c_progress=10, f_progress=10,
            narrative="November report",
        )
        ProgressSnapshot.objects.create(
            project=self.project, period=date(2026, 12, 1),
            e_progress=40, p_progress=30, c_progress=20, f_progress=10,
            narrative="December report",
        )
        c = self.api_client(self.project.client)
        r = c.get("/api/portal/projects/TEST-DRAFT/reports/")
        self.assertEqual(r.status_code, 200, r.content)
        data = r.json()
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]["period"], "2026-12-01")
        self.assertEqual(data[0]["narrative"], "December report")
        self.assertEqual(data[0]["overall_progress"], 25)
        self.assertEqual(data[1]["period"], "2026-11-01")

    def test_portal_detail_hides_sensitive_fields_and_shows_v2_counts(self):
        ProcurementItem.objects.create(project=self.project, name="Long lead item")
        ProgressSnapshot.objects.create(
            project=self.project, period=date(2026, 12, 1),
            e_progress=10, p_progress=20, c_progress=30, f_progress=40,
        )
        c = self.api_client(self.project.client)
        r = c.get("/api/portal/projects/TEST-DRAFT/")
        self.assertEqual(r.status_code, 200, r.content)
        data = r.json()
        for forbidden in ("budget", "currency", "lead", "created_by", "delay_cause"):
            self.assertNotIn(forbidden, data)
        self.assertEqual(data["procurement_count"], 1)
        self.assertEqual(data["reports_count"], 1)
        self.assertEqual(data["weighted_progress"], 30.0)

    def test_draft_project_hidden_from_portal_v2_endpoints(self):
        self.project.status = "draft"
        self.project.save(update_fields=["status"])
        c = self.api_client(self.project.client)
        for path in ("wbs", "procurement", "reports"):
            r = c.get(f"/api/portal/projects/TEST-DRAFT/{path}/")
            self.assertEqual(r.status_code, 404, path)

    def test_internal_can_read_procurement_and_reports(self):
        ProcurementItem.objects.create(
            project=self.project, name="Long lead item",
            vendor="Vendor X", po_number="PO-9",
        )
        ProcurementItem.objects.create(
            project=self.project, name="Small item", is_long_lead=False,
        )
        ProgressSnapshot.objects.create(
            project=self.project, period=date(2026, 12, 1),
            e_progress=1, p_progress=2, c_progress=3, f_progress=4,
        )
        c = self.api(self.user_planner)
        r = c.get("/api/projects/TEST-DRAFT/procurement/")
        self.assertEqual(r.status_code, 200, r.content)
        items = r.json()
        self.assertEqual(len(items), 2)
        self.assertIn("vendor", items[0])
        self.assertIn("po_number", items[0])

        r = c.get("/api/projects/TEST-DRAFT/reports/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(len(r.json()), 1)

    def test_client_cannot_access_internal_procurement_and_reports(self):
        c = self.api(self.user_client)
        for path in ("procurement", "reports"):
            r = c.get(f"/api/projects/TEST-DRAFT/{path}/")
            self.assertEqual(r.status_code, 403, path)


class ImportPortalV2CommandTests(BaseProjectTest):
    def test_import_weights_and_procurement_from_xlsx(self):
        Milestone.objects.create(
            project=self.project, name="DSP-3 — Procurement and Logistics",
        )
        wb = Workbook()
        ws = wb.active
        ws.title = "weights"
        ws.append(["project_code", "wbs_code", "weight"])
        ws.append(["TEST-DRAFT", "DSP-3", 48.3])
        ws2 = wb.create_sheet("procurement")
        ws2.append([
            "project_code", "name", "wbs_code", "description",
            "po_date", "expected_delivery", "status", "is_long_lead",
        ])
        ws2.append([
            "TEST-DRAFT", "PRO-010 — PV Modules", "DSP-3", "Long-lead modules",
            "2026-10-01", "2027-01-15", "in transit", "yes",
        ])
        ws2.append(["TEST-DRAFT", ""])  # skipped row

        tmp = tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False)
        tmp.close()
        try:
            wb.save(tmp.name)
            out = StringIO()
            call_command(
                "import_portal_v2", tmp.name, "--tenant", "BRD",
                stdout=out, stderr=StringIO(),
            )
        finally:
            os.unlink(tmp.name)

        milestone = Milestone.objects.get(project=self.project, name__startswith="DSP-3 ")
        self.assertEqual(milestone.weight, Decimal("48.30"))

        item = ProcurementItem.objects.get(project=self.project, name="PRO-010 — PV Modules")
        self.assertEqual(item.status, "in_transit")
        self.assertEqual(item.wbs_code, "DSP-3")
        self.assertEqual(str(item.po_date), "2026-10-01")
        self.assertEqual(str(item.expected_delivery), "2027-01-15")
        self.assertTrue(item.is_long_lead)
        self.assertEqual(ProcurementItem.objects.filter(project=self.project).count(), 1)
        self.assertIn("updated=1", out.getvalue())
