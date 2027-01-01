"""DEV-08a / BR-08-01: Lead→Project conversion (Option C) tests."""
from django.core.exceptions import ValidationError as DjangoValidationError
from django.test import TestCase, override_settings
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.test import APIClient

from apps.commercial.models import Contract, Proposal
from apps.crm.models import Lead
from apps.projects.models import Project
from apps.projects.services.handover import (
    HandoverConflict,
    convert_lead_to_project,
)
from core.models import AuditLog, Client, Role, Tenant, User

_UNSET = object()


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class BaseHandoverTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant_a = Tenant.objects.create(code="HND-A", name="Handover A")
        cls.tenant_b = Tenant.objects.create(code="HND-B", name="Handover B")

        cls.sales_role = Role.objects.get(tenant=cls.tenant_a, code="sales")
        cls.accountant_role = Role.objects.get(tenant=cls.tenant_a, code="accountant")
        cls.sales_b_role = Role.objects.get(tenant=cls.tenant_b, code="sales")
        cls.client_role = Role.objects.create(
            tenant=cls.tenant_a,
            code="client",
            name="Portal Client",
            can_view_all_projects=True,
            can_create_project=True,
        )

        cls.sales = User.objects.create_user(
            username="hnd-sales", email="hnd-sales@test.local", password="x",
            full_name="Handover Sales", tenant=cls.tenant_a, role=cls.sales_role,
        )
        cls.accountant = User.objects.create_user(
            username="hnd-accountant", email="hnd-accountant@test.local",
            password="x", full_name="Handover Accountant",
            tenant=cls.tenant_a, role=cls.accountant_role,
        )
        cls.sales_b = User.objects.create_user(
            username="hnd-sales-b", email="hnd-sales-b@test.local", password="x",
            full_name="Handover Sales B",
            tenant=cls.tenant_b, role=cls.sales_b_role,
        )
        cls.client_user = User.objects.create_user(
            username="hnd-client", email="hnd-client@test.local", password="x",
            full_name="Portal Client User",
            tenant=cls.tenant_a, role=cls.client_role,
        )
        cls.no_tenant = User.objects.create_user(
            username="hnd-no-tenant", email="hnd-no-tenant@test.local",
            password="x", full_name="No Tenant", tenant=None, role=None,
        )
        cls.superuser = User.objects.create_user(
            username="hnd-root", email="hnd-root@test.local", password="x",
            full_name="Root", tenant=None, role=None,
            is_staff=True, is_superuser=True,
        )

        cls.client_a = Client.objects.create(
            tenant=cls.tenant_a, full_name="Client A",
            company_name="Client A Co", email="hnd-client-a@test.local",
        )
        cls.client_a2 = Client.objects.create(
            tenant=cls.tenant_a, full_name="Client A2",
            company_name="Client A2 Co", email="hnd-client-a2@test.local",
        )
        cls.client_b = Client.objects.create(
            tenant=cls.tenant_b, full_name="Client B",
            company_name="Client B Co", email="hnd-client-b@test.local",
        )

    def setUp(self):
        self._seq = 0

    def _next(self):
        self._seq += 1
        return self._seq

    def make_lead(
        self, *, tenant=None, code=None, status="qualified", client=_UNSET,
        title="Lead Title", notes="Lead notes",
        contract_number="LEGACY-CN-IGNORED",
    ):
        tenant = tenant or self.tenant_a
        if code is None:
            code = f"{tenant.code}-LD-{self._next():04d}"
        if client is _UNSET:
            client = self.client_a if tenant.pk == self.tenant_a.pk else self.client_b
        return Lead.objects.create(
            tenant=tenant,
            code=code,
            title=title,
            contact_name="Lead Contact",
            phone="09120000000",
            status=status,
            notes=notes,
            owner=self.sales,
            client=client,
            contract_number=contract_number,
        )

    def make_contract(
        self, *, lead, tenant=None, status=Contract.Status.ACTIVE,
        contract_number=None, proposal=None, proposal_tenant=None,
    ):
        tenant = tenant or lead.tenant
        if proposal is None:
            proposal = Proposal.objects.create(
                tenant=proposal_tenant or tenant,
                lead=lead,
                created_by=self.sales,
            )
        if contract_number is None:
            contract_number = f"CN-{tenant.code}-2027-{self._next():04d}"
        return Contract.objects.create(
            tenant=tenant,
            proposal=proposal,
            contract_number=contract_number,
            status=status,
            created_by=self.sales,
        )

    def api(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def convert_url(self, lead):
        return f"/api/crm/leads/{lead.pk}/convert/"

    def assert_validation_key(self, key, fn):
        with self.assertRaises(ValidationError) as ctx:
            fn()
        self.assertIn(key, ctx.exception.detail)
        return ctx.exception

    def assert_conflict_key(self, key, fn):
        with self.assertRaises(HandoverConflict) as ctx:
            fn()
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertIn(key, ctx.exception.detail)
        return ctx.exception


class HandoverServiceTests(BaseHandoverTest):
    def test_conversion_preserves_identifiers_relationships_and_audit(self):
        lead = self.make_lead(
            code="HND-A-LD-KEEP1234",
            status="qualified",
            contract_number="LEGACY-IGNORED",
            notes="Lead note",
        )
        contract = self.make_contract(
            lead=lead, contract_number="CN-HND-2027-0001",
        )

        project, created = convert_lead_to_project(
            lead_id=lead.pk, user=self.sales,
        )

        self.assertTrue(created)
        self.assertEqual(project.code, "HND-A-LD-KEEP1234")
        self.assertEqual(project.code, lead.code)
        self.assertEqual(lead.reference_code, lead.code)
        self.assertFalse(project.code.startswith("PRJ-"))
        self.assertEqual(project.status, Project.Status.DRAFT)
        self.assertEqual(project.lead_id, lead.id)
        self.assertEqual(project.contract_id, contract.id)
        self.assertEqual(project.client_id, self.client_a.id)
        self.assertEqual(project.tenant_id, self.tenant_a.id)
        self.assertEqual(project.name, "Lead Title")
        self.assertEqual(project.description, "Lead note")
        self.assertEqual(project.created_by_id, self.sales.id)

        lead.refresh_from_db()
        contract.refresh_from_db()
        self.assertEqual(lead.code, "HND-A-LD-KEEP1234")
        self.assertEqual(lead.status, "qualified")
        self.assertEqual(lead.contract_number, "LEGACY-IGNORED")
        self.assertEqual(contract.contract_number, "CN-HND-2027-0001")
        self.assertEqual(contract.status, Contract.Status.ACTIVE)

        audit = AuditLog.objects.get(
            model_name="Project", object_code=project.code,
        )
        self.assertIsNone(audit.object_id)
        self.assertEqual(audit.action, "create")
        self.assertEqual(audit.tenant_id, self.tenant_a.id)
        self.assertEqual(audit.changes["project_id"], str(project.id))
        self.assertEqual(audit.changes["lead_id"], lead.id)
        self.assertEqual(
            audit.changes["lead_reference_code"], "HND-A-LD-KEEP1234",
        )
        self.assertEqual(audit.changes["contract_id"], contract.id)
        self.assertEqual(
            audit.changes["contract_number"], "CN-HND-2027-0001",
        )

    def test_signed_contract_is_valid(self):
        lead = self.make_lead()
        contract = self.make_contract(
            lead=lead, status=Contract.Status.SIGNED,
        )
        project, created = convert_lead_to_project(
            lead_id=lead.pk, user=self.sales,
        )
        self.assertTrue(created)
        self.assertEqual(project.contract_id, contract.id)
        contract.refresh_from_db()
        self.assertEqual(contract.status, Contract.Status.SIGNED)

    def test_missing_contract_rejected(self):
        lead = self.make_lead()
        self.assert_validation_key(
            "contract",
            lambda: convert_lead_to_project(lead_id=lead.pk, user=self.sales),
        )
        self.assertFalse(Project.objects.filter(lead=lead).exists())
        lead.refresh_from_db()
        self.assertEqual(lead.status, "qualified")

    def test_draft_cancelled_closed_contracts_rejected(self):
        for status in (
            Contract.Status.DRAFT,
            Contract.Status.CANCELLED,
            Contract.Status.CLOSED,
        ):
            with self.subTest(status=status):
                lead = self.make_lead()
                self.make_contract(lead=lead, status=status)
                self.assert_validation_key(
                    "contract_status",
                    lambda lead=lead: convert_lead_to_project(
                        lead_id=lead.pk, user=self.sales,
                    ),
                )
                self.assertFalse(Project.objects.filter(lead=lead).exists())

    def test_blank_contract_number_rejected(self):
        lead = self.make_lead()
        contract = self.make_contract(
            lead=lead, contract_number=f"TMP-{self._next()}",
        )
        for bad_number in ("   ", ""):
            with self.subTest(contract_number=repr(bad_number)):
                Contract.objects.filter(pk=contract.pk).update(
                    contract_number=bad_number,
                )
                self.assert_validation_key(
                    "contract_number",
                    lambda: convert_lead_to_project(
                        lead_id=lead.pk, user=self.sales,
                    ),
                )
                self.assertFalse(Project.objects.filter(lead=lead).exists())

    def test_lost_lead_rejected_and_status_preserved(self):
        lead = self.make_lead(status="lost")
        self.make_contract(lead=lead)
        self.assert_validation_key(
            "lead_status",
            lambda: convert_lead_to_project(lead_id=lead.pk, user=self.sales),
        )
        lead.refresh_from_db()
        self.assertEqual(lead.status, "lost")
        self.assertFalse(Project.objects.filter(lead=lead).exists())

    def test_blank_lead_code_rejected(self):
        lead = self.make_lead(code=f"TMP-{self._next()}")
        self.make_contract(lead=lead)
        Lead.objects.filter(pk=lead.pk).update(code="   ")
        self.assert_validation_key(
            "lead_code",
            lambda: convert_lead_to_project(lead_id=lead.pk, user=self.sales),
        )
        self.assertFalse(Project.objects.filter(lead=lead).exists())

    def test_missing_client_rejected(self):
        lead = self.make_lead(client=None)
        self.make_contract(lead=lead)
        self.assert_validation_key(
            "client",
            lambda: convert_lead_to_project(lead_id=lead.pk, user=self.sales),
        )
        self.assertFalse(Project.objects.filter(lead=lead).exists())

    def test_body_client_used_when_lead_has_no_client(self):
        lead = self.make_lead(client=None)
        self.make_contract(lead=lead)
        project, created = convert_lead_to_project(
            lead_id=lead.pk, user=self.sales, client_id=self.client_a2.id,
        )
        self.assertTrue(created)
        self.assertEqual(project.client_id, self.client_a2.id)

    def test_conflicting_body_client_rejected(self):
        lead = self.make_lead(client=self.client_a)
        self.make_contract(lead=lead)
        self.assert_validation_key(
            "client",
            lambda: convert_lead_to_project(
                lead_id=lead.pk, user=self.sales,
                client_id=self.client_a2.id,
            ),
        )
        self.assertFalse(Project.objects.filter(lead=lead).exists())

    def test_cross_tenant_body_client_rejected(self):
        lead = self.make_lead(client=None)
        self.make_contract(lead=lead)
        self.assert_validation_key(
            "tenant",
            lambda: convert_lead_to_project(
                lead_id=lead.pk, user=self.sales,
                client_id=self.client_b.id,
            ),
        )
        self.assertFalse(Project.objects.filter(lead=lead).exists())

    def test_lead_client_cross_tenant_rejected(self):
        lead = self.make_lead(client=self.client_b)
        self.make_contract(lead=lead)
        self.assert_validation_key(
            "tenant",
            lambda: convert_lead_to_project(lead_id=lead.pk, user=self.sales),
        )
        self.assertFalse(Project.objects.filter(lead=lead).exists())

    def test_explicit_contract_must_belong_to_lead(self):
        lead = self.make_lead()
        other_lead = self.make_lead(tenant=self.tenant_b)
        other_contract = self.make_contract(lead=other_lead)
        self.assert_validation_key(
            "contract",
            lambda: convert_lead_to_project(
                lead_id=lead.pk, user=self.sales,
                contract_id=other_contract.id,
            ),
        )
        self.assertFalse(Project.objects.filter(lead=lead).exists())

    def test_cross_tenant_contract_rejected(self):
        lead = self.make_lead()
        self.make_contract(lead=lead, tenant=self.tenant_b)
        self.assert_validation_key(
            "tenant",
            lambda: convert_lead_to_project(lead_id=lead.pk, user=self.sales),
        )
        self.assertFalse(Project.objects.filter(lead=lead).exists())

    def test_cross_tenant_proposal_rejected(self):
        lead = self.make_lead()
        self.make_contract(lead=lead, proposal_tenant=self.tenant_b)
        self.assert_validation_key(
            "tenant",
            lambda: convert_lead_to_project(lead_id=lead.pk, user=self.sales),
        )
        self.assertFalse(Project.objects.filter(lead=lead).exists())

    def test_multiple_contracts_ambiguous_and_explicit_selection(self):
        lead = self.make_lead()
        contract1 = self.make_contract(lead=lead)
        contract2 = self.make_contract(lead=lead)
        self.assert_validation_key(
            "contract",
            lambda: convert_lead_to_project(lead_id=lead.pk, user=self.sales),
        )
        self.assertFalse(Project.objects.filter(lead=lead).exists())

        project, created = convert_lead_to_project(
            lead_id=lead.pk, user=self.sales, contract_id=contract2.id,
        )
        self.assertTrue(created)
        self.assertEqual(project.contract_id, contract2.id)
        contract1.refresh_from_db()
        self.assertTrue(Contract.objects.filter(pk=contract1.pk).exists())

    def test_contract_already_linked_to_other_project_conflict(self):
        lead = self.make_lead(code=f"HND-A-LD-OTHER{self._next()}")
        contract = self.make_contract(lead=lead)
        Project.objects.create(
            tenant=self.tenant_a,
            code=f"EXISTING-{self._next()}",
            name="Existing Project",
            client=self.client_a,
            contract=contract,
            created_by=self.sales,
        )
        self.assert_conflict_key(
            "contract",
            lambda: convert_lead_to_project(lead_id=lead.pk, user=self.sales),
        )
        self.assertFalse(Project.objects.filter(lead=lead).exists())

    def test_code_collision_conflict_does_not_regenerate(self):
        code = f"HND-A-LD-COLLIDE{self._next()}"
        lead = self.make_lead(code=code)
        self.make_contract(lead=lead)
        Project.objects.create(
            tenant=self.tenant_a,
            code=code,
            name="Existing Code Owner",
            client=self.client_a,
            created_by=self.sales,
        )
        self.assert_conflict_key(
            "code",
            lambda: convert_lead_to_project(lead_id=lead.pk, user=self.sales),
        )
        lead.refresh_from_db()
        self.assertEqual(lead.code, code)
        self.assertEqual(Project.objects.filter(lead=lead).count(), 0)
        self.assertEqual(
            Project.objects.filter(tenant=self.tenant_a, code=code).count(),
            1,
        )

    def test_replay_idempotent_without_revalidation(self):
        lead = self.make_lead()
        contract = self.make_contract(lead=lead)
        project, created = convert_lead_to_project(
            lead_id=lead.pk, user=self.sales,
        )
        self.assertTrue(created)
        audit_count = AuditLog.objects.filter(model_name="Project").count()

        same_project, created_again = convert_lead_to_project(
            lead_id=lead.pk, user=self.sales,
        )
        self.assertFalse(created_again)
        self.assertEqual(same_project.pk, project.pk)
        self.assertEqual(Project.objects.filter(lead=lead).count(), 1)
        self.assertEqual(
            AuditLog.objects.filter(model_name="Project").count(), audit_count,
        )

        Lead.objects.filter(pk=lead.pk).update(status="lost")
        Contract.objects.filter(pk=contract.pk).update(
            status=Contract.Status.CLOSED,
        )
        replay_project, created_third = convert_lead_to_project(
            lead_id=lead.pk, user=self.sales,
        )
        self.assertFalse(created_third)
        self.assertEqual(replay_project.pk, project.pk)
        project.refresh_from_db()
        self.assertEqual(project.contract_id, contract.id)

    def test_replay_conflict_on_different_contract_or_client(self):
        lead = self.make_lead(client=self.client_a)
        contract1 = self.make_contract(lead=lead)
        contract2 = self.make_contract(lead=lead)
        project, created = convert_lead_to_project(
            lead_id=lead.pk, user=self.sales, contract_id=contract1.id,
        )
        self.assertTrue(created)

        self.assert_conflict_key(
            "contract",
            lambda: convert_lead_to_project(
                lead_id=lead.pk, user=self.sales,
                contract_id=contract2.id,
            ),
        )
        self.assert_conflict_key(
            "client",
            lambda: convert_lead_to_project(
                lead_id=lead.pk, user=self.sales,
                client_id=self.client_a2.id,
            ),
        )
        same, created_again = convert_lead_to_project(
            lead_id=lead.pk, user=self.sales,
            contract_id=contract1.id, client_id=self.client_a.id,
        )
        self.assertFalse(created_again)
        self.assertEqual(same.pk, project.pk)

    def test_service_permission_denied_without_can_create(self):
        lead = self.make_lead()
        self.make_contract(lead=lead)
        with self.assertRaises(PermissionDenied):
            convert_lead_to_project(lead_id=lead.pk, user=self.accountant)
        with self.assertRaises(PermissionDenied):
            convert_lead_to_project(lead_id=lead.pk, user=self.client_user)
        with self.assertRaises(PermissionDenied):
            convert_lead_to_project(lead_id=lead.pk, user=self.sales_b)
        self.assertFalse(Project.objects.filter(lead=lead).exists())

    def test_name_override_and_blank_name_fallback(self):
        lead = self.make_lead(title="Original Lead Title")
        self.make_contract(lead=lead)
        project, created = convert_lead_to_project(
            lead_id=lead.pk, user=self.sales, name="  Custom Name  ",
        )
        self.assertTrue(created)
        self.assertEqual(project.name, "Custom Name")

        lead2 = self.make_lead(title="Fallback Title")
        self.make_contract(lead=lead2)
        project2, created2 = convert_lead_to_project(
            lead_id=lead2.pk, user=self.sales, name="   ",
        )
        self.assertTrue(created2)
        self.assertEqual(project2.name, "Fallback Title")

    def test_project_clean_rejects_inconsistent_contract_or_missing_lead(self):
        lead1 = self.make_lead(code=f"HND-A-LD-ONE{self._next()}")
        contract1 = self.make_contract(lead=lead1)
        lead2 = self.make_lead(code=f"HND-A-LD-TWO{self._next()}")

        mismatched = Project(
            tenant=self.tenant_a,
            code=f"CLEAN-{self._next()}",
            name="Mismatch",
            client=self.client_a,
            lead=lead2,
            contract=contract1,
            created_by=self.sales,
        )
        with self.assertRaises(DjangoValidationError) as ctx:
            mismatched.full_clean()
        self.assertIn("contract", ctx.exception.message_dict)

        without_lead = Project(
            tenant=self.tenant_a,
            code=f"CLEAN-{self._next()}",
            name="No Lead",
            client=self.client_a,
            lead=None,
            contract=contract1,
            created_by=self.sales,
        )
        with self.assertRaises(DjangoValidationError) as ctx2:
            without_lead.full_clean()
        self.assertIn("lead", ctx2.exception.message_dict)

        wrong_code = Project(
            tenant=self.tenant_a,
            code="HND-A-LD-WRONGCODE",
            name="Wrong Code",
            client=self.client_a,
            lead=lead1,
            contract=contract1,
            created_by=self.sales,
        )
        with self.assertRaises(DjangoValidationError) as ctx3:
            wrong_code.full_clean()
        self.assertIn("code", ctx3.exception.message_dict)


class HandoverAPITests(BaseHandoverTest):
    def test_api_convert_201_then_replay_200_and_lead_reference_code(self):
        lead = self.make_lead(
            code="HND-A-LD-API12345", status="qualified",
            contract_number="LEGACY-IGNORED", notes="Lead notes",
        )
        contract = self.make_contract(
            lead=lead, contract_number="CN-HND-2027-9001",
        )
        client = self.api(self.sales)

        first = client.post(self.convert_url(lead), {}, format="json")
        self.assertEqual(first.status_code, 201)
        data = first.json()
        self.assertTrue(data["created"])
        self.assertEqual(data["project"]["code"], "HND-A-LD-API12345")
        self.assertEqual(data["project"]["status"], Project.Status.DRAFT)
        self.assertEqual(data["project"]["lead"], lead.id)
        self.assertEqual(data["project"]["contract"], contract.id)
        self.assertEqual(data["project"]["contract_number"], "CN-HND-2027-9001")
        self.assertEqual(data["project"]["contract_status"], "active")
        self.assertEqual(data["project"]["client"], self.client_a.id)
        self.assertEqual(data["lead"]["code"], "HND-A-LD-API12345")
        self.assertEqual(
            data["lead"]["reference_code"], "HND-A-LD-API12345",
        )
        self.assertEqual(data["lead"]["status"], "qualified")
        self.assertEqual(data["contract"]["id"], contract.id)
        self.assertEqual(
            data["contract"]["contract_number"], "CN-HND-2027-9001",
        )
        self.assertEqual(data["contract"]["status"], "active")

        second = client.post(self.convert_url(lead), {}, format="json")
        self.assertEqual(second.status_code, 200)
        self.assertFalse(second.json()["created"])
        self.assertEqual(second.json()["project"]["id"], data["project"]["id"])
        self.assertEqual(Project.objects.filter(lead=lead).count(), 1)

        lead_detail = client.get(f"/api/crm/leads/{lead.pk}/")
        self.assertEqual(lead_detail.status_code, 200)
        self.assertEqual(
            lead_detail.json()["reference_code"], "HND-A-LD-API12345",
        )
        contract.refresh_from_db()
        self.assertEqual(contract.contract_number, "CN-HND-2027-9001")

    def test_api_replay_conflict_409_on_different_contract_or_client(self):
        lead = self.make_lead(client=self.client_a)
        contract1 = self.make_contract(lead=lead)
        contract2 = self.make_contract(lead=lead)
        client = self.api(self.sales)
        first = client.post(
            self.convert_url(lead), {"contract_id": contract1.id}, format="json",
        )
        self.assertEqual(first.status_code, 201)

        diff_contract = client.post(
            self.convert_url(lead), {"contract_id": contract2.id}, format="json",
        )
        self.assertEqual(diff_contract.status_code, 409)
        self.assertIn("contract", diff_contract.json())

        diff_client = client.post(
            self.convert_url(lead), {"client_id": self.client_a2.id},
            format="json",
        )
        self.assertEqual(diff_client.status_code, 409)
        self.assertIn("client", diff_client.json())

    def test_api_accepts_aliases_and_ignores_forbidden_fields(self):
        lead = self.make_lead(client=None)
        contract = self.make_contract(
            lead=lead, contract_number="CN-HND-2027-9002",
        )
        client = self.api(self.sales)
        r = client.post(
            self.convert_url(lead),
            {
                "client": self.client_a.id,
                "contract": contract.id,
                "name": "Body Name",
                "code": "HACK-CODE",
                "contract_number": "FAKE-NUMBER",
                "status": "approved",
                "tenant": self.tenant_b.id,
            },
            format="json",
        )
        self.assertEqual(r.status_code, 201)
        data = r.json()
        self.assertEqual(data["project"]["code"], lead.code)
        self.assertEqual(data["project"]["name"], "Body Name")
        self.assertEqual(data["project"]["contract_number"], "CN-HND-2027-9002")
        self.assertEqual(data["project"]["status"], Project.Status.DRAFT)
        self.assertEqual(data["project"]["client"], self.client_a.id)

    def test_api_alias_disagreement_returns_400(self):
        lead = self.make_lead()
        contract = self.make_contract(lead=lead)
        client = self.api(self.sales)
        r = client.post(
            self.convert_url(lead),
            {"contract": contract.id, "contract_id": contract.id + 999},
            format="json",
        )
        self.assertEqual(r.status_code, 400)
        self.assertIn("contract_id", r.json())

    def test_api_permission_matrix_denied(self):
        lead = self.make_lead()
        self.make_contract(lead=lead)
        url = self.convert_url(lead)

        anon = APIClient().post(url, {}, format="json")
        self.assertIn(anon.status_code, (401, 403))

        for user in (self.accountant, self.client_user, self.no_tenant):
            with self.subTest(user=user.username):
                r = self.api(user).post(url, {}, format="json")
                self.assertEqual(r.status_code, 403)
        self.assertFalse(Project.objects.filter(lead=lead).exists())

        # Non-convert Lead actions still follow the existing permission path.
        self.assertEqual(
            self.api(self.accountant).get("/api/crm/leads/").status_code,
            200,
        )

    def test_api_cross_tenant_404_and_superuser_allowed(self):
        lead = self.make_lead(code="HND-A-LD-SUPER001")
        contract = self.make_contract(lead=lead)

        cross = self.api(self.sales_b).post(
            self.convert_url(lead), {}, format="json",
        )
        self.assertEqual(cross.status_code, 404)
        self.assertFalse(Project.objects.filter(lead=lead).exists())

        r = self.api(self.superuser).post(
            self.convert_url(lead), {}, format="json",
        )
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["project"]["code"], lead.code)
        self.assertEqual(r.json()["project"]["contract"], contract.id)

    def test_api_validation_400_matrix(self):
        client = self.api(self.sales)

        lost = self.make_lead(status="lost")
        self.make_contract(lead=lost)
        r = client.post(self.convert_url(lost), {}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("lead_status", r.json())

        no_contract = self.make_lead()
        r = client.post(self.convert_url(no_contract), {}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("contract", r.json())

        draft = self.make_lead()
        self.make_contract(lead=draft, status=Contract.Status.DRAFT)
        r = client.post(self.convert_url(draft), {}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("contract_status", r.json())

        no_number = self.make_lead()
        contract = self.make_contract(
            lead=no_number, contract_number=f"TMP-API-{self._next()}",
        )
        Contract.objects.filter(pk=contract.pk).update(contract_number=" ")
        r = client.post(self.convert_url(no_number), {}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("contract_number", r.json())

        no_client = self.make_lead(client=None)
        self.make_contract(lead=no_client)
        r = client.post(self.convert_url(no_client), {}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("client", r.json())

        self.assertEqual(Project.objects.count(), 0)

    def test_api_tenant_and_code_conflict_mapping(self):
        client = self.api(self.sales)

        mismatch = self.make_lead(code="HND-A-LD-TENANT1")
        self.make_contract(lead=mismatch, tenant=self.tenant_b)
        r = client.post(self.convert_url(mismatch), {}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("tenant", r.json())

        collision = self.make_lead(code="HND-A-LD-DUPE001")
        self.make_contract(lead=collision)
        Project.objects.create(
            tenant=self.tenant_a,
            code=collision.code,
            name="Existing",
            client=self.client_a,
            created_by=self.sales,
        )
        r = client.post(self.convert_url(collision), {}, format="json")
        self.assertEqual(r.status_code, 409)
        self.assertIn("code", r.json())
        self.assertFalse(Project.objects.filter(lead=collision).exists())

    def test_api_project_detail_exposes_contract_fields(self):
        lead = self.make_lead(code="HND-A-LD-PROJ001")
        contract = self.make_contract(
            lead=lead, contract_number="CN-HND-2027-9003",
        )
        client = self.api(self.sales)
        created = client.post(self.convert_url(lead), {}, format="json")
        self.assertEqual(created.status_code, 201)

        detail = client.get(f"/api/projects/{lead.code}/")
        self.assertEqual(detail.status_code, 200)
        data = detail.json()
        self.assertEqual(data["contract"], contract.id)
        self.assertEqual(data["contract_number"], "CN-HND-2027-9003")
        self.assertEqual(data["contract_status"], "active")
        self.assertEqual(data["lead"], lead.id)

        plain = Project.objects.create(
            tenant=self.tenant_a,
            code="HND-A-PLAIN001",
            name="No Contract",
            client=self.client_a,
            created_by=self.sales,
        )
        plain_detail = client.get(f"/api/projects/{plain.code}/")
        self.assertEqual(plain_detail.status_code, 200)
        plain_data = plain_detail.json()
        self.assertIsNone(plain_data["contract"])
        self.assertIsNone(plain_data["contract_number"])
        self.assertIsNone(plain_data["contract_status"])
