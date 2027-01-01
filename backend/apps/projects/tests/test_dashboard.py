"""DEV-09: Management dashboard overview API + portal delivery_count tests."""
from decimal import Decimal

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.commercial.models import Contract, Proposal, ProposalVersion
from apps.crm.models import Lead, PublicInquiry
from apps.projects.models import DeliveryRecord, Program, Project, Site
from core.client_auth import create_client_tokens
from core.models import Client, Role, Tenant, User


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class BaseDashboardTest(TestCase):
    @classmethod
    def make_proposal(
        cls, *, title, total_amount, proposal_status, version_status,
        tenant, owner, lead=None, project=None,
    ):
        proposal = Proposal.objects.create(
            tenant=tenant,
            lead=lead,
            project=project,
            status=proposal_status,
            created_by=owner,
        )
        version = ProposalVersion.objects.create(
            proposal=proposal,
            version_no=1,
            title=title,
            total_amount=total_amount,
            status=version_status,
            created_by=owner,
        )
        proposal.current_version = version
        proposal.save(update_fields=["current_version"])
        return proposal

    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(code="DSH", name="Dashboard Tenant")
        cls.other_tenant = Tenant.objects.create(code="DSX", name="Other Tenant")

        cls.manager_role = Role.objects.create(
            tenant=cls.tenant, code="manager", name="Manager",
            can_view_all_projects=True,
        )
        cls.blocked_role = Role.objects.create(
            tenant=cls.tenant, code="limited", name="Limited",
            can_view_all_projects=False,
        )
        # A portal role must be denied even if its flags are permissive.
        cls.client_role = Role.objects.create(
            tenant=cls.tenant, code="client", name="Client",
            can_view_all_projects=True,
            can_create_project=True, can_edit_project=True,
        )
        cls.other_manager_role = Role.objects.create(
            tenant=cls.other_tenant, code="manager", name="Other Manager",
            can_view_all_projects=True,
        )

        cls.manager = User.objects.create_user(
            username="dsh-manager", email="dsh-manager@test.local", password="x",
            full_name="Dashboard Manager", tenant=cls.tenant,
            role=cls.manager_role,
        )
        cls.blocked = User.objects.create_user(
            username="dsh-blocked", email="dsh-blocked@test.local", password="x",
            full_name="Blocked", tenant=cls.tenant, role=cls.blocked_role,
        )
        cls.portal_user = User.objects.create_user(
            username="dsh-portal", email="dsh-portal@test.local", password="x",
            full_name="Portal User", tenant=cls.tenant, role=cls.client_role,
        )
        cls.other_manager = User.objects.create_user(
            username="dsh-other", email="dsh-other@test.local", password="x",
            full_name="Other Manager", tenant=cls.other_tenant,
            role=cls.other_manager_role,
        )
        cls.no_tenant = User.objects.create_user(
            username="dsh-no-tenant", email="dsh-no-tenant@test.local",
            password="x", full_name="No Tenant", tenant=None, role=None,
        )
        cls.superuser = User.objects.create_user(
            username="dsh-root", email="dsh-root@test.local", password="x",
            full_name="Root", tenant=None, role=None,
            is_staff=True, is_superuser=True,
        )

        cls.portal_client = Client.objects.create(
            tenant=cls.tenant, full_name="Dashboard Client",
            company_name="Dashboard Client Co", email="dsh-client@test.local",
        )
        cls.other_portal_client = Client.objects.create(
            tenant=cls.other_tenant, full_name="Other Client",
            company_name="Other Client Co", email="dsh-other-client@test.local",
        )

        cls.projects = {
            "draft": Project.objects.create(
                tenant=cls.tenant, code="DSH-DRAFT", name="Draft Project",
                client=cls.portal_client, status=Project.Status.DRAFT,
                created_by=cls.manager,
            ),
            "pending_pm": Project.objects.create(
                tenant=cls.tenant, code="DSH-PM", name="Pending PM Project",
                client=cls.portal_client, status=Project.Status.PENDING_PM,
                created_by=cls.manager,
            ),
            "approved": Project.objects.create(
                tenant=cls.tenant, code="DSH-APPROVED", name="Approved Project",
                client=cls.portal_client, status=Project.Status.APPROVED,
                created_by=cls.manager,
            ),
            "published": Project.objects.create(
                tenant=cls.tenant, code="DSH-PUBLISHED", name="Published Project",
                client=cls.portal_client, status=Project.Status.PUBLISHED,
                created_by=cls.manager,
            ),
        }
        cls.other_project = Project.objects.create(
            tenant=cls.other_tenant, code="DSX-PUBLISHED",
            name="Other Published Project", client=cls.other_portal_client,
            status=Project.Status.PUBLISHED, created_by=cls.other_manager,
        )
        cls.program = Program.objects.create(
            tenant=cls.tenant, project=cls.projects["published"],
            code="DSH-PRG-001", name="Published Program",
            created_by=cls.manager,
        )

        cls.lead = Lead.objects.create(
            tenant=cls.tenant, code="DSH-LD-0001", title="Converted Lead",
            contact_name="Ali", phone="09120000001", owner=cls.manager,
            contract_number="CN-DSH-1405-001",
        )
        cls.lost_lead = Lead.objects.create(
            tenant=cls.tenant, code="DSH-LD-0002", title="Lost Lead",
            contact_name="Sara", phone="09120000002", owner=cls.manager,
            status="lost",
        )

        cls.sites = {}
        for key, capacity in (
            ("micro", Decimal("500.00")),
            ("small", Decimal("3000.00")),
            ("medium", Decimal("10000.00")),
            ("large", Decimal("40000.00")),
        ):
            cls.sites[key] = Site.objects.create(
                tenant=cls.tenant,
                program=cls.program,
                lead=cls.lead,
                code=f"DSH-ST-{key.upper()}",
                name=f"{key} site",
                province="Tehran",
                city="Tehran",
                unit_count=1,
                capacity_per_unit_kw=capacity,
            )
        cls.other_program = Program.objects.create(
            tenant=cls.other_tenant, project=cls.other_project,
            code="DSX-PRG-001", name="Other Program",
            created_by=cls.other_manager,
        )
        cls.other_site = Site.objects.create(
            tenant=cls.other_tenant, program=cls.other_program,
            code="DSX-ST-0001", name="Other Site",
            province="Fars", city="Shiraz",
            unit_count=1, capacity_per_unit_kw=Decimal("100.00"),
        )

        cls.inquiry_requested = cls.make_inquiry(
            title="Requested", total=Decimal("1000.00"),
        )
        cls.inquiry_eligible = cls.make_inquiry(
            title="Eligible Converted", total=Decimal("2000.00"),
            qualification_status="eligible",
            converted_lead=cls.lead, status="converted",
        )
        cls.inquiry_lost = cls.make_inquiry(
            title="Lost Converted", total=Decimal("500.00"),
            converted_lead=cls.lost_lead, status="converted",
        )
        cls.make_inquiry(
            title="Rejected", total=Decimal("9000.00"), status="rejected",
        )
        cls.make_inquiry(
            title="Spam", total=Decimal("8000.00"), status="spam",
        )
        cls.make_inquiry(
            title="Other Tenant Inquiry", total=Decimal("7000.00"),
            tenant=cls.other_tenant,
        )

        cls.active_contract = Contract.objects.create(
            tenant=cls.tenant, contract_number="CN-DSH-1405-001",
            status=Contract.Status.ACTIVE, total_amount=Decimal("1000000.00"),
        )
        cls.signed_contract = Contract.objects.create(
            tenant=cls.tenant, contract_number="CN-DSH-1405-002",
            status=Contract.Status.SIGNED, total_amount=Decimal("2500000.00"),
        )
        cls.draft_contract = Contract.objects.create(
            tenant=cls.tenant, contract_number="CN-DSH-1405-003",
            status=Contract.Status.DRAFT, total_amount=Decimal("9999999.00"),
        )
        cls.other_contract = Contract.objects.create(
            tenant=cls.other_tenant, contract_number="CN-DSX-1405-001",
            status=Contract.Status.ACTIVE, total_amount=Decimal("9000000.00"),
        )

        cls.submitted_proposal = cls.make_proposal(
            title="Submitted Proposal", total_amount=Decimal("700000.00"),
            proposal_status=Proposal.Status.SUBMITTED,
            version_status=ProposalVersion.Status.SUBMITTED,
            tenant=cls.tenant, owner=cls.manager, lead=cls.lead,
        )
        cls.draft_proposal = cls.make_proposal(
            title="Draft Proposal", total_amount=Decimal("500000.00"),
            proposal_status=Proposal.Status.DRAFT,
            version_status=ProposalVersion.Status.DRAFT,
            tenant=cls.tenant, owner=cls.manager, lead=cls.lead,
        )
        cls.rejected_proposal = cls.make_proposal(
            title="Rejected Proposal", total_amount=Decimal("400000.00"),
            proposal_status=Proposal.Status.REJECTED,
            version_status=ProposalVersion.Status.REJECTED,
            tenant=cls.tenant, owner=cls.manager, lead=cls.lead,
        )
        cls.other_submitted_proposal = cls.make_proposal(
            title="Other Tenant Submitted Proposal",
            total_amount=Decimal("800000.00"),
            proposal_status=Proposal.Status.SUBMITTED,
            version_status=ProposalVersion.Status.SUBMITTED,
            tenant=cls.other_tenant, owner=cls.other_manager,
            project=cls.other_project,
        )

        # Deliveries: 4 in tenant A (2 active) and 1 active in tenant B.
        for site_key, status in (
            ("micro", DeliveryRecord.Status.PLANNED),
            ("small", DeliveryRecord.Status.IN_PROGRESS),
            ("medium", DeliveryRecord.Status.HANDED_OVER),
            ("large", DeliveryRecord.Status.CANCELLED),
        ):
            DeliveryRecord.objects.create(
                tenant=cls.tenant,
                project=cls.projects["published"],
                site=cls.sites[site_key],
                status=status,
                created_by=cls.manager,
            )
        DeliveryRecord.objects.create(
            tenant=cls.other_tenant, project=cls.other_project,
            site=cls.other_site, status=DeliveryRecord.Status.IN_PROGRESS,
            created_by=cls.other_manager,
        )

    @classmethod
    def make_inquiry(cls, *, title, total, tenant=None, **extra):
        data = {
            "tenant": tenant or cls.tenant,
            "title": title,
            "full_name": "Inquiry Contact",
            "email": "inquiry@test.local",
            "phone": "09120000009",
            "unit_count": 1,
            "total_capacity_kw": total,
            "site_count": 1,
            "installation_type": "ground",
            "contract_type": "epc",
            "financing_type": "self",
        }
        data.update(extra)
        return PublicInquiry.objects.create(**data)

    def api(self, user=None):
        client = APIClient()
        if user is not None:
            client.force_authenticate(user=user)
        return client

    def portal_api(self, client_obj):
        client = APIClient()
        tokens = create_client_tokens(client_obj)
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        return client

    def overview(self, user):
        response = self.api(user).get("/api/dashboard/management/overview/")
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()


class ManagementDashboardPermissionTests(BaseDashboardTest):
    def test_anonymous_and_portal_jwt_denied(self):
        url = "/api/dashboard/management/overview/"
        self.assertIn(APIClient().get(url).status_code, (401, 403))
        self.assertEqual(self.portal_api(self.portal_client).get(url).status_code, 403)

    def test_non_authorized_internal_users_denied(self):
        url = "/api/dashboard/management/overview/"
        for user in (self.blocked, self.portal_user, self.no_tenant):
            with self.subTest(user=user.username):
                self.assertEqual(self.api(user).get(url).status_code, 403)

    def test_manager_superuser_allowed_and_non_get_rejected(self):
        url = "/api/dashboard/management/overview/"
        self.assertEqual(self.api(self.manager).get(url).status_code, 200)
        self.assertEqual(self.api(self.superuser).get(url).status_code, 200)
        self.assertEqual(
            self.api(self.manager).post(url, {}, format="json").status_code, 405,
        )


class ManagementDashboardPayloadTests(BaseDashboardTest):
    def test_kpis_are_tenant_scoped(self):
        data = self.overview(self.manager)
        self.assertEqual(
            set(data),
            {"portfolio", "capacity", "delivery", "funnel"},
        )
        for alias in ("capacity_breakdown", "delivery_counts", "portfolio_funnel"):
            self.assertNotIn(alias, data)

        portfolio = data["portfolio"]
        self.assertEqual(
            set(portfolio),
            {
                "active_projects", "contracts_value",
                "pipeline_value", "total_capacity_kw",
            },
        )
        self.assertEqual(portfolio["active_projects"], 2)
        self.assertEqual(portfolio["contracts_value"], 3500000.0)
        self.assertEqual(portfolio["pipeline_value"], 700000.0)
        self.assertEqual(portfolio["total_capacity_kw"], 53500.0)
        self.assertEqual(data["capacity"]["total_kw"], 53500.0)

        other = self.overview(self.other_manager)
        self.assertEqual(other["portfolio"]["active_projects"], 1)
        self.assertEqual(other["portfolio"]["contracts_value"], 9000000.0)
        self.assertEqual(other["portfolio"]["pipeline_value"], 800000.0)
        self.assertEqual(other["portfolio"]["total_capacity_kw"], 100.0)
        self.assertEqual(other["capacity"]["total_kw"], 100.0)

    def test_capacity_by_project_and_total(self):
        data = self.overview(self.manager)
        capacity = data["capacity"]
        self.assertEqual(set(capacity), {"total_kw", "by_project"})
        self.assertNotIn("segments", capacity)
        self.assertNotIn("scale_bands", capacity)
        self.assertEqual(capacity["total_kw"], 53500.0)
        self.assertEqual(
            capacity["by_project"],
            [
                {
                    "code": "DSH-PUBLISHED",
                    "name": "Published Project",
                    "kw": 53500.0,
                },
            ],
        )

        other = self.overview(self.other_manager)
        self.assertEqual(
            other["capacity"]["by_project"],
            [
                {
                    "code": "DSX-PUBLISHED",
                    "name": "Other Published Project",
                    "kw": 100.0,
                },
            ],
        )

    def test_delivery_counts_by_status(self):
        data = self.overview(self.manager)
        delivery = data["delivery"]
        self.assertEqual(set(delivery), {"counts"})
        self.assertNotIn("deliveries", data)
        self.assertEqual(len(delivery["counts"]), 7)
        for row in delivery["counts"]:
            self.assertEqual(set(row), {"status", "label", "count"})
            self.assertNotIn("state", row)
        counts = {row["status"]: row["count"] for row in delivery["counts"]}
        self.assertEqual(
            list(counts),
            ["planned", "in_progress", "installed", "commissioned",
             "handed_over", "on_hold", "cancelled"],
        )
        self.assertEqual(counts["planned"], 1)
        self.assertEqual(counts["in_progress"], 1)
        self.assertEqual(counts["handed_over"], 1)
        self.assertEqual(counts["cancelled"], 1)
        self.assertEqual(counts["installed"], 0)
        self.assertEqual(counts["commissioned"], 0)
        self.assertEqual(counts["on_hold"], 0)

    def test_funnel_pipeline_stages_are_tenant_scoped(self):
        data = self.overview(self.manager)
        funnel = data["funnel"]
        self.assertEqual(set(funnel), {"stages"})
        stages = funnel["stages"]
        self.assertEqual(len(stages), 4)
        self.assertEqual(
            [stage["key"] for stage in stages],
            ["leads", "projects", "deliveries", "handed_over"],
        )
        self.assertEqual(
            [stage["label"] for stage in stages],
            ["سرنخ‌ها", "پروژه‌ها", "تحویل‌ها", "تحویل‌شده"],
        )
        self.assertEqual(
            [stage["count"] for stage in stages],
            [2, 4, 4, 1],
        )
        for stage in stages:
            self.assertEqual(set(stage), {"key", "label", "count"})

        other = self.overview(self.other_manager)
        self.assertEqual(
            [stage["count"] for stage in other["funnel"]["stages"]],
            [0, 1, 1, 0],
        )

    def test_funnel_behavior_with_single_lead_project_and_handed_over_delivery(self):
        tenant = Tenant.objects.create(code="FNL", name="Funnel Tenant")
        role = Role.objects.create(
            tenant=tenant, code="manager", name="Manager",
            can_view_all_projects=True,
        )
        user = User.objects.create_user(
            username="fnl-manager", email="fnl-manager@test.local",
            password="x", full_name="Funnel Manager",
            tenant=tenant, role=role,
        )
        client_obj = Client.objects.create(
            tenant=tenant, full_name="Funnel Client",
            company_name="Funnel Client Co", email="fnl-client@test.local",
        )
        Lead.objects.create(
            tenant=tenant, code="FNL-LD-0001", title="Funnel Lead",
            contact_name="Funnel Contact", phone="09120000010", owner=user,
        )
        project = Project.objects.create(
            tenant=tenant, code="FNL-PRJ-001", name="Funnel Project",
            client=client_obj, status=Project.Status.PUBLISHED,
            created_by=user,
        )
        program = Program.objects.create(
            tenant=tenant, project=project, code="FNL-PRG-001",
            name="Funnel Program", created_by=user,
        )
        site = Site.objects.create(
            tenant=tenant, program=program, code="FNL-ST-001",
            name="Funnel Site", province="Tehran", city="Tehran",
            unit_count=1, capacity_per_unit_kw=Decimal("100.00"),
        )

        stages = self.overview(user)["funnel"]["stages"]
        self.assertEqual(
            [stage["count"] for stage in stages],
            [1, 1, 0, 0],
        )

        DeliveryRecord.objects.create(
            tenant=tenant, project=project, site=site,
            status=DeliveryRecord.Status.HANDED_OVER, created_by=user,
        )
        stages = self.overview(user)["funnel"]["stages"]
        self.assertEqual(
            [stage["count"] for stage in stages],
            [1, 1, 1, 1],
        )

    def test_superuser_sees_all_tenants(self):
        data = self.overview(self.superuser)
        self.assertEqual(data["portfolio"]["active_projects"], 3)
        self.assertEqual(data["portfolio"]["contracts_value"], 12500000.0)
        self.assertEqual(data["portfolio"]["pipeline_value"], 1500000.0)
        self.assertEqual(data["portfolio"]["total_capacity_kw"], 53600.0)
        self.assertEqual(data["capacity"]["total_kw"], 53600.0)
        self.assertEqual(
            data["capacity"]["by_project"],
            [
                {
                    "code": "DSH-PUBLISHED",
                    "name": "Published Project",
                    "kw": 53500.0,
                },
                {
                    "code": "DSX-PUBLISHED",
                    "name": "Other Published Project",
                    "kw": 100.0,
                },
            ],
        )
        counts = {row["status"]: row["count"] for row in data["delivery"]["counts"]}
        self.assertEqual(counts["in_progress"], 2)
        stages = {row["key"]: row["count"] for row in data["funnel"]["stages"]}
        self.assertEqual(
            stages,
            {
                "leads": 2,
                "projects": 5,
                "deliveries": 5,
                "handed_over": 1,
            },
        )

    def test_portfolio_values_ignore_non_active_contracts_and_non_submitted_proposals(self):
        Contract.objects.create(
            tenant=self.tenant, contract_number="CN-DSH-1405-004",
            status=Contract.Status.CANCELLED, total_amount=Decimal("500.00"),
        )
        self.make_proposal(
            title="Accepted Proposal", total_amount=Decimal("300.00"),
            proposal_status=Proposal.Status.ACCEPTED,
            version_status=ProposalVersion.Status.ACCEPTED,
            tenant=self.tenant, owner=self.manager, lead=self.lead,
        )
        data = self.overview(self.manager)
        self.assertEqual(data["portfolio"]["contracts_value"], 3500000.0)
        self.assertEqual(data["portfolio"]["pipeline_value"], 700000.0)

    def test_empty_tenant_returns_zeroed_payload(self):
        empty_tenant = Tenant.objects.create(code="EMP", name="Empty")
        role = Role.objects.create(
            tenant=empty_tenant, code="manager", name="Manager",
            can_view_all_projects=True,
        )
        user = User.objects.create_user(
            username="emp-manager", email="emp-manager@test.local",
            password="x", tenant=empty_tenant, role=role,
        )
        data = self.overview(user)
        self.assertEqual(
            set(data),
            {"portfolio", "capacity", "delivery", "funnel"},
        )
        for alias in ("capacity_breakdown", "delivery_counts", "portfolio_funnel"):
            self.assertNotIn(alias, data)
        self.assertEqual(
            data["portfolio"],
            {
                "active_projects": 0,
                "contracts_value": 0.0,
                "pipeline_value": 0.0,
                "total_capacity_kw": 0.0,
            },
        )
        self.assertEqual(data["capacity"], {"total_kw": 0.0, "by_project": []})
        self.assertTrue(all(
            item["count"] == 0 for item in data["delivery"]["counts"]
        ))
        self.assertEqual(
            [stage["key"] for stage in data["funnel"]["stages"]],
            ["leads", "projects", "deliveries", "handed_over"],
        )
        self.assertTrue(all(
            item["count"] == 0 for item in data["funnel"]["stages"]
        ))


class PortalDeliveryCountTests(BaseDashboardTest):
    def test_portal_project_detail_includes_delivery_count(self):
        portal = self.portal_api(self.portal_client)
        url = f"/api/portal/projects/{self.projects['published'].code}/"
        response = portal.get(url)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["delivery_count"], 4)

        draft_url = f"/api/portal/projects/{self.projects['draft'].code}/"
        self.assertEqual(portal.get(draft_url).status_code, 404)

    def test_portal_delivery_count_is_only_for_requested_project(self):
        # Add another project for the same client with no deliveries.
        other_project = Project.objects.create(
            tenant=self.tenant, code="DSH-EMPTY", name="No Deliveries",
            client=self.portal_client, status=Project.Status.PUBLISHED,
            created_by=self.manager,
        )
        portal = self.portal_api(self.portal_client)
        response = portal.get(f"/api/portal/projects/{other_project.code}/")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["delivery_count"], 0)
