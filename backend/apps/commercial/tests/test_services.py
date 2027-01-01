"""DEV-07b: Commercial service unit tests (15 tests)."""
from datetime import date
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.commercial import services
from apps.commercial.models import (
    Approval,
    Contract,
    ContractPackage,
    ContractSite,
    Proposal,
    ProposalVersion,
)
from apps.crm.models import Lead, PublicInquiry
from apps.projects.models import Package, Program, Project, Site
from core.models import AuditLog, Client, Role, Tenant, User


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class CommercialServiceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(code="SVC-A", name="Service Tenant A")
        cls.tenant_b = Tenant.objects.create(code="SVC-B", name="Service Tenant B")
        cls.sales = User.objects.create_user(
            username="svc-sales",
            email="svc-sales@test.local",
            password="x",
            full_name="Sales One",
            tenant=cls.tenant,
            role=Role.objects.get(tenant=cls.tenant, code="sales"),
        )
        cls.cto = User.objects.create_user(
            username="svc-cto",
            email="svc-cto@test.local",
            password="x",
            full_name="CTO One",
            tenant=cls.tenant,
            role=Role.objects.get(tenant=cls.tenant, code="CTO"),
        )
        cls.accountant = User.objects.create_user(
            username="svc-accountant",
            email="svc-accountant@test.local",
            password="x",
            full_name="Accountant One",
            tenant=cls.tenant,
            role=Role.objects.get(tenant=cls.tenant, code="accountant"),
        )
        cls.other_sales = User.objects.create_user(
            username="svc-other-sales",
            email="svc-other-sales@test.local",
            password="x",
            full_name="Other Sales",
            tenant=cls.tenant_b,
            role=Role.objects.get(tenant=cls.tenant_b, code="sales"),
        )
        cls.client_obj = Client.objects.create(
            tenant=cls.tenant,
            full_name="Commercial Client",
            company_name="Commercial Co",
            email="commercial-client@test.local",
        )
        cls.other_client = Client.objects.create(
            tenant=cls.tenant_b,
            full_name="Other Client",
            company_name="Other Co",
            email="commercial-other-client@test.local",
        )

    def setUp(self):
        self.inquiry = PublicInquiry.objects.create(
            tenant=self.tenant,
            full_name="Ali",
            email="ali@test.local",
            phone="09120000201",
            title="10kW rooftop inquiry",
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
            title="Commercial Lead",
            contact_name="Sara",
            phone="09120000202",
            owner=self.sales,
        )
        self.project = Project.objects.create(
            tenant=self.tenant,
            code="SVC-P1",
            name="Commercial Project",
            client=self.client_obj,
            created_by=self.sales,
        )
        self.other_lead = Lead.objects.create(
            tenant=self.tenant_b,
            title="Other Lead",
            contact_name="Reza",
            phone="09120000203",
            owner=self.other_sales,
        )
        self.other_project = Project.objects.create(
            tenant=self.tenant_b,
            code="SVC-P2",
            name="Other Project",
            client=self.other_client,
            created_by=self.other_sales,
        )
        self.program = Program.objects.create(
            tenant=self.tenant,
            project=self.project,
            code="SVC-PRG1",
            name="Commercial Program",
            created_by=self.sales,
        )
        self.package = Package.objects.create(
            program=self.program,
            name="Tehran Package",
            province="Tehran",
        )
        self.site = Site.objects.create(
            tenant=self.tenant,
            program=self.program,
            code="SVC-S1",
            name="Tehran Site",
            province="Tehran",
            city="Tehran",
            address="Tehran, Valiasr St",
            unit_count=10,
            capacity_per_unit_kw=Decimal("5.00"),
            total_capacity_kw=Decimal("50.00"),
        )

    # ---------------------------------------------------------------- helpers
    def make_proposal(self, anchor_type="inquiry", anchor_id=None, **overrides):
        if anchor_id is None:
            anchor_id = {
                "inquiry": self.inquiry.id,
                "lead": self.lead.id,
                "project": str(self.project.id),
            }[anchor_type]
        data = {
            "anchor_type": anchor_type,
            "anchor_id": anchor_id,
            "user": self.sales,
            "title": "پیشنهاد تجاری ۱۰ کیلووات",
            "scope_summary": "طراحی، تأمین و اجرا",
            "line_items": [
                {"description": "پنل", "quantity": 20, "unit_price": 5000000},
            ],
            "total_amount": "100000000.00",
            "currency": "IRT",
            "payment_terms": "۵۰٪ پیش‌پرداخت",
            "valid_until": date(2027, 6, 1),
        }
        data.update(overrides)
        return services.create_proposal(**data)

    def submit(self, proposal, user=None):
        user = user or self.sales
        version = proposal.current_version
        return services.submit_proposal_version(version, user=user)

    def accepted_proposal(self, **overrides):
        proposal = self.make_proposal(**overrides)
        self.submit(proposal)
        proposal.refresh_from_db()
        services.decide_proposal_version(
            proposal.current_version,
            user=self.cto,
            decision="approved",
            note="تأیید شد",
        )
        proposal.refresh_from_db()
        return proposal

    # ---------------------------------------------------------------- 1-3: numbering
    def test_generate_contract_number_is_sequential_within_year(self):
        year = timezone.localdate().year
        first = services.generate_contract_number(self.tenant)
        self.assertEqual(first, f"CN-SVC-A-{year}-0001")
        Contract.objects.create(tenant=self.tenant, contract_number=first)
        second = services.generate_contract_number(self.tenant)
        self.assertEqual(second, f"CN-SVC-A-{year}-0002")
        Contract.objects.create(tenant=self.tenant, contract_number=second)
        third = services.generate_contract_number(self.tenant)
        self.assertEqual(third, f"CN-SVC-A-{year}-0003")

    def test_generate_contract_number_is_per_tenant(self):
        year = timezone.localdate().year
        first_a = services.generate_contract_number(self.tenant)
        first_b = services.generate_contract_number(self.tenant_b)
        self.assertEqual(first_a, f"CN-SVC-A-{year}-0001")
        self.assertEqual(first_b, f"CN-SVC-B-{year}-0001")
        Contract.objects.create(tenant=self.tenant, contract_number=first_a)
        self.assertEqual(
            services.generate_contract_number(self.tenant),
            f"CN-SVC-A-{year}-0002",
        )
        self.assertEqual(
            services.generate_contract_number(self.tenant_b),
            f"CN-SVC-B-{year}-0001",
        )

    def test_generate_contract_number_is_per_year(self):
        year = timezone.localdate().year
        # A high sequence in the previous year must not leak into this year.
        Contract.objects.create(
            tenant=self.tenant,
            contract_number=f"CN-SVC-A-{year - 1}-0009",
        )
        self.assertEqual(
            services.generate_contract_number(self.tenant),
            f"CN-SVC-A-{year}-0001",
        )
        Contract.objects.create(
            tenant=self.tenant,
            contract_number=f"CN-SVC-A-{year}-0001",
        )
        self.assertEqual(
            services.generate_contract_number(self.tenant),
            f"CN-SVC-A-{year}-0002",
        )

    # ---------------------------------------------------------------- 4-7: proposal anchors
    def test_create_proposal_with_inquiry_anchor_creates_version_one(self):
        proposal = self.make_proposal(anchor_type="inquiry")
        self.assertEqual(proposal.tenant_id, self.tenant.id)
        self.assertEqual(proposal.inquiry_id, self.inquiry.id)
        self.assertIsNone(proposal.lead_id)
        self.assertIsNone(proposal.project_id)
        self.assertEqual(proposal.status, Proposal.Status.DRAFT)
        self.assertEqual(proposal.created_by_id, self.sales.id)
        self.assertIsNotNone(proposal.current_version_id)
        version = proposal.current_version
        self.assertEqual(version.version_no, 1)
        self.assertEqual(version.status, ProposalVersion.Status.DRAFT)
        self.assertEqual(version.currency, "IRT")
        self.assertEqual(version.total_amount, Decimal("100000000.00"))
        self.assertEqual(version.created_by_id, self.sales.id)
        self.assertEqual(version.proposal_id, proposal.id)
        self.assertTrue(AuditLog.objects.filter(
            tenant=self.tenant,
            model_name="Proposal",
            object_id=proposal.id,
            action="create",
            actor_id=self.sales.id,
        ).exists())

    def test_create_proposal_with_lead_anchor(self):
        proposal = self.make_proposal(anchor_type="lead")
        self.assertEqual(proposal.lead_id, self.lead.id)
        self.assertIsNone(proposal.inquiry_id)
        self.assertIsNone(proposal.project_id)
        self.assertEqual(proposal.current_version.version_no, 1)
        self.assertEqual(proposal.current_version.title, "پیشنهاد تجاری ۱۰ کیلووات")

    def test_create_proposal_with_project_anchor_uses_uuid(self):
        proposal = self.make_proposal(
            anchor_type="project",
            anchor_id=str(self.project.id),
        )
        self.assertEqual(proposal.project_id, self.project.id)
        self.assertIsNone(proposal.inquiry_id)
        self.assertIsNone(proposal.lead_id)
        self.assertEqual(proposal.current_version.version_no, 1)
        self.assertEqual(proposal.status, Proposal.Status.DRAFT)

    def test_proposal_requires_an_anchor_and_valid_anchor_type(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Proposal.objects.create(tenant=self.tenant, created_by=self.sales)
        with self.assertRaises(ValidationError) as ctx:
            self.make_proposal(anchor_type="other", anchor_id=1)
        self.assertIn("anchor_type", ctx.exception.detail)
        with self.assertRaises(ValidationError) as ctx:
            self.make_proposal(
                anchor_type="lead",
                anchor_id=self.other_lead.id,
            )
        self.assertIn("anchor_id", ctx.exception.detail)

    # ---------------------------------------------------------------- 8-12: version lifecycle
    def test_add_proposal_version_guard(self):
        proposal = self.make_proposal()
        version_two = services.add_proposal_version(
            proposal,
            user=self.sales,
            title="نسخه دوم",
            scope_summary="محدوده دوم",
            line_items=[],
            total_amount="120000000.00",
            currency="USD",
        )
        self.assertEqual(version_two.version_no, 2)
        self.assertEqual(version_two.currency, "USD")
        proposal.refresh_from_db()
        self.assertEqual(proposal.current_version_id, version_two.id)
        self.assertEqual(proposal.versions.count(), 2)
        self.assertTrue(AuditLog.objects.filter(
            model_name="ProposalVersion",
            object_id=version_two.id,
            action="create",
        ).exists())

        self.submit(proposal)
        with self.assertRaises(ValidationError) as ctx:
            services.add_proposal_version(
                proposal,
                user=self.sales,
                title="نسخه سوم",
                scope_summary="",
                line_items=[],
                total_amount="1.00",
            )
        self.assertIn("proposal_status", ctx.exception.detail)
        self.assertEqual(proposal.versions.count(), 2)

    def test_submit_proposal_version_guard(self):
        proposal = self.make_proposal()
        version = proposal.current_version
        submitted = services.submit_proposal_version(version, user=self.sales)
        self.assertEqual(submitted.status, ProposalVersion.Status.SUBMITTED)
        self.assertIsNotNone(submitted.submitted_at)
        self.assertEqual(submitted.submitted_by_id, self.sales.id)
        proposal.refresh_from_db()
        self.assertEqual(proposal.status, Proposal.Status.SUBMITTED)
        self.assertTrue(AuditLog.objects.filter(
            model_name="ProposalVersion",
            object_id=version.id,
            action="update",
        ).exists())

        with self.assertRaises(ValidationError) as ctx:
            services.submit_proposal_version(submitted, user=self.sales)
        self.assertIn("status", ctx.exception.detail)

    def test_decide_proposal_version_blocks_self_approval(self):
        proposal = self.make_proposal()
        version = self.submit(proposal)
        with self.assertRaises(ValidationError) as ctx:
            services.decide_proposal_version(
                version,
                user=self.sales,
                decision="approved",
                note="خودم تأیید می‌کنم",
            )
        self.assertIn("self_approval", ctx.exception.detail)
        version.refresh_from_db()
        proposal.refresh_from_db()
        self.assertEqual(version.status, ProposalVersion.Status.SUBMITTED)
        self.assertEqual(proposal.status, Proposal.Status.SUBMITTED)
        self.assertFalse(Approval.objects.filter(proposal_version=version).exists())

    def test_decide_proposal_version_requires_submitted_status_and_valid_decision(self):
        proposal = self.make_proposal()
        version = proposal.current_version
        with self.assertRaises(ValidationError) as ctx:
            services.decide_proposal_version(
                version, user=self.cto, decision="approved",
            )
        self.assertIn("status", ctx.exception.detail)

        version = self.submit(proposal)
        with self.assertRaises(ValidationError) as ctx:
            services.decide_proposal_version(
                version, user=self.cto, decision="maybe",
            )
        self.assertIn("decision", ctx.exception.detail)
        version.refresh_from_db()
        self.assertEqual(version.status, ProposalVersion.Status.SUBMITTED)

    def test_decide_proposal_version_approve_and_reject_create_approval(self):
        proposal = self.make_proposal()
        version = self.submit(proposal)
        decided = services.decide_proposal_version(
            version,
            user=self.cto,
            decision="approved",
            note="تأیید مدیریت",
        )
        self.assertEqual(decided.status, ProposalVersion.Status.ACCEPTED)
        self.assertEqual(decided.decided_by_id, self.cto.id)
        self.assertIsNotNone(decided.decided_at)
        self.assertEqual(decided.decision_note, "تأیید مدیریت")
        approval = Approval.objects.get(proposal_version=decided)
        self.assertEqual(approval.decision, Approval.Decision.APPROVED)
        self.assertEqual(approval.decided_by_id, self.cto.id)
        self.assertIsNone(approval.contract_id)
        proposal.refresh_from_db()
        self.assertEqual(proposal.status, Proposal.Status.ACCEPTED)
        self.assertEqual(proposal.accepted_by_id, self.cto.id)
        self.assertIsNotNone(proposal.accepted_at)

        rejected_proposal = self.make_proposal(title="پیشنهاد دوم")
        rejected_version = self.submit(rejected_proposal)
        rejected = services.decide_proposal_version(
            rejected_version,
            user=self.cto,
            decision="rejected",
            note="قیمت بالا",
        )
        self.assertEqual(rejected.status, ProposalVersion.Status.REJECTED)
        self.assertEqual(rejected.decision_note, "قیمت بالا")
        rejected_approval = Approval.objects.get(proposal_version=rejected)
        self.assertEqual(rejected_approval.decision, Approval.Decision.REJECTED)
        rejected_proposal.refresh_from_db()
        self.assertEqual(rejected_proposal.status, Proposal.Status.REJECTED)
        self.assertIsNone(rejected_proposal.accepted_by_id)
        self.assertIsNone(rejected_proposal.accepted_at)

    # ---------------------------------------------------------------- 13-15: contracts, transitions, snapshots
    def test_create_contract_guards_and_number_assignment(self):
        draft = self.make_proposal(title="پیش‌نویس")
        with self.assertRaises(ValidationError) as ctx:
            services.create_contract(draft, user=self.sales)
        self.assertIn("proposal", ctx.exception.detail)

        accepted = self.accepted_proposal(title="پذیرفته‌شده")
        year = timezone.localdate().year
        contract = services.create_contract(
            accepted,
            user=self.sales,
            effective_from=date(2027, 1, 1),
            effective_to=date(2027, 12, 31),
            notes="قرارداد اول",
        )
        self.assertEqual(contract.contract_number, f"CN-SVC-A-{year}-0001")
        self.assertEqual(contract.status, Contract.Status.DRAFT)
        self.assertEqual(contract.total_amount, accepted.current_version.total_amount)
        self.assertEqual(contract.currency, "IRT")
        self.assertEqual(contract.proposal_id, accepted.id)
        self.assertEqual(contract.created_by_id, self.sales.id)
        self.assertTrue(AuditLog.objects.filter(
            model_name="Contract",
            object_id=contract.id,
            action="create",
            object_code=contract.contract_number,
        ).exists())

        with self.assertRaises(ValidationError) as ctx:
            services.create_contract(accepted, user=self.sales)
        self.assertIn("proposal", ctx.exception.detail)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Contract.objects.create(
                    tenant=self.tenant,
                    proposal=accepted,
                    contract_number=f"CN-SVC-A-{year}-9999",
                )

    def test_transition_contract_matrix(self):
        def fresh(number, status=Contract.Status.DRAFT):
            return Contract.objects.create(
                tenant=self.tenant,
                contract_number=f"CN-TEST-{number}",
                status=status,
            )

        # Valid happy path: draft -> active -> signed -> closed.
        happy = fresh("HAPPY")
        happy = services.transition_contract(
            happy, user=self.sales, to_status="active", note="شروع",
        )
        self.assertEqual(happy.status, Contract.Status.ACTIVE)
        self.assertIsNone(happy.signed_at)
        happy = services.transition_contract(
            happy, user=self.sales, to_status="signed",
        )
        self.assertEqual(happy.status, Contract.Status.SIGNED)
        self.assertIsNotNone(happy.signed_at)
        happy = services.transition_contract(
            happy, user=self.sales, to_status="closed",
        )
        self.assertEqual(happy.status, Contract.Status.CLOSED)

        # Cancellation is allowed from draft, active and signed.
        for index, source in enumerate((
            Contract.Status.DRAFT,
            Contract.Status.ACTIVE,
            Contract.Status.SIGNED,
        )):
            contract = fresh(f"CANCEL-{index}", status=source)
            cancelled = services.transition_contract(
                contract, user=self.sales, to_status="cancelled",
            )
            self.assertEqual(cancelled.status, Contract.Status.CANCELLED)

        # Invalid transitions are rejected with a validation error.
        draft = fresh("INVALID")
        for target in ("signed", "closed", "bogus"):
            with self.assertRaises(ValidationError) as ctx:
                services.transition_contract(
                    draft, user=self.sales, to_status=target,
                )
            self.assertIn("status", ctx.exception.detail)
        closed = fresh("CLOSED", status=Contract.Status.CLOSED)
        with self.assertRaises(ValidationError) as ctx:
            services.transition_contract(
                closed, user=self.sales, to_status="cancelled",
            )
        self.assertIn("status", ctx.exception.detail)

        transition_logs = AuditLog.objects.filter(
            model_name="Contract",
            object_code="CN-TEST-HAPPY",
            action="update",
        )
        self.assertEqual(transition_logs.count(), 3)

    def test_package_and_site_snapshots_and_signed_contract_guard(self):
        accepted = self.accepted_proposal()
        contract = services.create_contract(accepted, user=self.sales)

        package_row = services.add_contract_package(
            contract,
            user=self.sales,
            name="بسته تهران",
            quantity="2",
            unit_price="100.50",
            notes="یادداشت بسته",
        )
        self.assertEqual(package_row.total, Decimal("201.00"))
        self.assertIsNone(package_row.package_id)
        linked_package = services.add_contract_package(
            contract,
            user=self.sales,
            package=self.package,
        )
        self.assertEqual(linked_package.name, "Tehran Package")
        self.assertEqual(linked_package.package_id, self.package.id)
        self.assertEqual(linked_package.total, Decimal("0.00"))

        site_row = services.add_contract_site(
            contract,
            user=self.sales,
            site=self.site,
        )
        self.assertEqual(site_row.name, "Tehran Site")
        self.assertEqual(site_row.address, "Tehran, Valiasr St")
        self.assertEqual(site_row.capacity_kw, Decimal("50.00"))
        self.assertEqual(site_row.site_id, self.site.id)
        standalone_site = services.add_contract_site(
            contract,
            user=self.sales,
            name="سایت مستقل",
            address="تهران",
            capacity_kw="25.00",
        )
        self.assertIsNone(standalone_site.site_id)
        self.assertEqual(standalone_site.capacity_kw, Decimal("25.00"))

        services.transition_contract(contract, user=self.sales, to_status="active")
        services.transition_contract(contract, user=self.sales, to_status="signed")
        with self.assertRaises(ValidationError) as ctx:
            services.add_contract_package(
                contract, user=self.sales, name="بعد از امضا",
            )
        self.assertIn("contract_status", ctx.exception.detail)
        with self.assertRaises(ValidationError) as ctx:
            services.add_contract_site(
                contract, user=self.sales, name="سایت بعد از امضا",
            )
        self.assertIn("contract_status", ctx.exception.detail)
        with self.assertRaises(ValidationError) as ctx:
            services.update_contract_package(
                contract,
                user=self.sales,
                package_id=package_row.id,
                name="ویرایش ممنوع",
            )
        self.assertIn("contract_status", ctx.exception.detail)
        with self.assertRaises(ValidationError) as ctx:
            services.update_contract_site(
                contract,
                user=self.sales,
                site_id=site_row.id,
                name="ویرایش ممنوع",
            )
        self.assertIn("contract_status", ctx.exception.detail)
        self.assertTrue(AuditLog.objects.filter(
            model_name="ContractPackage",
            object_id=package_row.id,
            action="create",
        ).exists())
        self.assertTrue(AuditLog.objects.filter(
            model_name="ContractSite",
            object_id=site_row.id,
            action="create",
        ).exists())
