"""DEV-05: CSV/XLSX site import command tests."""
import csv
import tempfile
from decimal import Decimal
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from openpyxl import Workbook

from apps.projects.models import Package, Program, Project, Site
from core.models import AuditLog, Client, Role, Tenant, User

HEADERS = [
    "code", "program_code", "package", "name", "province", "city", "address",
    "latitude", "longitude", "unit_count", "capacity_per_unit_kw",
    "installation_type", "status",
]


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ImportSitesCommandTests(TestCase):
    def setUp(self):
        self.tenant = Tenant.objects.create(code="IM1", name="Import Tenant")
        self.other = Tenant.objects.create(code="IM2", name="Other Import Tenant")
        role = Role.objects.get(tenant=self.tenant, code="planner")
        self.actor = User.objects.create_user(
            username="import-actor", email="import-actor@test.local", password="x",
            tenant=self.tenant, role=role,
        )
        client = Client.objects.create(
            tenant=self.tenant, full_name="Import Client",
            company_name="Import Co", email="import-client@test.local",
        )
        self.project = Project.objects.create(
            tenant=self.tenant, code="IMP-P1", name="Import Project",
            client=client, created_by=self.actor,
        )
        self.program = Program.objects.create(
            tenant=self.tenant, project=self.project, code="PRG-IMP",
            name="Import Program", created_by=self.actor,
        )
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write_csv(self, rows, headers=HEADERS, filename="sites.csv"):
        path = Path(self.tmp.name) / filename
        with open(path, "w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(headers)
            for row in rows:
                if isinstance(row, dict):
                    writer.writerow([row.get(header, "") for header in headers])
                else:
                    writer.writerow(row)
        return str(path)

    def row(self, **overrides):
        data = {
            "code": "IMP-001",
            "program_code": self.program.code,
            "package": "",
            "name": "Import Site",
            "province": "Tehran",
            "city": "Tehran",
            "address": "Some address",
            "latitude": "35.689200",
            "longitude": "51.389000",
            "unit_count": "10",
            "capacity_per_unit_kw": "5.00",
            "installation_type": "roof",
            "status": "",
        }
        data.update(overrides)
        return data

    def run_import(self, path, **extra):
        stdout = StringIO()
        stderr = StringIO()
        call_command(
            "import_sites", path,
            tenant=self.tenant.code, actor=self.actor.email,
            stdout=stdout, stderr=stderr, **extra,
        )
        return stdout.getvalue(), stderr.getvalue()

    def test_csv_import_with_bom_persian_digits_and_package(self):
        path = self.write_csv([{
            "code": "IMP-PER-01",
            "program_code": "PRG-IMP",
            "package": "Tehran Package",
            "name": "Site One",
            "province": "Tehran",
            "city": "Tehran",
            "address": "Address One",
            "latitude": "35.689200",
            "longitude": "51.389000",
            "unit_count": "۴۰",
            "capacity_per_unit_kw": "۵٫۰۰",
            "installation_type": "roof",
            "status": "",
        }])
        stdout, stderr = self.run_import(path)
        self.assertIn("created=1", stdout)
        self.assertIn("updated=0", stdout)
        self.assertIn("skipped=0", stdout)
        self.assertIn("errors=0", stdout)
        self.assertEqual(stderr, "")

        site = Site.objects.get(tenant=self.tenant, code="IMP-PER-01")
        self.assertEqual(site.program_id, self.program.id)
        self.assertEqual(site.unit_count, 40)
        self.assertEqual(site.capacity_per_unit_kw, Decimal("5.00"))
        self.assertEqual(site.total_capacity_kw, Decimal("200.00"))
        self.assertEqual(site.latitude, Decimal("35.689200"))
        self.assertEqual(site.longitude, Decimal("51.389000"))
        self.assertEqual(site.installation_type, "roof")
        self.assertEqual(site.status, Site.Status.PLANNED)
        self.assertEqual(site.created_by_id, self.actor.id)
        self.assertEqual(site.package.name, "Tehran Package")
        self.assertEqual(site.package.province, "Tehran")
        self.assertTrue(site.code.startswith("IMP-PER-01"))

        audit = AuditLog.objects.filter(
            tenant=self.tenant, model_name="Site",
        ).order_by("-id").first()
        self.assertIsNotNone(audit)
        self.assertEqual(audit.changes.get("operation"), "import_sites")
        self.assertEqual(audit.changes.get("created"), 1)

    def test_csv_import_updates_existing_site_by_code(self):
        path = self.write_csv([self.row(code="IMP-UPD-1", unit_count="10")])
        self.run_import(path)
        site = Site.objects.get(tenant=self.tenant, code="IMP-UPD-1")
        self.assertEqual(site.total_capacity_kw, Decimal("50.00"))

        path2 = self.write_csv([
            self.row(
                code="IMP-UPD-1", unit_count="20", capacity_per_unit_kw="6.00",
                name="Updated Site", status="active",
            )
        ], filename="sites2.csv")
        stdout, stderr = self.run_import(path2)
        self.assertIn("created=0", stdout)
        self.assertIn("updated=1", stdout)
        self.assertIn("skipped=0", stdout)
        self.assertEqual(stderr, "")
        self.assertEqual(Site.objects.filter(tenant=self.tenant, code="IMP-UPD-1").count(), 1)
        site.refresh_from_db()
        self.assertEqual(site.unit_count, 20)
        self.assertEqual(site.total_capacity_kw, Decimal("120.00"))
        self.assertEqual(site.name, "Updated Site")
        self.assertEqual(site.status, Site.Status.ACTIVE)
        self.assertEqual(site.created_by_id, self.actor.id)
        self.assertEqual(AuditLog.objects.filter(
            tenant=self.tenant, model_name="Site",
            changes__operation="import_sites",
        ).count(), 2)

    def test_csv_import_skips_invalid_rows_and_reports_errors(self):
        rows = [
            self.row(code="IMP-VALID", package="Valid Pkg"),
            self.row(code="IMP-NO-CITY", city=""),
            self.row(code="IMP-LAT-ONLY", longitude=""),
            self.row(code="IMP-BAD-UNIT", unit_count="abc"),
            self.row(code="IMP-NO-PROGRAM", program_code="DOES-NOT-EXIST"),
            self.row(code="IMP-BAD-STATUS", status="bogus"),
        ]
        path = self.write_csv(rows)
        stdout, stderr = self.run_import(path)
        self.assertIn("created=1", stdout)
        self.assertIn("updated=0", stdout)
        self.assertIn("skipped=5", stdout)
        self.assertIn("errors=5", stdout)
        for row_number in range(3, 8):
            self.assertIn(f"[row {row_number}]", stderr)
        self.assertEqual(Site.objects.filter(tenant=self.tenant).count(), 1)
        self.assertTrue(Site.objects.filter(
            tenant=self.tenant, code="IMP-VALID",
        ).exists())
        # Invalid rows do not leave auto-created packages behind.
        self.assertEqual(Package.objects.filter(program=self.program).count(), 1)

    def test_strict_mode_rolls_back_everything_on_any_invalid_row(self):
        rows = [
            self.row(code="IMP-STRICT-OK", package="Strict Pkg"),
            self.row(code="IMP-STRICT-BAD", unit_count="0"),
        ]
        path = self.write_csv(rows)
        with self.assertRaises(CommandError):
            self.run_import(path, strict=True)
        self.assertEqual(Site.objects.filter(tenant=self.tenant).count(), 0)
        self.assertEqual(Package.objects.filter(program=self.program).count(), 0)
        self.assertFalse(AuditLog.objects.filter(
            tenant=self.tenant, model_name="Site",
            changes__operation="import_sites",
        ).exists())

    def test_dry_run_rolls_back_and_skips_audit(self):
        path = self.write_csv([self.row(code="IMP-DRY")])
        stdout, stderr = self.run_import(path, dry_run=True)
        self.assertIn("created=1", stdout)
        self.assertIn("dry_run=True", stdout)
        self.assertEqual(stderr, "")
        self.assertEqual(Site.objects.filter(tenant=self.tenant).count(), 0)
        self.assertEqual(Package.objects.filter(program=self.program).count(), 0)
        self.assertFalse(AuditLog.objects.filter(
            tenant=self.tenant, model_name="Site",
            changes__operation="import_sites",
        ).exists())

    def test_xlsx_import(self):
        path = Path(self.tmp.name) / "sites.xlsx"
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(HEADERS)
        sheet.append([
            "IMP-XLSX-1", self.program.code, "XLSX Pkg", "XLSX Site",
            "Fars", "Shiraz", "XLSX address",
            29.5918, 52.5837, 15, 10,
            "ground", "planned",
        ])
        workbook.save(path)
        stdout, stderr = self.run_import(str(path))
        self.assertIn("created=1", stdout)
        self.assertIn("skipped=0", stdout)
        self.assertEqual(stderr, "")
        site = Site.objects.get(tenant=self.tenant, code="IMP-XLSX-1")
        self.assertEqual(site.program_id, self.program.id)
        self.assertEqual(site.unit_count, 15)
        self.assertEqual(site.total_capacity_kw, Decimal("150.00"))
        self.assertEqual(site.latitude, Decimal("29.5918"))
        self.assertEqual(site.package.province, "Fars")

    def test_program_option_supplies_default_without_program_header(self):
        headers = [
            "province", "city", "unit_count", "capacity_per_unit_kw",
        ]
        path = self.write_csv(
            [["Tehran", "Tehran", "2", "50.00"]],
            headers=headers, filename="default_program.csv",
        )
        stdout, stderr = self.run_import(path, program=self.program.code)
        self.assertIn("created=1", stdout)
        self.assertEqual(stderr, "")
        site = Site.objects.get(tenant=self.tenant)
        self.assertEqual(site.program_id, self.program.id)
        self.assertEqual(site.total_capacity_kw, Decimal("100.00"))

    def test_command_errors_for_bad_inputs(self):
        headers = ["province", "city", "unit_count"]
        path = self.write_csv(
            [["Tehran", "Tehran", "2"]], headers=headers, filename="missing.csv",
        )
        with self.assertRaises(CommandError) as ctx:
            self.run_import(path)
        self.assertIn("missing columns", str(ctx.exception))

        path = self.write_csv([self.row()], filename="valid.csv")
        with self.assertRaises(CommandError):
            call_command(
                "import_sites", path, tenant="NO-SUCH-TENANT",
                actor=self.actor.email, stdout=StringIO(), stderr=StringIO(),
            )
        with self.assertRaises(CommandError):
            call_command(
                "import_sites", path, tenant=self.tenant.code,
                actor="nobody@test.local", stdout=StringIO(), stderr=StringIO(),
            )

        path = self.write_csv([], filename="empty.csv")
        with self.assertRaises(CommandError):
            self.run_import(path)

        # Unsupported extension is rejected cleanly.
        bad = Path(self.tmp.name) / "sites.txt"
        bad.write_text("province,city,unit_count\n", encoding="utf-8")
        with self.assertRaises(CommandError):
            self.run_import(str(bad))

    def test_row_cap_rejects_more_than_5000_rows(self):
        path = Path(self.tmp.name) / "too_many.csv"
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(",".join(HEADERS) + "\n")
            for index in range(5001):
                handle.write(
                    f"CAP-{index},{self.program.code},,Cap Site,Tehran,Tehran,,,"
                    "35.0,51.0,1,5.0,roof,planned\n"
                )
        with self.assertRaises(CommandError) as ctx:
            self.run_import(str(path))
        self.assertIn("too many rows", str(ctx.exception))
        self.assertEqual(Site.objects.filter(tenant=self.tenant).count(), 0)
