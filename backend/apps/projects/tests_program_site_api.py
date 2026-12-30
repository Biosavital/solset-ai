"""DEV-05: Program / Package / Site API tests."""
from decimal import Decimal
from uuid import UUID

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.crm.models import Lead
from apps.projects.models import Package, Program, Project, Site
from core.models import AuditLog, Client, Role, Tenant, User


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ProgramSiteApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(code="T1", name="Tenant One")
        cls.other_tenant = Tenant.objects.create(code="T2", name="Tenant Two")

        cls.reader_role = Role.objects.create(
            tenant=cls.tenant, code="site_reader", name="Site Reader",
            can_view_all_projects=True, can_create_project=False, can_edit_project=False,
        )
        cls.writer_role = Role.objects.create(
            tenant=cls.tenant, code="site_writer", name="Site Writer",
            can_view_all_projects=True, can_create_project=True, can_edit_project=True,
        )
        cls.blocked_role = Role.objects.create(
            tenant=cls.tenant, code="site_blocked", name="Site Blocked",
            can_view_all_projects=False, can_create_project=False, can_edit_project=False,
        )
        cls.portal_role, _ = Role.objects.update_or_create(
            tenant=cls.tenant, code="client",
            defaults={
                "name": "Client Portal", "can_view_all_projects": True,
                "can_create_project": True, "can_edit_project": True,
            },
        )
        cls.other_writer_role = Role.objects.create(
            tenant=cls.other_tenant, code="site_writer", name="Other Writer",
            can_view_all_projects=True, can_create_project=True, can_edit_project=True,
        )

        cls.reader = User.objects.create_user(
            username="site-reader", email="site-reader@test.local", password="x",
            tenant=cls.tenant, role=cls.reader_role,
        )
        cls.writer = User.objects.create_user(
            username="site-writer", email="site-writer@test.local", password="x",
            tenant=cls.tenant, role=cls.writer_role,
        )
        cls.blocked = User.objects.create_user(
            username="site-blocked", email="site-blocked@test.local", password="x",
            tenant=cls.tenant, role=cls.blocked_role,
        )
        cls.portal_user = User.objects.create_user(
            username="site-portal", email="site-portal@test.local", password="x",
            tenant=cls.tenant, role=cls.portal_role,
        )
        cls.other_writer = User.objects.create_user(
            username="site-other", email="site-other@test.local", password="x",
            tenant=cls.other_tenant, role=cls.other_writer_role,
        )
        cls.no_tenant = User.objects.create_user(
            username="site-no-tenant", email="site-no-tenant@test.local",
            password="x", tenant=None, role=None,
        )
        cls.superuser = User.objects.create_user(
            username="site-root", email="site-root@test.local", password="x",
            tenant=None, role=None, is_staff=True, is_superuser=True,
        )

        cls.client_one = Client.objects.create(
            tenant=cls.tenant, full_name="Client One",
            company_name="Client Co", email="client1@test.local",
        )
        cls.client_two = Client.objects.create(
            tenant=cls.other_tenant, full_name="Client Two",
            company_name="Other Co", email="client2@test.local",
        )

    def setUp(self):
        self.project = Project.objects.create(
            tenant=self.tenant, code="P-T1", name="Project T1",
            client=self.client_one, created_by=self.writer,
        )
        self.other_project = Project.objects.create(
            tenant=self.other_tenant, code="P-T2", name="Project T2",
            client=self.client_two, created_by=self.other_writer,
        )
        self.program = Program.objects.create(
            tenant=self.tenant, project=self.project, code="PRG-T1",
            name="Program T1", created_by=self.writer,
        )
        self.other_program = Program.objects.create(
            tenant=self.other_tenant, project=self.other_project, code="PRG-T2",
            name="Program T2", created_by=self.other_writer,
        )
        self.package = Package.objects.create(
            program=self.program, name="Tehran", province="Tehran",
        )
        self.other_package = Package.objects.create(
            program=self.other_program, name="Fars", province="Fars",
        )
        self.second_package = Package.objects.create(
            program=self.program, name="Fars", province="Fars",
        )
        self.lead = Lead.objects.create(
            tenant=self.tenant, title="Lead T1", contact_name="Ali",
            phone="09120000001", owner=self.writer,
        )
        self.other_lead = Lead.objects.create(
            tenant=self.other_tenant, title="Lead T2", contact_name="Sara",
            phone="09120000002", owner=self.other_writer,
        )

    def api(self, user=None):
        client = APIClient()
        if user is not None:
            client.force_authenticate(user=user)
        return client

    def results(self, response):
        data = response.json()
        return data if isinstance(data, list) else data.get("results", [])

    def make_site(self, tenant=None, program=None, **overrides):
        data = {
            "tenant": tenant or self.tenant,
            "program": self.program if program is None else program,
            "province": "Tehran",
            "city": "Tehran",
            "unit_count": 10,
            "capacity_per_unit_kw": Decimal("5.00"),
        }
        data.update(overrides)
        return Site.objects.create(**data)

    # ----- Access control -----

    def test_anonymous_rejected_on_all_dev05_endpoints(self):
        anon = self.api()
        for url in (
            "/api/sites/", "/api/sites/map/", "/api/programs/", "/api/packages/",
        ):
            r = anon.get(url)
            self.assertIn(r.status_code, (401, 403), url)
        r = anon.post("/api/sites/", {}, format="json")
        self.assertIn(r.status_code, (401, 403))

    def test_read_only_writer_blocked_and_portal_blocked(self):
        self.assertEqual(self.api(self.no_tenant).get("/api/sites/").status_code, 403)
        self.assertEqual(self.api(self.blocked).get("/api/sites/").status_code, 403)
        self.assertEqual(self.api(self.blocked).get("/api/sites/map/").status_code, 403)
        self.assertEqual(self.api(self.portal_user).get("/api/sites/").status_code, 403)
        self.assertEqual(self.api(self.portal_user).get("/api/programs/").status_code, 403)

        reader = self.api(self.reader)
        self.assertEqual(reader.get("/api/sites/").status_code, 200)
        self.assertEqual(reader.get("/api/sites/map/").status_code, 200)
        self.assertEqual(reader.get("/api/programs/").status_code, 200)
        self.assertEqual(reader.get("/api/packages/").status_code, 200)
        self.assertEqual(
            reader.post("/api/programs/", {
                "project": str(self.project.id), "name": "Nope",
            }, format="json").status_code,
            403,
        )
        self.assertEqual(
            reader.post("/api/sites/", {
                "program": self.program.id, "province": "Tehran",
                "city": "Tehran", "unit_count": 1,
                "capacity_per_unit_kw": "5.00",
            }, format="json").status_code,
            403,
        )
        self.assertEqual(
            reader.post("/api/packages/", {
                "program": self.program.id, "name": "Nope",
            }, format="json").status_code,
            403,
        )

    def test_superuser_allowed(self):
        site = self.make_site(code="SUP-1")
        api = self.api(self.superuser)
        self.assertEqual(api.get("/api/sites/").status_code, 200)
        self.assertEqual(api.get(f"/api/sites/{site.id}/").status_code, 200)
        self.assertEqual(api.get("/api/programs/").status_code, 200)
        self.assertEqual(
            api.post("/api/programs/", {
                "project": str(self.other_project.id), "name": "Root Program",
            }, format="json").status_code,
            201,
        )

    # ----- Tenant isolation -----

    def test_tenant_scoping_and_cross_tenant_404(self):
        own = self.make_site(code="OWN-1")
        foreign = self.make_site(
            tenant=self.other_tenant, program=self.other_program, code="FOR-1",
        )
        api = self.api(self.reader)

        site_ids = {row["id"] for row in self.results(api.get("/api/sites/"))}
        self.assertEqual(site_ids, {own.id})
        self.assertEqual(api.get(f"/api/sites/{foreign.id}/").status_code, 404)
        self.assertEqual(
            self.api(self.writer).patch(
                f"/api/sites/{foreign.id}/", {"status": "active"}, format="json",
            ).status_code,
            404,
        )

        program_ids = {row["id"] for row in self.results(api.get("/api/programs/"))}
        self.assertEqual(program_ids, {self.program.id})
        self.assertEqual(api.get(f"/api/programs/{self.other_program.id}/").status_code, 404)
        self.assertEqual(
            self.api(self.writer).patch(
                f"/api/programs/{self.other_program.id}/",
                {"name": "Hacked"}, format="json",
            ).status_code,
            404,
        )

        package_ids = {row["id"] for row in self.results(api.get("/api/packages/"))}
        self.assertEqual(package_ids, {self.package.id, self.second_package.id})
        self.assertEqual(api.get(f"/api/packages/{self.other_package.id}/").status_code, 404)
        self.assertEqual(
            self.api(self.writer).patch(
                f"/api/packages/{self.other_package.id}/",
                {"name": "Hacked"}, format="json",
            ).status_code,
            404,
        )

    def test_cross_tenant_relations_rejected(self):
        writer = self.api(self.writer)
        r = writer.post("/api/programs/", {
            "project": str(self.other_project.id), "name": "Bad Program",
        }, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("project", r.json())

        r = writer.post("/api/packages/", {
            "program": self.other_program.id, "name": "Bad Package",
        }, format="json")
        self.assertEqual(r.status_code, 400)

        r = writer.post("/api/sites/", {
            "program": self.other_program.id, "province": "Tehran",
            "city": "Tehran", "unit_count": 1, "capacity_per_unit_kw": "5.00",
        }, format="json")
        self.assertEqual(r.status_code, 400)

        r = writer.post("/api/sites/", {
            "lead": self.other_lead.id, "province": "Tehran",
            "city": "Tehran", "unit_count": 1, "capacity_per_unit_kw": "5.00",
        }, format="json")
        self.assertEqual(r.status_code, 400)

        own_site = self.make_site(code="OWN-PATCH")
        r = writer.patch(
            f"/api/sites/{own_site.id}/", {"program": self.other_program.id},
            format="json",
        )
        self.assertEqual(r.status_code, 400)

    def test_superuser_sees_all_tenants(self):
        own = self.make_site(code="ROOT-OWN")
        foreign = self.make_site(
            tenant=self.other_tenant, program=self.other_program, code="ROOT-FOR",
        )
        api = self.api(self.superuser)
        ids = {row["id"] for row in self.results(api.get("/api/sites/"))}
        self.assertEqual(ids, {own.id, foreign.id})
        program_ids = {row["id"] for row in self.results(api.get("/api/programs/"))}
        self.assertEqual(program_ids, {self.program.id, self.other_program.id})

    # ----- Program / Package CRUD -----

    def test_program_create_retrieve_update_and_duplicate_code(self):
        writer = self.api(self.writer)
        r = writer.post("/api/programs/", {
            "project": str(self.project.id),
            "name": "Program Two",
            "code": "CUSTOM-PR",
            "description": "Multi-site program",
        }, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        data = r.json()
        self.assertEqual(data["code"], "CUSTOM-PR")
        self.assertEqual(data["project_code"], "P-T1")
        self.assertEqual(data["project_name"], "Project T1")
        self.assertEqual(data["status"], "draft")
        self.assertEqual(data["sites_count"], 0)

        r = writer.post("/api/programs/", {
            "project": str(self.project.id), "name": "Program Three",
        }, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertTrue(r.json()["code"].startswith("T1-PR-"))

        r = writer.post("/api/programs/", {
            "project": str(self.project.id), "name": "Duplicate",
            "code": "CUSTOM-PR",
        }, format="json")
        self.assertEqual(r.status_code, 400)

        program_id = data["id"]
        r = writer.patch(f"/api/programs/{program_id}/", {
            "name": "Program Two Updated", "status": "active",
        }, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["name"], "Program Two Updated")
        self.assertEqual(r.json()["status"], "active")

        self.assertEqual(writer.delete(f"/api/programs/{program_id}/").status_code, 405)
        self.assertTrue(AuditLog.objects.filter(
            model_name="Program", object_id=program_id, action="create",
        ).exists())

    def test_program_aggregates_and_packages(self):
        program = Program.objects.create(
            tenant=self.tenant, project=self.project, name="Aggregate Program",
        )
        package = Package.objects.create(
            program=program, name="Tehran", province="Tehran",
        )
        self.make_site(
            program=program, package=package, province="Tehran", city="Tehran",
            unit_count=10, capacity_per_unit_kw=Decimal("50.00"),
            status=Site.Status.ACTIVE,
        )
        self.make_site(
            program=program, package=package, province="Tehran", city="Tehran",
            unit_count=2, capacity_per_unit_kw=Decimal("100.00"),
        )
        self.make_site(
            program=program, province="Fars", city="Shiraz",
            unit_count=100, capacity_per_unit_kw=Decimal("100.00"),
        )
        r = self.api(self.reader).get(f"/api/programs/{program.id}/")
        self.assertEqual(r.status_code, 200, r.content)
        data = r.json()
        self.assertEqual(data["sites_count"], 3)
        self.assertEqual(data["total_units"], 112)
        self.assertEqual(Decimal(data["total_capacity_kw"]), Decimal("10700.00"))
        self.assertEqual(data["province_distribution"], {"Tehran": 12, "Fars": 100})
        self.assertEqual(
            data["scale_breakdown"],
            {"micro": 2, "small": 0, "medium": 1, "large": 0},
        )
        self.assertEqual(data["packages_count"], 1)
        self.assertEqual(data["packages"][0]["name"], "Tehran")
        self.assertEqual(data["packages"][0]["sites_count"], 2)
        self.assertEqual(Decimal(data["packages"][0]["total_capacity_kw"]), Decimal("700.00"))

        r = self.api(self.reader).get("/api/programs/?project=P-T1")
        self.assertEqual(r.status_code, 200)
        ids = {row["id"] for row in self.results(r)}
        self.assertIn(program.id, ids)
        self.assertNotIn(self.other_program.id, ids)

    def test_package_create_update_duplicate(self):
        writer = self.api(self.writer)
        r = writer.post("/api/packages/", {
            "program": self.program.id, "name": "Isfahan", "province": "Isfahan",
        }, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["program_code"], "PRG-T1")
        self.assertEqual(r.json()["sites_count"], 0)
        package_id = r.json()["id"]

        r = writer.post("/api/packages/", {
            "program": self.program.id, "name": "Isfahan",
        }, format="json")
        self.assertEqual(r.status_code, 400)

        r = writer.patch(f"/api/packages/{package_id}/", {
            "description": "Updated", "province": "Isfahan",
        }, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["description"], "Updated")

        # Same package name is allowed in another program.
        second_program = Program.objects.create(
            tenant=self.tenant, project=self.project, name="Second Program",
        )
        r = writer.post("/api/packages/", {
            "program": second_program.id, "name": "Isfahan",
        }, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertTrue(AuditLog.objects.filter(
            model_name="Package", object_id=package_id, action="create",
        ).exists())

    # ----- Site CRUD -----

    def test_site_create_update_and_audit(self):
        writer = self.api(self.writer)
        payload = {
            "program": self.program.id,
            "package": self.package.id,
            "province": "Fars",
            "city": "Shiraz",
            "name": "Shiraz Site",
            "address": "Site address",
            "latitude": "29.591800",
            "longitude": "52.583700",
            "unit_count": 20,
            "capacity_per_unit_kw": "5.00",
            "installation_type": "ground",
            "status": "planned",
        }
        r = writer.post("/api/sites/", payload, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        data = r.json()
        site_id = data["id"]
        self.assertTrue(data["code"].startswith("T1-ST-"))
        self.assertEqual(Decimal(data["total_capacity_kw"]), Decimal("100.00"))
        self.assertEqual(data["scale_band"], "micro")
        self.assertEqual(data["program_code"], "PRG-T1")
        self.assertEqual(data["program_name"], "Program T1")
        self.assertEqual(data["package_name"], "Tehran")
        self.assertEqual(data["project_code"], "P-T1")
        self.assertEqual(data["latitude"], "29.591800")
        self.assertEqual(data["source_inquiry_site"], None)

        r = writer.patch(f"/api/sites/{site_id}/", {
            "unit_count": 500, "capacity_per_unit_kw": "10.00",
            "status": "cancelled",
        }, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(Decimal(r.json()["total_capacity_kw"]), Decimal("5000.00"))
        self.assertEqual(r.json()["scale_band"], "small")
        self.assertEqual(r.json()["status"], "cancelled")
        self.assertEqual(r.json()["code"], data["code"])

        self.assertTrue(AuditLog.objects.filter(
            model_name="Site", object_id=site_id, action="create",
        ).exists())
        self.assertTrue(AuditLog.objects.filter(
            model_name="Site", object_id=site_id, action="update",
        ).exists())
        self.assertEqual(writer.delete(f"/api/sites/{site_id}/").status_code, 405)

    def test_site_lead_only_and_validation_errors(self):
        writer = self.api(self.writer)
        r = writer.post("/api/sites/", {
            "lead": self.lead.id, "province": "Tehran", "city": "Tehran",
            "unit_count": 1, "capacity_per_unit_kw": "10.00",
        }, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertIsNone(r.json()["program"])
        self.assertEqual(r.json()["lead"], self.lead.id)

        base = {
            "province": "Tehran", "city": "Tehran",
            "unit_count": 1, "capacity_per_unit_kw": "10.00",
        }
        # Neither program nor lead.
        r = writer.post("/api/sites/", base, format="json")
        self.assertEqual(r.status_code, 400)
        # Package without program.
        r = writer.post("/api/sites/", {
            **base, "package": self.package.id,
        }, format="json")
        self.assertEqual(r.status_code, 400)
        # Package belonging to another program.
        r = writer.post("/api/sites/", {
            **base, "program": self.program.id, "package": self.second_package.id,
        }, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        other_program = Program.objects.create(
            tenant=self.tenant, project=self.project, name="Another Program",
        )
        third_package = Package.objects.create(program=other_program, name="Qom")
        r = writer.post("/api/sites/", {
            **base, "program": self.program.id, "package": third_package.id,
        }, format="json")
        self.assertEqual(r.status_code, 400)
        # Coordinates must be both-or-neither and within bounds.
        r = writer.post("/api/sites/", {
            **base, "program": self.program.id, "latitude": "35.6892",
        }, format="json")
        self.assertEqual(r.status_code, 400)
        r = writer.post("/api/sites/", {
            **base, "program": self.program.id,
            "latitude": "95.0000", "longitude": "51.3890",
        }, format="json")
        self.assertEqual(r.status_code, 400)
        # Invalid capacity and unit count.
        r = writer.post("/api/sites/", {
            "program": self.program.id, "province": "Tehran", "city": "Tehran",
            "unit_count": 1, "capacity_per_unit_kw": "0",
        }, format="json")
        self.assertEqual(r.status_code, 400)
        r = writer.post("/api/sites/", {
            "program": self.program.id, "province": "Tehran", "city": "Tehran",
            "unit_count": 0, "capacity_per_unit_kw": "10.00",
        }, format="json")
        self.assertEqual(r.status_code, 400)

    def test_site_list_filters(self):
        s1 = self.make_site(code="F-1", province="Tehran", unit_count=10,
                            capacity_per_unit_kw=Decimal("50.00"))
        s2 = self.make_site(code="F-2", province="Fars", city="Shiraz",
                            unit_count=20, capacity_per_unit_kw=Decimal("100.00"))
        s3 = self.make_site(code="F-3", province="Tehran", unit_count=100,
                            capacity_per_unit_kw=Decimal("100.00"))
        api = self.api(self.reader)
        r = api.get("/api/sites/?province=Tehran&scale=micro")
        self.assertEqual(r.status_code, 200)
        self.assertEqual({row["id"] for row in self.results(r)}, {s1.id})
        r = api.get("/api/sites/?min_capacity=1000&max_capacity=5000")
        self.assertEqual({row["id"] for row in self.results(r)}, {s2.id})
        r = api.get("/api/sites/?search=Fars")
        self.assertEqual({row["id"] for row in self.results(r)}, {s2.id})
        r = api.get("/api/sites/?project=P-T1")
        self.assertEqual({row["id"] for row in self.results(r)}, {s1.id, s2.id, s3.id})

    # ----- Map endpoint -----

    def test_map_payload_summaries_and_unmapped(self):
        s1 = self.make_site(
            code="M-1", province="Tehran", unit_count=10,
            capacity_per_unit_kw=Decimal("50.00"),
            latitude=Decimal("35.689200"), longitude=Decimal("51.389000"),
            status=Site.Status.ACTIVE, installation_type=Site.InstallationType.ROOF,
        )
        s2 = self.make_site(
            code="M-2", province="Fars", city="Shiraz", unit_count=20,
            capacity_per_unit_kw=Decimal("100.00"),
            latitude=Decimal("29.591800"), longitude=Decimal("52.583700"),
        )
        s3 = self.make_site(
            code="M-3", province="Tehran", unit_count=100,
            capacity_per_unit_kw=Decimal("100.00"),
            latitude=Decimal("35.700000"), longitude=Decimal("51.400000"),
        )
        self.make_site(
            code="M-4", province="Tehran", unit_count=5,
            capacity_per_unit_kw=Decimal("10.00"),
        )
        self.make_site(
            tenant=self.other_tenant, program=self.other_program, code="M-OTHER",
            province="Fars", unit_count=200,
            capacity_per_unit_kw=Decimal("100.00"),
            latitude=Decimal("29.600000"), longitude=Decimal("52.500000"),
        )

        api = self.api(self.reader)
        r = api.get("/api/sites/map/")
        self.assertEqual(r.status_code, 200, r.content)
        data = r.json()
        self.assertEqual(data["count"], 3)
        self.assertEqual(data["unmapped_count"], 1)
        self.assertEqual(data["total_count"], 4)
        self.assertEqual(data["total_units"], 135)
        self.assertEqual(Decimal(data["total_capacity_kw"]), Decimal("12550.00"))
        self.assertEqual({f["id"] for f in data["features"]}, {s1.id, s2.id, s3.id})
        feature = next(f for f in data["features"] if f["id"] == s1.id)
        self.assertEqual(feature["code"], "M-1")
        self.assertEqual(feature["latitude"], "35.689200")
        self.assertEqual(feature["longitude"], "51.389000")
        self.assertEqual(feature["program_id"], self.program.id)
        self.assertEqual(feature["project_code"], "P-T1")
        self.assertEqual(feature["scale_band"], "micro")
        self.assertEqual(feature["installation_type"], "roof")
        self.assertEqual(feature["status"], "active")

        self.assertEqual(len(data["by_province"]), 2)
        by_province = {row["province"]: row for row in data["by_province"]}
        self.assertEqual(by_province["Tehran"]["site_count"], 3)
        self.assertEqual(by_province["Tehran"]["unit_count"], 115)
        self.assertEqual(Decimal(by_province["Tehran"]["total_capacity_kw"]), Decimal("10550.00"))
        self.assertEqual(by_province["Fars"]["site_count"], 1)
        self.assertEqual(data["by_status"]["planned"], 3)
        self.assertEqual(data["by_status"]["active"], 1)

        superuser_map = self.api(self.superuser).get("/api/sites/map/").json()
        self.assertEqual(superuser_map["count"], 4)
        self.assertEqual(superuser_map["total_count"], 5)
        self.assertEqual(superuser_map["total_units"], 335)

    def test_map_filters(self):
        s1 = self.make_site(
            code="MF-1", province="Tehran", unit_count=10,
            capacity_per_unit_kw=Decimal("50.00"),
            latitude=Decimal("35.689200"), longitude=Decimal("51.389000"),
            status=Site.Status.ACTIVE, installation_type=Site.InstallationType.ROOF,
        )
        s2 = self.make_site(
            code="MF-2", province="Fars", city="Shiraz", unit_count=20,
            capacity_per_unit_kw=Decimal("100.00"),
            latitude=Decimal("29.591800"), longitude=Decimal("52.583700"),
        )
        s3 = self.make_site(
            code="MF-3", province="Tehran", unit_count=100,
            capacity_per_unit_kw=Decimal("100.00"),
            latitude=Decimal("35.700000"), longitude=Decimal("51.400000"),
        )
        s4 = self.make_site(
            code="MF-4", province="Tehran", unit_count=5,
            capacity_per_unit_kw=Decimal("10.00"),
        )
        api = self.api(self.reader)

        data = api.get("/api/sites/map/?province=Tehran").json()
        self.assertEqual({f["id"] for f in data["features"]}, {s1.id, s3.id})
        self.assertEqual(data["count"], 2)
        self.assertEqual(data["unmapped_count"], 1)
        self.assertEqual(data["total_count"], 3)
        self.assertEqual(data["total_units"], 115)

        data = api.get("/api/sites/map/?status=active").json()
        self.assertEqual({f["id"] for f in data["features"]}, {s1.id})

        data = api.get("/api/sites/map/?scale=micro").json()
        self.assertEqual({f["id"] for f in data["features"]}, {s1.id})
        self.assertEqual(data["unmapped_count"], 1)
        self.assertEqual(data["total_count"], 2)
        self.assertEqual(Decimal(data["total_capacity_kw"]), Decimal("550.00"))

        data = api.get("/api/sites/map/?min_capacity=1000&max_capacity=5000").json()
        self.assertEqual({f["id"] for f in data["features"]}, {s2.id})
        self.assertEqual(data["total_count"], 1)

        data = api.get("/api/sites/map/?installation_type=roof").json()
        self.assertEqual({f["id"] for f in data["features"]}, {s1.id})

        data = api.get("/api/sites/map/?search=Fars").json()
        self.assertEqual({f["id"] for f in data["features"]}, {s2.id})

        data = api.get("/api/sites/map/?program=%d" % self.other_program.id).json()
        self.assertEqual(data["count"], 0)
        self.assertEqual(data["total_count"], 0)

        data = api.get("/api/sites/map/?project=P-T1").json()
        self.assertEqual(data["total_count"], 4)
        data = api.get("/api/sites/map/?project=%s" % str(self.project.id)).json()
        self.assertEqual(data["total_count"], 4)

        # Invalid filters fail closed to an empty result rather than 500.
        data = api.get("/api/sites/map/?program=not-a-number").json()
        self.assertEqual(data["count"], 0)
        self.assertEqual(data["total_count"], 0)
        data = api.get("/api/sites/map/?min_capacity=abc").json()
        self.assertEqual(data["count"], 3)
        self.assertEqual(data["unmapped_count"], 1)

    # ----- Lead -> Program adoption -----

    def test_adopt_lead_sites_action(self):
        self.project.lead = self.lead
        self.project.save(update_fields=["lead"])
        site_yazd = Site.objects.create(
            tenant=self.tenant, lead=self.lead, province="Yazd", city="Yazd",
            unit_count=2, capacity_per_unit_kw=Decimal("5.00"),
        )
        site_kerman = Site.objects.create(
            tenant=self.tenant, lead=self.lead, province="Kerman", city="Kerman",
            unit_count=3, capacity_per_unit_kw=Decimal("5.00"),
        )
        writer = self.api(self.writer)
        r = writer.post(f"/api/programs/{self.program.id}/adopt-lead-sites/", {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["assigned"], 2)
        self.assertEqual(r.json()["packages_created"], 2)
        self.assertEqual(r.json()["program"]["sites_count"], 2)

        for site in (site_yazd, site_kerman):
            site.refresh_from_db()
            self.assertEqual(site.program_id, self.program.id)
            self.assertIsNotNone(site.package_id)
            self.assertEqual(site.package.name, site.province)
        self.assertTrue(
            {"Yazd", "Kerman"}.issubset(
                set(self.program.packages.values_list("name", flat=True))
            )
        )

        r = writer.post(f"/api/programs/{self.program.id}/adopt-lead-sites/", {}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["assigned"], 0)
        self.assertEqual(r.json()["packages_created"], 0)

        self.assertEqual(
            self.api(self.reader).post(
                f"/api/programs/{self.program.id}/adopt-lead-sites/", {}, format="json",
            ).status_code,
            403,
        )
        self.assertEqual(
            writer.post(
                f"/api/programs/{self.other_program.id}/adopt-lead-sites/", {}, format="json",
            ).status_code,
            404,
        )
