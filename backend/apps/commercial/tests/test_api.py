"""DEV-07b: Commercial API tests (28 API tests)."""
from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.commercial.models import (
    Approval,
    Contract,
    ContractPackage,
    ContractSite,
    Proposal,
    ProposalVersion,
)
from apps.commercial.services import (
    create_contract,
    create_proposal,
    decide_proposal_version,
    submit_proposal_version,
)
from apps.crm.models import Lead, PublicInquiry
from apps.projects.models import Package, Program, Project, Site
from core.models import AuditLog, Client, Role, Tenant, User

PROPOSALS_URL = "/api/commercial/proposals/"
CONTRACTS_URL = "/api/commercial/contracts/"
APPROVALS_URL = "/api/commercial/approvals/"


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class CommercialApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(code="COM-A1", name="Commercial API One")
        cls.other_tenant = Tenant.objects.create(code="COM-A2", name="Commercial API Two")

        cls.sales_role = Role.objects.get(tenant=cls.tenant, code="sales")
        cls.cto_role = Role.objects.get(tenant=cls.tenant, code="CTO")
        cls.ceo_role = Role.objects.get(tenant=cls.tenant, code="ceo")
        cls.accountant_role = Role.objects.get(tenant=cls.tenant, code="accountant")
        cls.designer_role = Role.objects.get(
            tenant=cls.tenant, code="design_engineer",
        )
        cls.limited_role = Role.objects.create(
            tenant=cls.tenant,
            code="limited-test",
            name="Limited Test",
            can_view_all_projects=True,
            can_manage_commercial=False,
        )
        cls.client_role, _ = Role.objects.update_or_create(
            tenant=cls.tenant,
            code="client",
            defaults={
                "name": "Client Portal",
                "can_view_all_projects": True,
                "can_manage_commercial": False,
            },
        )
        cls.other_sales_role = Role.objects.get(
            tenant=cls.other_tenant, code="sales",
        )

        def make_user(username, tenant, role, **extra):
            return User.objects.create_user(
                username=username,
                email=f"{username}@test.local",
                password="x",
                tenant=tenant,
                role=role,
                **extra,
            )

        cls.sales = make_user("com-sales", cls.tenant, cls.sales_role, full_name="Sales")
        cls.cto = make_user("com-cto", cls.tenant, cls.cto_role, full_name="CTO")
        cls.ceo = make_user("com-ceo", cls.tenant, cls.ceo_role, full_name="CEO")
        cls.accountant = make_user(
            "com-accountant", cls.tenant, cls.accountant_role, full_name="Accountant",
        )
        cls.designer = make_user(
            "com-designer", cls.tenant, cls.designer_role, full_name="Designer",
        )
        cls.limited = make_user(
            "com-limited", cls.tenant, cls.limited_role, full_name="Limited",
        )
        cls.client_user = make_user(
            "com-client", cls.tenant, cls.client_role, full_name="Client Portal",
        )
        cls.other_sales = make_user(
            "com-other-sales", cls.other_tenant, cls.other_sales_role,
            full_name="Other Sales",
        )
        cls.no_tenant = User.objects.create_user(
            username="com-no-tenant",
            email="com-no-tenant@test.local",
            password="x",
            tenant=None,
            role=None,
        )
        cls.superuser = User.objects.create_user(
            username="com-root",
            email="com-root@test.local",
            password="x",
            tenant=None,
            role=None,
            is_staff=True,
            is_superuser=True,
        )

    def setUp(self):
        self.client_obj = Client.objects.create(
            tenant=self.tenant,
            full_name="Commercial Client",
            company_name="Commercial Co",
            email="api-client@test.local",
        )
        self.other_client_obj = Client.objects.create(
            tenant=self.other_tenant,
            full_name="Other Commercial Client",
            company_name="Other Co",
            email="api-other-client@test.local",
        )
        self.inquiry = PublicInquiry.objects.create(
            tenant=self.tenant,
            full_name="Ali",
            email="ali-api@test.local",
            phone="09120000301",
            title="10kW rooftop API",
            unit_count=2,
            capacity_per_unit_kw=Decimal("5.00"),
            total_capacity_kw=Decimal("10.00"),
            site_count=1,
            installation_type="roof",
            contract_type="epc",
            financing_type="self",
            consent_given=True,
        )
        self.lead = Lead.objects.create(
            tenant=self.tenant,
            title="API Lead",
            contact_name="Sara",
            phone="09120000302",
            owner=self.sales,
        )
        self.other_lead = Lead.objects.create(
            tenant=self.other_tenant,
            title="Other API Lead",
            contact_name="Reza",
            phone="09120000303",
            owner=self.other_sales,
        )
        self.project = Project.objects.create(
            tenant=self.tenant,
            code="COM-P1",
            name="API Project",
            client=self.client_obj,
            created_by=self.sales,
        )
        self.other_project = Project.objects.create(
            tenant=self.other_tenant,
            code="COM-P2",
            name="Other API Project",
            client=self.other_client_obj,
            created_by=self.other_sales,
        )
        self.program = Program.objects.create(
            tenant=self.tenant,
            project=self.project,
            code="COM-PRG1",
            name="API Program",
            created_by=self.sales,
        )
        self.other_program = Program.objects.create(
            tenant=self.other_tenant,
            project=self.other_project,
            code="COM-PRG2",
            name="Other API Program",
            created_by=self.other_sales,
        )
        self.package = Package.objects.create(
            program=self.program, name="Tehran Package", province="Tehran",
        )
        self.other_package = Package.objects.create(
            program=self.other_program, name="Other Package", province="Fars",
        )
        self.site = Site.objects.create(
            tenant=self.tenant,
            program=self.program,
            code="COM-S1",
            name="Tehran Site",
            province="Tehran",
            city="Tehran",
            address="Tehran, Valiasr St",
            unit_count=10,
            capacity_per_unit_kw=Decimal("5.00"),
        )
        self.other_site = Site.objects.create(
            tenant=self.other_tenant,
            program=self.other_program,
            code="COM-S2",
            name="Other Site",
            province="Fars",
            city="Shiraz",
            address="Shiraz",
            unit_count=5,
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

    def proposal_payload(self, **overrides):
        data = {
            "anchor_type": "inquiry",
            "anchor_id": self.inquiry.id,
            "title": "پیشنهاد تجاری ۱۰ کیلووات",
            "scope_summary": "طراحی، تأمین و اجرا",
            "line_items": [
                {
                    "description": "پنل خورشیدی",
                    "quantity": 20,
                    "unit_price": 500000,
                    "total": 10000000,
                },
            ],
            "total_amount": "10000000.00",
            "currency": "IRT",
            "payment_terms": "۵۰٪ پیش‌پرداخت",
            "valid_until": "2027-06-01",
        }
        data.update(overrides)
        return data

    def create_proposal_api(self, user=None, **overrides):
        user = user or self.sales
        return self.api(user).post(
            PROPOSALS_URL,
            self.proposal_payload(**overrides),
            format="json",
        )

    def make_proposal(self, user=None, **overrides):
        response = self.create_proposal_api(user=user, **overrides)
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()

    def submit_api(self, user, proposal_id, version_id):
        return self.api(user).post(
            f"{PROPOSALS_URL}{proposal_id}/submit-version/",
            {"version_id": version_id},
            format="json",
        )

    def decide_api(self, user, proposal_id, version_id, decision, note=""):
        return self.api(user).post(
            f"{PROPOSALS_URL}{proposal_id}/decide-version/",
            {"version_id": version_id, "decision": decision, "note": note},
            format="json",
        )

    def make_submitted(self, user=None, **overrides):
        user = user or self.sales
        data = self.make_proposal(user=user, **overrides)
        version_id = data["current_version_detail"]["id"]
        response = self.submit_api(user, data["id"], version_id)
        self.assertEqual(response.status_code, 200, response.content)
        return data, version_id

    def make_accepted(self, user=None, approver=None, **overrides):
        approver = approver or self.cto
        data, version_id = self.make_submitted(user=user, **overrides)
        response = self.decide_api(
            approver, data["id"], version_id, "approved", "تأیید شد",
        )
        self.assertEqual(response.status_code, 200, response.content)
        return data, version_id

    def make_contract(self, user=None, **overrides):
        data, _ = self.make_accepted(user=user)
        payload = {"proposal": data["id"]}
        payload.update(overrides)
        response = self.api(user or self.sales).post(
            CONTRACTS_URL, payload, format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        return response.json(), data

    def make_submitted_accepted_orm(self, title="ORM Proposal"):
        proposal = create_proposal(
            anchor_type="inquiry",
            anchor_id=self.inquiry.id,
            user=self.sales,
            title=title,
            scope_summary="",
            line_items=[],
            total_amount="100.00",
        )
        submit_proposal_version(proposal.current_version, user=self.sales)
        proposal.refresh_from_db()
        decide_proposal_version(
            proposal.current_version, user=self.cto, decision="approved",
        )
        proposal.refresh_from_db()
        return proposal

    # ---------------------------------------------------------------- role catalog / permissions
    def test_role_catalog_and_role_api_expose_can_manage_commercial(self):
        self.assertTrue(self.sales_role.can_manage_commercial)
        self.assertTrue(self.cto_role.can_manage_commercial)
        self.assertTrue(self.ceo_role.can_manage_commercial)
        self.assertFalse(self.accountant_role.can_manage_commercial)
        self.assertFalse(self.designer_role.can_manage_commercial)
        self.assertFalse(self.limited_role.can_manage_commercial)
        self.assertFalse(
            Role.objects.get(tenant=self.tenant, code="client").can_manage_commercial
        )

        response = self.api(self.ceo).get("/api/roles/")
        self.assertEqual(response.status_code, 200, response.content)
        roles = {role["code"]: role for role in self.results(response)}
        self.assertTrue(roles["sales"]["can_manage_commercial"])
        self.assertTrue(roles["CTO"]["can_manage_commercial"])
        self.assertFalse(roles["accountant"]["can_manage_commercial"])
        self.assertFalse(roles["design_engineer"]["can_manage_commercial"])

        # A non-writer role cannot change the commercial flag on its role.
        patch = self.api(self.accountant).patch(
            f"/api/roles/{self.accountant_role.id}/",
            {"can_manage_commercial": True},
            format="json",
        )
        self.assertEqual(patch.status_code, 403)

    def test_anonymous_denied_all_commercial_endpoints(self):
        anon = self.api()
        for url in (PROPOSALS_URL, CONTRACTS_URL, APPROVALS_URL):
            response = anon.get(url)
            self.assertIn(response.status_code, (401, 403), url)
        response = anon.post(PROPOSALS_URL, self.proposal_payload(), format="json")
        self.assertIn(response.status_code, (401, 403))
        response = anon.post(CONTRACTS_URL, {"proposal": 1}, format="json")
        self.assertIn(response.status_code, (401, 403))

    def test_non_commercial_roles_and_portal_denied(self):
        for user in (
            self.designer,
            self.limited,
            self.client_user,
            self.no_tenant,
        ):
            client = self.api(user)
            for url in (PROPOSALS_URL, CONTRACTS_URL, APPROVALS_URL):
                response = client.get(url)
                self.assertEqual(response.status_code, 403, (user.username, url))
            response = client.post(
                PROPOSALS_URL, self.proposal_payload(), format="json",
            )
            self.assertEqual(response.status_code, 403, user.username)

    def test_accountant_is_read_only_across_commercial_endpoints(self):
        proposal, version_id = self.make_accepted()
        contract, _ = self.make_contract_from_proposal(proposal)
        account_client = self.api(self.accountant)

        response = account_client.get(PROPOSALS_URL)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(self.results(response)), 1)
        detail = account_client.get(f"{PROPOSALS_URL}{proposal['id']}/")
        self.assertEqual(detail.status_code, 200)
        self.assertFalse(detail.json()["can_edit"])
        versions = account_client.get(f"{PROPOSALS_URL}{proposal['id']}/versions/")
        self.assertEqual(versions.status_code, 200)
        self.assertEqual(len(versions.json()), 1)
        self.assertEqual(versions.json()[0]["available_actions"], [])
        self.assertEqual(
            account_client.get(f"{CONTRACTS_URL}{contract['id']}/").status_code,
            200,
        )
        contract_detail = account_client.get(f"{CONTRACTS_URL}{contract['id']}/")
        self.assertFalse(contract_detail.json()["can_edit"])
        self.assertEqual(contract_detail.json()["available_transitions"], [])
        self.assertEqual(
            account_client.get(f"{CONTRACTS_URL}{contract['id']}/packages/").status_code,
            200,
        )
        self.assertEqual(
            account_client.get(f"{CONTRACTS_URL}{contract['id']}/sites/").status_code,
            200,
        )
        approvals = account_client.get(APPROVALS_URL)
        self.assertEqual(approvals.status_code, 200)
        self.assertEqual(len(self.results(approvals)), 1)
        self.assertEqual(
            account_client.get(
                f"{APPROVALS_URL}{self.results(approvals)[0]['id']}/"
            ).status_code,
            200,
        )

        write_requests = [
            ("post", PROPOSALS_URL, self.proposal_payload()),
            ("patch", f"{PROPOSALS_URL}{proposal['id']}/", {"lead": self.lead.id}),
            ("delete", f"{PROPOSALS_URL}{proposal['id']}/", None),
            ("post", f"{PROPOSALS_URL}{proposal['id']}/versions/", {"title": "v2"}),
            (
                "post",
                f"{PROPOSALS_URL}{proposal['id']}/submit-version/",
                {"version_id": version_id},
            ),
            (
                "post",
                f"{PROPOSALS_URL}{proposal['id']}/decide-version/",
                {"version_id": version_id, "decision": "approved"},
            ),
            ("post", CONTRACTS_URL, {"proposal": proposal["id"]}),
            (
                "patch",
                f"{CONTRACTS_URL}{contract['id']}/",
                {"notes": "تغییر"},
            ),
            ("delete", f"{CONTRACTS_URL}{contract['id']}/", None),
            (
                "post",
                f"{CONTRACTS_URL}{contract['id']}/transition/",
                {"to_status": "active"},
            ),
            (
                "post",
                f"{CONTRACTS_URL}{contract['id']}/packages/",
                {"name": "Pkg"},
            ),
            (
                "post",
                f"{CONTRACTS_URL}{contract['id']}/sites/",
                {"name": "Site"},
            ),
        ]
        for method, url, data in write_requests:
            response = getattr(account_client, method)(url, data, format="json")
            self.assertEqual(response.status_code, 403, (method, url))

    def test_cross_tenant_isolation(self):
        proposal, _ = self.make_accepted()
        contract, _ = self.make_contract_from_proposal(proposal)
        approvals = self.api(self.sales).get(APPROVALS_URL)
        approval_id = self.results(approvals)[0]["id"]
        other = self.api(self.other_sales)

        self.assertEqual(self.results(other.get(PROPOSALS_URL)), [])
        self.assertEqual(self.results(other.get(CONTRACTS_URL)), [])
        self.assertEqual(self.results(other.get(APPROVALS_URL)), [])
        self.assertEqual(
            other.get(f"{PROPOSALS_URL}{proposal['id']}/").status_code, 404,
        )
        self.assertEqual(
            other.get(f"{CONTRACTS_URL}{contract['id']}/").status_code, 404,
        )
        self.assertEqual(
            other.get(f"{APPROVALS_URL}{approval_id}/").status_code, 404,
        )
        self.assertEqual(
            other.patch(
                f"{PROPOSALS_URL}{proposal['id']}/",
                {"lead": self.lead.id},
                format="json",
            ).status_code,
            404,
        )
        self.assertEqual(
            other.delete(f"{CONTRACTS_URL}{contract['id']}/").status_code, 404,
        )

        # Service-path anchor id is validated against the actor's tenant.
        response = other.post(
            PROPOSALS_URL,
            self.proposal_payload(
                anchor_type="inquiry", anchor_id=self.inquiry.id,
            ),
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("anchor_id", response.json())
        # Flat relation field uses the tenant-scoped queryset.
        response = other.post(
            PROPOSALS_URL,
            self.proposal_payload(inquiry=self.inquiry.id, anchor_type=None),
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("inquiry", response.json())

    # ---------------------------------------------------------------- proposals CRUD / guards
    def test_create_proposal_with_inquiry_anchor(self):
        response = self.create_proposal_api()
        self.assertEqual(response.status_code, 201, response.content)
        data = response.json()
        self.assertEqual(data["status"], "draft")
        self.assertEqual(data["tenant"], self.tenant.id)
        self.assertEqual(data["inquiry"], self.inquiry.id)
        self.assertIsNone(data["lead"])
        self.assertIsNone(data["project"])
        self.assertEqual(data["versions_count"], 1)
        self.assertEqual(data["latest_version_status"], "draft")
        self.assertTrue(data["can_edit"])
        self.assertEqual(data["created_by"], self.sales.id)
        self.assertEqual(data["created_by_name"], "Sales")
        self.assertIn("10kW rooftop API", data["inquiry_label"])
        version = data["current_version_detail"]
        self.assertEqual(version["version_no"], 1)
        self.assertEqual(version["title"], "پیشنهاد تجاری ۱۰ کیلووات")
        self.assertEqual(version["status"], "draft")
        self.assertEqual(version["currency"], "IRT")
        self.assertEqual(version["currency_display"], "ریال")
        self.assertEqual(Decimal(version["total_amount"]), Decimal("10000000.00"))
        self.assertEqual(version["available_actions"], ["submit"])
        self.assertEqual(Proposal.objects.count(), 1)
        self.assertEqual(ProposalVersion.objects.count(), 1)
        self.assertTrue(AuditLog.objects.filter(
            tenant=self.tenant,
            model_name="Proposal",
            object_id=data["id"],
            action="create",
            actor_id=self.sales.id,
        ).exists())

    def test_create_proposal_with_lead_anchor(self):
        response = self.create_proposal_api(
            anchor_type="lead", anchor_id=self.lead.id,
        )
        self.assertEqual(response.status_code, 201, response.content)
        data = response.json()
        self.assertEqual(data["lead"], self.lead.id)
        self.assertIsNone(data["inquiry"])
        self.assertIsNone(data["project"])
        self.assertIn("API Lead", data["lead_label"])

    def test_create_proposal_with_project_anchor_and_flat_project_field(self):
        response = self.create_proposal_api(
            anchor_type="project", anchor_id=str(self.project.id),
        )
        self.assertEqual(response.status_code, 201, response.content)
        data = response.json()
        self.assertEqual(data["project"], str(self.project.id))
        self.assertIsNone(data["inquiry"])
        self.assertIsNone(data["lead"])
        self.assertIn("API Project", data["project_label"])

        flat = self.proposal_payload(anchor_type=None, anchor_id=None)
        flat.pop("anchor_type")
        flat.pop("anchor_id")
        flat["project"] = str(self.project.id)
        flat["title"] = "پیشنهاد مبتنی بر پروژه"
        response = self.api(self.sales).post(PROPOSALS_URL, flat, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["project"], str(self.project.id))
        self.assertEqual(Proposal.objects.count(), 2)

    def test_create_proposal_validation_guards(self):
        client = self.api(self.sales)
        no_anchor = self.proposal_payload()
        no_anchor.pop("anchor_type")
        no_anchor.pop("anchor_id")
        cases = [
            (no_anchor, "anchor"),
            (self.proposal_payload(title=""), "title"),
            (self.proposal_payload(currency="GBP"), "currency"),
            (self.proposal_payload(total_amount="-10.00"), "total_amount"),
            (self.proposal_payload(line_items={"a": 1}), "line_items"),
            (self.proposal_payload(line_items=["not-an-object"]), "line_items"),
            (self.proposal_payload(anchor_type="bogus", anchor_id=1), "anchor_type"),
            (self.proposal_payload(anchor_type="lead", anchor_id=None), "anchor_id"),
        ]
        for payload, key in cases:
            response = client.post(PROPOSALS_URL, payload, format="json")
            self.assertEqual(response.status_code, 400, (key, response.content))
            body = response.json()
            self.assertTrue(body, key)
            self.assertIn(key, body, body)

    def test_proposal_update_and_delete_rules(self):
        data = self.make_proposal()
        proposal_id = data["id"]
        client = self.api(self.sales)

        response = client.patch(
            f"{PROPOSALS_URL}{proposal_id}/",
            {"lead": self.lead.id},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["lead"], self.lead.id)
        self.assertEqual(response.json()["inquiry"], self.inquiry.id)
        self.assertTrue(AuditLog.objects.filter(
            model_name="Proposal",
            object_id=proposal_id,
            action="update",
        ).exists())

        # Removing every anchor is rejected by serializer validation.
        response = client.patch(
            f"{PROPOSALS_URL}{proposal_id}/",
            {"inquiry": None, "lead": None, "project": None},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("anchor", response.json())

        response = client.delete(f"{PROPOSALS_URL}{proposal_id}/")
        self.assertEqual(response.status_code, 204, response.content)
        self.assertFalse(Proposal.objects.filter(pk=proposal_id).exists())
        self.assertTrue(AuditLog.objects.filter(
            model_name="Proposal",
            object_id=proposal_id,
            action="delete",
        ).exists())

        submitted_data, _ = self.make_submitted()
        response = client.patch(
            f"{PROPOSALS_URL}{submitted_data['id']}/",
            {"lead": self.lead.id},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("status", response.json())
        response = client.delete(f"{PROPOSALS_URL}{submitted_data['id']}/")
        self.assertEqual(response.status_code, 400)
        self.assertIn("status", response.json())
        self.assertTrue(Proposal.objects.filter(pk=submitted_data["id"]).exists())

    def test_proposal_list_filters_search_order_and_pagination(self):
        client = self.api(self.sales)
        # 22 additional proposals plus one pre-existing = 23 total.
        orm_anchor_kwargs = [
            {"inquiry": self.inquiry},
            {"lead": self.lead},
            {"project": self.project},
        ]
        for index in range(22):
            anchor_kwargs = orm_anchor_kwargs[index % 3]
            proposal = Proposal.objects.create(
                tenant=self.tenant,
                status=(
                    Proposal.Status.SUBMITTED if index % 5 == 0
                    else Proposal.Status.DRAFT
                ),
                created_by=self.sales,
                **anchor_kwargs,
            )
            version = ProposalVersion.objects.create(
                proposal=proposal,
                version_no=1,
                title=f"Proposal {index:02d} solar",
                scope_summary=f"Scope {index:02d}",
                line_items=[],
                total_amount="100.00",
                currency="IRT",
                status=ProposalVersion.Status.DRAFT,
                created_by=self.sales,
            )
            proposal.current_version = version
            proposal.save(update_fields=["current_version"])
        self.make_proposal(title="Special Alpha Proposal")
        total = Proposal.objects.filter(tenant=self.tenant).count()
        self.assertEqual(total, 23)

        page_one = client.get(PROPOSALS_URL)
        self.assertEqual(page_one.status_code, 200)
        body = page_one.json()
        self.assertEqual(body["count"], 23)
        self.assertEqual(len(body["results"]), 20)
        self.assertIsNotNone(body["next"])
        page_two = client.get(f"{PROPOSALS_URL}?page=2")
        self.assertEqual(page_two.status_code, 200)
        self.assertEqual(len(page_two.json()["results"]), 3)

        filtered = client.get(f"{PROPOSALS_URL}?status=submitted")
        self.assertEqual(filtered.status_code, 200)
        filtered_ids = [row["id"] for row in self.results(filtered)]
        expected_ids = set(Proposal.objects.filter(
            tenant=self.tenant, status="submitted",
        ).values_list("id", flat=True))
        self.assertEqual(set(filtered_ids), expected_ids)

        by_anchor = client.get(f"{PROPOSALS_URL}?anchor_type=project")
        rows = self.results(by_anchor)
        self.assertEqual(len(rows), 7)
        self.assertTrue(all(row["project"] == str(self.project.id) for row in rows))

        by_project = client.get(f"{PROPOSALS_URL}?project={self.project.id}")
        self.assertEqual(len(self.results(by_project)), 7)
        invalid_project = client.get(f"{PROPOSALS_URL}?project=not-a-uuid")
        self.assertEqual(len(self.results(invalid_project)), 0)

        searched = client.get(f"{PROPOSALS_URL}?search=Special Alpha")
        searched_rows = self.results(searched)
        self.assertEqual(len(searched_rows), 1)
        self.assertEqual(searched_rows[0]["current_version_detail"]["title"], "Special Alpha Proposal")

        ordered = client.get(f"{PROPOSALS_URL}?ordering=created_at")
        ordered_rows = self.results(ordered)
        self.assertEqual(len(ordered_rows), 20)
        ordered_desc = client.get(f"{PROPOSALS_URL}?ordering=-created_at")
        self.assertEqual(ordered_desc.status_code, 200)
        # Unknown ordering is ignored without error.
        self.assertEqual(
            client.get(f"{PROPOSALS_URL}?ordering=drop_table").status_code, 200,
        )

    # ---------------------------------------------------------------- versions lifecycle
    def test_proposal_versions_list_and_create(self):
        data = self.make_proposal()
        proposal_id = data["id"]
        client = self.api(self.sales)
        response = client.get(f"{PROPOSALS_URL}{proposal_id}/versions/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)

        response = client.post(
            f"{PROPOSALS_URL}{proposal_id}/versions/",
            {
                "title": "نسخه دوم",
                "scope_summary": "محدوده جدید",
                "line_items": [{"description": "اینورتر", "quantity": 1}],
                "total_amount": "12000000.00",
                "currency": "USD",
                "payment_terms": "نقدی",
                "valid_until": "2027-09-01",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        version_two = response.json()
        self.assertEqual(version_two["version_no"], 2)
        self.assertEqual(version_two["title"], "نسخه دوم")
        self.assertEqual(version_two["currency"], "USD")
        self.assertEqual(version_two["status"], "draft")

        detail = client.get(f"{PROPOSALS_URL}{proposal_id}/")
        self.assertEqual(detail.json()["versions_count"], 2)
        self.assertEqual(
            detail.json()["current_version_detail"]["title"], "نسخه دوم",
        )
        self.assertEqual(len(detail.json()["versions"]), 2)

        missing_title = client.post(
            f"{PROPOSALS_URL}{proposal_id}/versions/",
            {"total_amount": "1.00"},
            format="json",
        )
        self.assertEqual(missing_title.status_code, 400)
        self.assertIn("title", missing_title.json())

        # After submission no new version can be added to this proposal.
        self.submit_api(self.sales, proposal_id, version_two["id"])
        blocked = client.post(
            f"{PROPOSALS_URL}{proposal_id}/versions/",
            {"title": "نسخه سوم", "total_amount": "1.00"},
            format="json",
        )
        self.assertEqual(blocked.status_code, 400)
        self.assertIn("proposal_status", blocked.json())

    def test_submit_proposal_version(self):
        data = self.make_proposal()
        proposal_id = data["id"]
        version_id = data["current_version_detail"]["id"]
        client = self.api(self.sales)

        response = client.post(
            f"{PROPOSALS_URL}{proposal_id}/submit-version/",
            {"version_id": version_id},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        submitted = response.json()
        self.assertEqual(submitted["status"], "submitted")
        self.assertIsNotNone(submitted["submitted_at"])
        self.assertEqual(submitted["submitted_by"], self.sales.id)
        self.assertEqual(submitted["submitted_by_name"], "Sales")

        detail = client.get(f"{PROPOSALS_URL}{proposal_id}/")
        self.assertEqual(detail.json()["status"], "submitted")
        self.assertEqual(detail.json()["latest_version_status"], "submitted")
        self.assertEqual(detail.json()["current_version_detail"]["available_actions"], [])
        self.assertTrue(AuditLog.objects.filter(
            model_name="ProposalVersion",
            object_id=version_id,
            action="update",
        ).exists())

        again = client.post(
            f"{PROPOSALS_URL}{proposal_id}/submit-version/",
            {"version_id": version_id},
            format="json",
        )
        self.assertEqual(again.status_code, 400)
        self.assertIn("status", again.json())

        missing = client.post(
            f"{PROPOSALS_URL}{proposal_id}/submit-version/", {}, format="json",
        )
        self.assertEqual(missing.status_code, 400)
        self.assertIn("version_id", missing.json())

        other_data = self.make_proposal(title="دیگر")
        wrong_version = client.post(
            f"{PROPOSALS_URL}{proposal_id}/submit-version/",
            {"version_id": other_data["current_version_detail"]["id"]},
            format="json",
        )
        self.assertEqual(wrong_version.status_code, 400)
        self.assertIn("version_id", wrong_version.json())

    def test_decide_proposal_version_self_approval_blocked(self):
        data, version_id = self.make_submitted()
        response = self.decide_api(
            self.sales, data["id"], version_id, "approved", "خودتأیید",
        )
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn("self_approval", response.json())
        self.assertFalse(Approval.objects.exists())
        self.assertEqual(
            Proposal.objects.get(pk=data["id"]).status, Proposal.Status.SUBMITTED,
        )
        self.assertEqual(
            ProposalVersion.objects.get(pk=version_id).status,
            ProposalVersion.Status.SUBMITTED,
        )

    def test_decide_proposal_version_approve_and_approval_endpoints(self):
        data, version_id = self.make_submitted()
        response = self.decide_api(
            self.cto, data["id"], version_id, "approved", "تأیید مدیریت",
        )
        self.assertEqual(response.status_code, 200, response.content)
        decided = response.json()
        self.assertEqual(decided["status"], "accepted")
        self.assertEqual(decided["decided_by"], self.cto.id)
        self.assertEqual(decided["decision_note"], "تأیید مدیریت")
        self.assertEqual(len(decided["approvals"]), 1)
        self.assertEqual(decided["approvals"][0]["decision"], "approved")

        proposal = Proposal.objects.get(pk=data["id"])
        self.assertEqual(proposal.status, Proposal.Status.ACCEPTED)
        self.assertEqual(proposal.accepted_by_id, self.cto.id)
        self.assertIsNotNone(proposal.accepted_at)

        approval = Approval.objects.get(proposal_version_id=version_id)
        self.assertEqual(approval.decision, Approval.Decision.APPROVED)
        self.assertEqual(approval.decided_by_id, self.cto.id)
        self.assertIsNotNone(approval.decided_at)

        approvals = self.api(self.sales).get(
            f"{APPROVALS_URL}?proposal_version={version_id}",
        )
        self.assertEqual(approvals.status_code, 200)
        rows = self.results(approvals)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["proposal_version_label"], f"PROP-{data['id']}-v1")
        self.assertEqual(rows[0]["decided_by_name"], "CTO")
        self.assertEqual(
            self.api(self.accountant).get(f"{APPROVALS_URL}{approval.id}/").status_code,
            200,
        )
        self.assertEqual(
            self.results(self.api(self.sales).get(f"{APPROVALS_URL}?decision=approved")),
            rows,
        )
        self.assertEqual(
            self.results(self.api(self.sales).get(f"{APPROVALS_URL}?decision=rejected")),
            [],
        )

        # Approvals are read-only through the API.
        read_only_client = self.api(self.sales)
        self.assertEqual(
            read_only_client.post(APPROVALS_URL, {"decision": "approved"}, format="json").status_code,
            405,
        )
        self.assertEqual(
            read_only_client.patch(
                f"{APPROVALS_URL}{approval.id}/", {"note": "x"}, format="json",
            ).status_code,
            405,
        )
        self.assertEqual(
            read_only_client.delete(f"{APPROVALS_URL}{approval.id}/").status_code,
            405,
        )

    def test_decide_proposal_version_reject_and_new_version_flow(self):
        data, version_id = self.make_submitted()
        response = self.decide_api(
            self.cto, data["id"], version_id, "rejected", "قیمت بالا",
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["status"], "rejected")
        self.assertEqual(
            Proposal.objects.get(pk=data["id"]).status, Proposal.Status.REJECTED,
        )
        self.assertEqual(
            Approval.objects.get(proposal_version_id=version_id).decision,
            Approval.Decision.REJECTED,
        )

        detail = self.api(self.sales).get(f"{PROPOSALS_URL}{data['id']}/").json()
        self.assertTrue(detail["can_edit"])
        new_version = self.api(self.sales).post(
            f"{PROPOSALS_URL}{data['id']}/versions/",
            {"title": "نسخه اصلاح‌شده", "total_amount": "9000000.00"},
            format="json",
        )
        self.assertEqual(new_version.status_code, 201, new_version.content)
        self.assertEqual(new_version.json()["version_no"], 2)
        proposal = Proposal.objects.get(pk=data["id"])
        self.assertEqual(proposal.status, Proposal.Status.DRAFT)
        self.assertEqual(proposal.current_version_id, new_version.json()["id"])

        self.assertEqual(
            self.submit_api(self.sales, data["id"], new_version.json()["id"]).status_code,
            200,
        )
        approved = self.decide_api(
            self.cto, data["id"], new_version.json()["id"], "approved",
        )
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(
            Proposal.objects.get(pk=data["id"]).status, Proposal.Status.ACCEPTED,
        )
        self.assertEqual(Approval.objects.filter(proposal_version_id=version_id).count(), 1)
        self.assertEqual(
            Approval.objects.filter(
                proposal_version_id=new_version.json()["id"], decision="approved",
            ).count(),
            1,
        )

    def test_decide_proposal_version_invalid_status_and_decision(self):
        data = self.make_proposal()
        version_id = data["current_version_detail"]["id"]
        draft_decision = self.decide_api(
            self.cto, data["id"], version_id, "approved",
        )
        self.assertEqual(draft_decision.status_code, 400)
        self.assertIn("status", draft_decision.json())

        self.submit_api(self.sales, data["id"], version_id)
        invalid_decision = self.decide_api(
            self.cto, data["id"], version_id, "maybe",
        )
        self.assertEqual(invalid_decision.status_code, 400)
        self.assertIn("decision", invalid_decision.json())
        missing_version = self.api(self.cto).post(
            f"{PROPOSALS_URL}{data['id']}/decide-version/",
            {"decision": "approved"},
            format="json",
        )
        self.assertEqual(missing_version.status_code, 400)
        self.assertIn("version_id", missing_version.json())

        # A non-writer cannot decide even with a valid version.
        accountant_decision = self.decide_api(
            self.accountant, data["id"], version_id, "approved",
        )
        self.assertEqual(accountant_decision.status_code, 403)

    # ---------------------------------------------------------------- contracts
    def make_contract_from_proposal(self, proposal, user=None, **overrides):
        payload = {"proposal": proposal["id"]}
        payload.update(overrides)
        response = self.api(user or self.sales).post(
            CONTRACTS_URL, payload, format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        return response.json(), response

    def test_contract_create_from_accepted_proposal(self):
        proposal, _ = self.make_accepted()
        response = self.api(self.sales).post(
            CONTRACTS_URL,
            {
                "proposal": proposal["id"],
                "effective_from": "2027-01-01",
                "effective_to": "2027-12-31",
                "notes": "قرارداد آزمایشی",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        contract = response.json()
        year = timezone.localdate().year
        self.assertEqual(contract["contract_number"], f"CN-COM-A1-{year}-0001")
        self.assertEqual(contract["status"], "draft")
        self.assertEqual(contract["tenant"], self.tenant.id)
        self.assertEqual(contract["proposal"], proposal["id"])
        self.assertEqual(contract["proposal_label"], f"PROP-{proposal['id']}")
        self.assertEqual(Decimal(contract["total_amount"]), Decimal("10000000.00"))
        self.assertEqual(contract["currency"], "IRT")
        self.assertEqual(contract["notes"], "قرارداد آزمایشی")
        self.assertEqual(contract["created_by"], self.sales.id)
        self.assertIsNone(contract["signed_at"])
        self.assertEqual(contract["packages"], [])
        self.assertEqual(contract["sites"], [])
        self.assertTrue(contract["can_edit"])
        self.assertEqual(contract["available_transitions"], ["active", "cancelled"])
        self.assertTrue(AuditLog.objects.filter(
            tenant=self.tenant,
            model_name="Contract",
            object_id=contract["id"],
            object_code=contract["contract_number"],
            action="create",
            actor_id=self.sales.id,
        ).exists())
        detail = self.api(self.cto).get(f"{CONTRACTS_URL}{contract['id']}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["contract_number"], contract["contract_number"])

    def test_contract_create_guards(self):
        client = self.api(self.sales)
        draft = self.make_proposal()
        response = client.post(
            CONTRACTS_URL, {"proposal": draft["id"]}, format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("proposal", response.json())

        missing = client.post(CONTRACTS_URL, {}, format="json")
        self.assertEqual(missing.status_code, 400)
        self.assertIn("proposal", missing.json())

        proposal, _ = self.make_accepted()
        bad_dates = client.post(
            CONTRACTS_URL,
            {
                "proposal": proposal["id"],
                "effective_from": "2027-12-31",
                "effective_to": "2027-01-01",
            },
            format="json",
        )
        self.assertEqual(bad_dates.status_code, 400)
        self.assertIn("effective_to", bad_dates.json())

        negative_total = client.post(
            CONTRACTS_URL,
            {"proposal": proposal["id"], "total_amount": "-5.00"},
            format="json",
        )
        self.assertEqual(negative_total.status_code, 400)
        self.assertIn("total_amount", negative_total.json())

        bad_currency = client.post(
            CONTRACTS_URL,
            {"proposal": proposal["id"], "currency": "GBP"},
            format="json",
        )
        self.assertEqual(bad_currency.status_code, 400)
        self.assertIn("currency", bad_currency.json())

        # An unaccepted / other-tenant proposal is not selectable.
        other_proposal = create_proposal(
            anchor_type="lead",
            anchor_id=self.other_lead.id,
            user=self.other_sales,
            title="پیشنهاد دیگر",
            scope_summary="",
            line_items=[],
            total_amount="100.00",
        )
        submit_proposal_version(other_proposal.current_version, user=self.other_sales)
        other_proposal.refresh_from_db()
        decide_proposal_version(
            other_proposal.current_version, user=self._other_approver(),
            decision="approved",
        )
        cross_tenant = client.post(
            CONTRACTS_URL, {"proposal": other_proposal.id}, format="json",
        )
        self.assertEqual(cross_tenant.status_code, 400)
        self.assertIn("proposal", cross_tenant.json())

        created = self.make_contract_from_proposal(proposal)
        duplicate = client.post(
            CONTRACTS_URL, {"proposal": proposal["id"]}, format="json",
        )
        self.assertEqual(duplicate.status_code, 400)
        self.assertIn("proposal", duplicate.json())
        self.assertEqual(Contract.objects.count(), 1)
        self.assertEqual(created[0]["proposal"], proposal["id"])

    def _other_approver(self):
        cto_role = Role.objects.get(tenant=self.other_tenant, code="CTO")
        user = User.objects.create_user(
            username="com-other-cto",
            email="com-other-cto@test.local",
            password="x",
            tenant=self.other_tenant,
            role=cto_role,
        )
        return user

    def test_contract_number_sequential_unique_and_per_year(self):
        year = timezone.localdate().year
        prior = Contract.objects.create(
            tenant=self.tenant,
            contract_number=f"CN-COM-A1-{year - 1}-0009",
        )
        self.assertTrue(prior.contract_number.endswith("-0009"))
        first, _ = self.make_contract()
        second, _ = self.make_contract()
        self.assertEqual(first["contract_number"], f"CN-COM-A1-{year}-0001")
        self.assertEqual(second["contract_number"], f"CN-COM-A1-{year}-0002")
        self.assertNotEqual(first["contract_number"], second["contract_number"])
        self.assertEqual(Contract.objects.filter(contract_number__startswith="CN-COM-A1-").count(), 3)
        for contract in (first, second):
            self.assertRegex(
                contract["contract_number"],
                rf"^CN-COM-A1-{year}-\d{{4}}$",
            )
        # Uniqueness is enforced at the database level too.
        from django.db import IntegrityError, transaction
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Contract.objects.create(
                    tenant=self.tenant,
                    contract_number=first["contract_number"],
                )

    def test_contract_update_rules(self):
        contract, _ = self.make_contract()
        contract_id = contract["id"]
        client = self.api(self.sales)
        response = client.patch(
            f"{CONTRACTS_URL}{contract_id}/",
            {
                "notes": "یادداشت تازه",
                "total_amount": "9500000.00",
                "currency": "USD",
                "effective_from": "2027-02-01",
                "effective_to": "2027-11-30",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        updated = response.json()
        self.assertEqual(updated["notes"], "یادداشت تازه")
        self.assertEqual(Decimal(updated["total_amount"]), Decimal("9500000.00"))
        self.assertEqual(updated["currency"], "USD")
        self.assertEqual(updated["effective_from"], "2027-02-01")
        self.assertTrue(AuditLog.objects.filter(
            model_name="Contract",
            object_id=contract_id,
            action="update",
        ).exists())

        bad_dates = client.patch(
            f"{CONTRACTS_URL}{contract_id}/",
            {"effective_from": "2027-12-01", "effective_to": "2027-01-01"},
            format="json",
        )
        self.assertEqual(bad_dates.status_code, 400)
        self.assertIn("effective_to", bad_dates.json())

        change_proposal = client.patch(
            f"{CONTRACTS_URL}{contract_id}/",
            {"proposal": 99999},
            format="json",
        )
        self.assertEqual(change_proposal.status_code, 400)
        self.assertIn("proposal", change_proposal.json())

        self.assertEqual(
            self.api(self.cto).post(
                f"{CONTRACTS_URL}{contract_id}/transition/",
                {"to_status": "active"},
                format="json",
            ).status_code,
            200,
        )
        self.assertEqual(
            self.api(self.cto).post(
                f"{CONTRACTS_URL}{contract_id}/transition/",
                {"to_status": "signed"},
                format="json",
            ).status_code,
            200,
        )
        blocked = client.patch(
            f"{CONTRACTS_URL}{contract_id}/",
            {"notes": "بعد از امضا"},
            format="json",
        )
        self.assertEqual(blocked.status_code, 400)
        self.assertIn("status", blocked.json())
        blocked_delete = client.delete(f"{CONTRACTS_URL}{contract_id}/")
        self.assertEqual(blocked_delete.status_code, 400)
        self.assertIn("status", blocked_delete.json())

        draft_contract, _ = self.make_contract()
        delete_draft = client.delete(f"{CONTRACTS_URL}{draft_contract['id']}/")
        self.assertEqual(delete_draft.status_code, 204)
        self.assertFalse(Contract.objects.filter(pk=draft_contract["id"]).exists())
        self.assertTrue(AuditLog.objects.filter(
            model_name="Contract",
            object_id=draft_contract["id"],
            action="delete",
        ).exists())

    def test_contract_transition_flow_and_guards(self):
        contract, _ = self.make_contract()
        contract_id = contract["id"]
        client = self.api(self.sales)
        self.assertEqual(
            client.get(f"{CONTRACTS_URL}{contract_id}/").json()["available_transitions"],
            ["active", "cancelled"],
        )
        active = client.post(
            f"{CONTRACTS_URL}{contract_id}/transition/",
            {"to_status": "active", "note": "شروع"},
            format="json",
        )
        self.assertEqual(active.status_code, 200, active.content)
        self.assertEqual(active.json()["status"], "active")
        self.assertIsNone(active.json()["signed_at"])
        self.assertEqual(
            active.json()["available_transitions"], ["cancelled", "signed"],
        )
        signed = client.post(
            f"{CONTRACTS_URL}{contract_id}/transition/",
            {"to_status": "signed"},
            format="json",
        )
        self.assertEqual(signed.status_code, 200, signed.content)
        self.assertEqual(signed.json()["status"], "signed")
        self.assertIsNotNone(signed.json()["signed_at"])
        self.assertEqual(
            signed.json()["available_transitions"], ["cancelled", "closed"],
        )
        closed = client.post(
            f"{CONTRACTS_URL}{contract_id}/transition/",
            {"to_status": "closed"},
            format="json",
        )
        self.assertEqual(closed.status_code, 200, closed.content)
        self.assertEqual(closed.json()["status"], "closed")
        self.assertEqual(closed.json()["available_transitions"], [])

        invalid_closed = client.post(
            f"{CONTRACTS_URL}{contract_id}/transition/",
            {"to_status": "cancelled"},
            format="json",
        )
        self.assertEqual(invalid_closed.status_code, 400)
        self.assertIn("status", invalid_closed.json())

        second, _ = self.make_contract()
        invalid_jump = client.post(
            f"{CONTRACTS_URL}{second['id']}/transition/",
            {"to_status": "signed"},
            format="json",
        )
        self.assertEqual(invalid_jump.status_code, 400)
        self.assertIn("status", invalid_jump.json())
        invalid_value = client.post(
            f"{CONTRACTS_URL}{second['id']}/transition/",
            {"to_status": "bogus"},
            format="json",
        )
        self.assertEqual(invalid_value.status_code, 400)
        self.assertIn("status", invalid_value.json())
        cancelled = client.post(
            f"{CONTRACTS_URL}{second['id']}/transition/",
            {"to_status": "cancelled"},
            format="json",
        )
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(cancelled.json()["status"], "cancelled")

        self.assertEqual(
            AuditLog.objects.filter(
                model_name="Contract",
                object_id=contract_id,
                action="update",
            ).count(),
            3,
        )

    def test_contract_list_filters_search_order_and_pagination(self):
        client = self.api(self.sales)
        client_orm = Contract.objects.create(
            tenant=self.tenant,
            contract_number="CN-COM-A1-2027-9000",
            status=Contract.Status.SIGNED,
            total_amount=Decimal("500.00"),
            signed_at=timezone.now(),
        )
        other_contract = Contract.objects.create(
            tenant=self.other_tenant,
            contract_number="CN-COM-A2-2027-0001",
            status=Contract.Status.ACTIVE,
        )
        base_time = timezone.now() - timedelta(days=2)
        for index in range(21):
            Contract.objects.create(
                tenant=self.tenant,
                contract_number=f"CN-COM-A1-2027-{1000 + index}",
                status=Contract.Status.ACTIVE if index % 2 == 0 else Contract.Status.DRAFT,
                total_amount=Decimal("100.00") + index,
                signed_at=None if index % 2 else base_time + timedelta(hours=index),
            )
        self.assertEqual(Contract.objects.filter(tenant=self.tenant).count(), 22)

        page_one = client.get(CONTRACTS_URL)
        self.assertEqual(page_one.status_code, 200)
        self.assertEqual(page_one.json()["count"], 22)
        self.assertEqual(len(page_one.json()["results"]), 20)
        page_two = client.get(f"{CONTRACTS_URL}?page=2")
        self.assertEqual(len(page_two.json()["results"]), 2)
        all_ids = {row["id"] for row in self.results(client.get(CONTRACTS_URL))}
        all_ids |= {row["id"] for row in self.results(page_two)}
        self.assertNotIn(other_contract.id, all_ids)

        filtered = client.get(f"{CONTRACTS_URL}?status=signed")
        self.assertEqual(
            [row["id"] for row in self.results(filtered)], [client_orm.id],
        )
        searched = client.get(f"{CONTRACTS_URL}?search=9000")
        self.assertEqual(
            [row["id"] for row in self.results(searched)], [client_orm.id],
        )
        ordered = client.get(f"{CONTRACTS_URL}?ordering=-signed_at")
        rows = self.results(ordered)
        self.assertEqual(rows[0]["id"], client_orm.id)
        self.assertEqual(client.get(f"{CONTRACTS_URL}?ordering=total_amount").status_code, 200)
        self.assertEqual(client.get(f"{CONTRACTS_URL}?ordering=bogus").status_code, 200)
        self.assertEqual(
            len(self.results(client.get(f"{CONTRACTS_URL}?proposal=99999"))), 0,
        )

    # ---------------------------------------------------------------- packages / sites
    def test_contract_package_crud_and_guards(self):
        contract, _ = self.make_contract()
        contract_id = contract["id"]
        client = self.api(self.sales)
        url = f"{CONTRACTS_URL}{contract_id}/packages/"

        response = client.post(
            url,
            {
                "name": "بسته تهران",
                "quantity": "2.00",
                "unit_price": "100.50",
                "notes": "یادداشت",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        first = response.json()
        self.assertEqual(first["name"], "بسته تهران")
        self.assertEqual(Decimal(first["total"]), Decimal("201.00"))
        self.assertIsNone(first["package"])

        linked = client.post(
            url, {"package": self.package.id}, format="json",
        )
        self.assertEqual(linked.status_code, 201, linked.content)
        linked_data = linked.json()
        self.assertEqual(linked_data["name"], "Tehran Package")
        self.assertEqual(linked_data["package"], self.package.id)
        self.assertIn("Tehran Package", linked_data["package_label"])
        self.assertEqual(Decimal(linked_data["total"]), Decimal("0.00"))

        listing = client.get(url)
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.json()), 2)
        self.assertEqual(self.api(self.accountant).get(url).status_code, 200)

        detail_url = f"{url}{first['id']}/"
        patched = client.patch(
            detail_url,
            {"quantity": "3.00", "unit_price": "10.00", "notes": "تازه"},
            format="json",
        )
        self.assertEqual(patched.status_code, 200, patched.content)
        self.assertEqual(Decimal(patched.json()["total"]), Decimal("30.00"))
        self.assertEqual(patched.json()["notes"], "تازه")

        negative = client.post(
            url,
            {"name": "منفی", "quantity": "-1.00", "unit_price": "10.00"},
            format="json",
        )
        self.assertEqual(negative.status_code, 400)
        self.assertIn("quantity", negative.json())

        no_name = client.post(
            url, {"quantity": "1.00", "unit_price": "10.00"}, format="json",
        )
        self.assertEqual(no_name.status_code, 400)
        self.assertIn("name", no_name.json())

        foreign_package = client.post(
            url, {"package": self.other_package.id}, format="json",
        )
        self.assertEqual(foreign_package.status_code, 400)
        self.assertIn("package", foreign_package.json())

        self.assertEqual(client.delete(detail_url).status_code, 204)
        missing = client.delete(detail_url)
        self.assertEqual(missing.status_code, 400)
        self.assertIn("package", missing.json())
        self.assertTrue(AuditLog.objects.filter(
            model_name="ContractPackage", action="create",
        ).exists())
        self.assertTrue(AuditLog.objects.filter(
            model_name="ContractPackage", action="update",
        ).exists())
        self.assertTrue(AuditLog.objects.filter(
            model_name="ContractPackage", action="delete",
        ).exists())
        self.assertEqual(
            self.api(self.accountant).post(url, {"name": "x"}, format="json").status_code,
            403,
        )

    def test_contract_site_crud_and_snapshot(self):
        contract, _ = self.make_contract()
        contract_id = contract["id"]
        client = self.api(self.sales)
        url = f"{CONTRACTS_URL}{contract_id}/sites/"

        response = client.post(url, {"site": self.site.id}, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        linked = response.json()
        self.assertEqual(linked["site"], self.site.id)
        self.assertEqual(linked["name"], "Tehran Site")
        self.assertEqual(linked["address"], "Tehran, Valiasr St")
        self.assertEqual(Decimal(linked["capacity_kw"]), Decimal("50.00"))
        self.assertIn("Tehran Site", linked["site_label"])

        snapshot = client.post(
            url,
            {
                "name": "سایت مستقل",
                "address": "تهران، خیابان آزادی",
                "capacity_kw": "25.00",
                "notes": "بدون اتصال",
            },
            format="json",
        )
        self.assertEqual(snapshot.status_code, 201, snapshot.content)
        snapshot_data = snapshot.json()
        self.assertIsNone(snapshot_data["site"])
        self.assertEqual(snapshot_data["name"], "سایت مستقل")
        self.assertEqual(Decimal(snapshot_data["capacity_kw"]), Decimal("25.00"))

        listing = client.get(url)
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.json()), 2)
        self.assertEqual(self.api(self.accountant).get(url).status_code, 200)

        detail_url = f"{url}{linked['id']}/"
        patched = client.patch(
            detail_url,
            {"name": "نام تازه", "address": "نشانی تازه", "capacity_kw": "60.00"},
            format="json",
        )
        self.assertEqual(patched.status_code, 200, patched.content)
        self.assertEqual(patched.json()["name"], "نام تازه")
        self.assertEqual(patched.json()["address"], "نشانی تازه")
        self.assertEqual(Decimal(patched.json()["capacity_kw"]), Decimal("60.00"))

        negative = client.post(
            url,
            {"name": "ظرفیت منفی", "capacity_kw": "-1.00"},
            format="json",
        )
        self.assertEqual(negative.status_code, 400)
        self.assertIn("capacity_kw", negative.json())

        no_name = client.post(url, {"address": "بدون نام"}, format="json")
        self.assertEqual(no_name.status_code, 400)
        self.assertIn("name", no_name.json())

        foreign_site = client.post(
            url, {"site": self.other_site.id}, format="json",
        )
        self.assertEqual(foreign_site.status_code, 400)
        self.assertIn("site", foreign_site.json())

        self.assertEqual(client.delete(detail_url).status_code, 204)
        missing = client.delete(detail_url)
        self.assertEqual(missing.status_code, 400)
        self.assertIn("site", missing.json())
        self.assertTrue(AuditLog.objects.filter(
            model_name="ContractSite", action="create",
        ).exists())
        self.assertTrue(AuditLog.objects.filter(
            model_name="ContractSite", action="update",
        ).exists())
        self.assertTrue(AuditLog.objects.filter(
            model_name="ContractSite", action="delete",
        ).exists())
        self.assertEqual(
            self.api(self.accountant).post(url, {"name": "x"}, format="json").status_code,
            403,
        )

    def test_signed_contract_blocks_package_and_site_mutations(self):
        contract, _ = self.make_contract()
        contract_id = contract["id"]
        client = self.api(self.sales)
        package = client.post(
            f"{CONTRACTS_URL}{contract_id}/packages/",
            {"name": "بسته اول", "quantity": "1.00", "unit_price": "10.00"},
            format="json",
        ).json()
        site = client.post(
            f"{CONTRACTS_URL}{contract_id}/sites/",
            {"name": "سایت اول"},
            format="json",
        ).json()
        for target in ("active", "signed"):
            response = client.post(
                f"{CONTRACTS_URL}{contract_id}/transition/",
                {"to_status": target},
                format="json",
            )
            self.assertEqual(response.status_code, 200, response.content)

        requests = [
            ("post", f"{CONTRACTS_URL}{contract_id}/packages/", {"name": "بسته دوم"}),
            (
                "patch",
                f"{CONTRACTS_URL}{contract_id}/packages/{package['id']}/",
                {"name": "ویرایش"},
            ),
            (
                "delete",
                f"{CONTRACTS_URL}{contract_id}/packages/{package['id']}/",
                None,
            ),
            ("post", f"{CONTRACTS_URL}{contract_id}/sites/", {"name": "سایت دوم"}),
            (
                "patch",
                f"{CONTRACTS_URL}{contract_id}/sites/{site['id']}/",
                {"name": "ویرایش"},
            ),
            (
                "delete",
                f"{CONTRACTS_URL}{contract_id}/sites/{site['id']}/",
                None,
            ),
        ]
        for method, url, payload in requests:
            response = getattr(client, method)(url, payload, format="json")
            self.assertEqual(response.status_code, 400, (method, url, response.content))
            self.assertIn("contract_status", response.json())
        self.assertEqual(
            len(client.get(f"{CONTRACTS_URL}{contract_id}/packages/").json()), 1,
        )
        self.assertEqual(
            len(client.get(f"{CONTRACTS_URL}{contract_id}/sites/").json()), 1,
        )
        self.assertEqual(ContractPackage.objects.count(), 1)
        self.assertEqual(ContractSite.objects.count(), 1)

    # ---------------------------------------------------------------- audit completeness
    def test_audit_log_written_for_every_commercial_mutation(self):
        client = self.api(self.sales)
        created = self.make_proposal(title="ممیزی")
        proposal_id = created["id"]
        self.assertEqual(
            client.patch(
                f"{PROPOSALS_URL}{proposal_id}/",
                {"lead": self.lead.id},
                format="json",
            ).status_code,
            200,
        )
        version = client.post(
            f"{PROPOSALS_URL}{proposal_id}/versions/",
            {"title": "نسخه دوم", "total_amount": "100.00"},
            format="json",
        ).json()
        self.assertEqual(
            self.submit_api(self.sales, proposal_id, version["id"]).status_code, 200,
        )
        self.assertEqual(
            self.decide_api(
                self.cto, proposal_id, version["id"], "approved", "تأیید",
            ).status_code,
            200,
        )
        contract_response = client.post(
            CONTRACTS_URL, {"proposal": proposal_id}, format="json",
        )
        self.assertEqual(contract_response.status_code, 201)
        contract_id = contract_response.json()["id"]
        self.assertEqual(
            client.patch(
                f"{CONTRACTS_URL}{contract_id}/", {"notes": "ممیزی"}, format="json",
            ).status_code,
            200,
        )
        self.assertEqual(
            client.post(
                f"{CONTRACTS_URL}{contract_id}/transition/",
                {"to_status": "active"},
                format="json",
            ).status_code,
            200,
        )
        package = client.post(
            f"{CONTRACTS_URL}{contract_id}/packages/",
            {"name": "بسته", "quantity": "1.00", "unit_price": "10.00"},
            format="json",
        ).json()
        self.assertEqual(
            client.patch(
                f"{CONTRACTS_URL}{contract_id}/packages/{package['id']}/",
                {"name": "بسته ویرایش"},
                format="json",
            ).status_code,
            200,
        )
        self.assertEqual(
            client.delete(
                f"{CONTRACTS_URL}{contract_id}/packages/{package['id']}/",
            ).status_code,
            204,
        )
        site = client.post(
            f"{CONTRACTS_URL}{contract_id}/sites/",
            {"name": "سایت", "capacity_kw": "10.00"},
            format="json",
        ).json()
        self.assertEqual(
            client.patch(
                f"{CONTRACTS_URL}{contract_id}/sites/{site['id']}/",
                {"name": "سایت ویرایش"},
                format="json",
            ).status_code,
            200,
        )
        self.assertEqual(
            client.delete(
                f"{CONTRACTS_URL}{contract_id}/sites/{site['id']}/",
            ).status_code,
            204,
        )
        self.assertEqual(
            client.post(
                f"{CONTRACTS_URL}{contract_id}/transition/",
                {"to_status": "signed"},
                format="json",
            ).status_code,
            200,
        )

        # Delete a separate draft proposal and a separate draft contract.
        draft_proposal = self.make_proposal(title="حذفی")
        self.assertEqual(
            client.delete(f"{PROPOSALS_URL}{draft_proposal['id']}/").status_code,
            204,
        )
        draft_contract = self.make_contract()
        draft_contract_id = draft_contract[0]["id"]
        self.assertEqual(
            client.delete(f"{CONTRACTS_URL}{draft_contract_id}/").status_code,
            204,
        )

        expected = [
            ("Proposal", "create"),
            ("Proposal", "update"),
            ("Proposal", "delete"),
            ("ProposalVersion", "create"),
            ("ProposalVersion", "update"),
            ("Contract", "create"),
            ("Contract", "update"),
            ("Contract", "delete"),
            ("ContractPackage", "create"),
            ("ContractPackage", "update"),
            ("ContractPackage", "delete"),
            ("ContractSite", "create"),
            ("ContractSite", "update"),
            ("ContractSite", "delete"),
        ]
        for model_name, action in expected:
            logs = AuditLog.objects.filter(
                tenant=self.tenant,
                model_name=model_name,
                action=action,
            )
            self.assertTrue(logs.exists(), (model_name, action))
            self.assertTrue(all(log.actor_type == "user" for log in logs))
            self.assertTrue(all(log.actor_id in (self.sales.id, self.cto.id) for log in logs))

        # ProposalVersion was updated both on submit and on decision.
        version_updates = AuditLog.objects.filter(
            tenant=self.tenant,
            model_name="ProposalVersion",
            action="update",
        )
        self.assertGreaterEqual(version_updates.count(), 2)
        # Contract transition audit payload captures before/after status.
        transition_log = AuditLog.objects.filter(
            tenant=self.tenant,
            model_name="Contract",
            object_id=contract_id,
            action="update",
            changes__has_key="status",
        ).first()
        self.assertIsNotNone(transition_log)
