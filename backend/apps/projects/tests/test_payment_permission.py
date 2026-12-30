"""R0-07: payment authorization must be fail-closed.

Only superusers or roles with an explicit ``can_view_all_money=True`` flag may
read project payments. A user with no role (``role=None``) must be denied.
"""
from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient, APIRequestFactory, force_authenticate

from apps.projects.models import Payment, Project
from apps.projects.views import ProjectViewSet
from core.models import Client, Role, Tenant, User


class PaymentPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant_a = Tenant.objects.create(code="PAY-A", name="Tenant A")
        cls.tenant_b = Tenant.objects.create(code="PAY-B", name="Tenant B")

        # Tenants are auto-seeded with the standard role catalog on creation.
        cls.role_money = Role.objects.get(tenant=cls.tenant_a, code="accountant")
        cls.role_money.can_view_all_money = True
        cls.role_money.save(update_fields=["can_view_all_money"])
        cls.role_planner = Role.objects.get(tenant=cls.tenant_a, code="planner")
        cls.role_planner.can_view_all_money = False
        cls.role_planner.save(update_fields=["can_view_all_money"])
        cls.role_other_a = Role.objects.get(tenant=cls.tenant_a, code="other")
        cls.role_other_a.can_view_all_money = False
        cls.role_other_a.save(update_fields=["can_view_all_money"])
        cls.role_money_b = Role.objects.get(tenant=cls.tenant_b, code="accountant")
        cls.role_money_b.can_view_all_money = True
        cls.role_money_b.save(update_fields=["can_view_all_money"])

        cls.superuser = User.objects.create_user(
            username="pay-root", email="pay-root@test.local", password="x",
            tenant=cls.tenant_a, is_superuser=True, is_staff=True,
        )
        cls.accountant = User.objects.create_user(
            username="pay-acc", email="pay-acc@test.local", password="x",
            tenant=cls.tenant_a, role=cls.role_money,
        )
        cls.planner = User.objects.create_user(
            username="pay-planner", email="pay-planner@test.local", password="x",
            tenant=cls.tenant_a, role=cls.role_planner,
        )
        # Internal role code (passes IsInternalUser) without the money flag.
        cls.other = User.objects.create_user(
            username="pay-other", email="pay-other@test.local", password="x",
            tenant=cls.tenant_a, role=cls.role_other_a,
        )
        cls.role_less = User.objects.create_user(
            username="pay-norole", email="pay-norole@test.local", password="x",
            tenant=cls.tenant_a, role=None,
        )
        cls.tenant_b_accountant = User.objects.create_user(
            username="pay-acc-b", email="pay-acc-b@test.local", password="x",
            tenant=cls.tenant_b, role=cls.role_money_b,
        )

        cls.client_a = Client.objects.create(
            tenant=cls.tenant_a, email="pay-client-a@test.local",
            full_name="Client A", company_name="Co A",
        )
        cls.project = Project.objects.create(
            tenant=cls.tenant_a, code="PAY-001", name="Payment Project",
            client=cls.client_a, created_by=cls.planner,
        )
        cls.payment = Payment.objects.create(
            project=cls.project, amount=Decimal("1234567"), currency="IRR",
            invoice_no="INV-SECRET-1", status=Payment.Status.PENDING,
        )

    def api(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def url(self, project=None):
        project = project or self.project
        return f"/api/projects/{project.code}/payments/"

    # ---------------------------------------------------------------- allowed
    def test_superuser_can_view_payments(self):
        res = self.api(self.superuser).get(self.url())
        self.assertEqual(res.status_code, 200, res.content[:300])
        data = res.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["invoice_no"], "INV-SECRET-1")

    def test_accountant_with_flag_can_view_payments(self):
        res = self.api(self.accountant).get(self.url())
        self.assertEqual(res.status_code, 200, res.content[:300])
        data = res.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(Decimal(str(data[0]["amount"])), Decimal("1234567"))

    # ---------------------------------------------------------------- denied
    def test_internal_role_without_flag_is_forbidden(self):
        for user in (self.other, self.planner):
            with self.subTest(user=user.email):
                res = self.api(user).get(self.url())
                self.assertEqual(res.status_code, 403, res.content[:300])
                self.assertNotIn("INV-SECRET-1", res.content.decode())
                self.assertNotIn("1234567", res.content.decode())

    def test_role_none_user_denied_via_api(self):
        res = self.api(self.role_less).get(self.url())
        self.assertEqual(res.status_code, 403, res.content[:300])
        self.assertNotIn("INV-SECRET-1", res.content.decode())

    def test_role_none_user_denied_by_payments_action_directly(self):
        """Guards the view condition itself, bypassing IsInternalUser masking."""
        factory = APIRequestFactory()
        raw = factory.get(self.url())
        force_authenticate(raw, user=self.role_less)

        view = ProjectViewSet()
        view.action_map = {"get": "payments"}
        view.request = view.initialize_request(raw)
        view.kwargs = {"code": self.project.code}
        view.action = "payments"
        view.get_object = lambda: self.project  # isolate the authorization check

        res = view.payments(view.request, code=self.project.code)
        self.assertEqual(res.status_code, 403)
        self.assertNotIn("INV-SECRET-1", str(res.data))

    def test_custom_role_without_money_flag_denied_directly(self):
        """A non-None role without the flag must also be denied."""
        factory = APIRequestFactory()
        raw = factory.get(self.url())
        force_authenticate(raw, user=self.other)

        view = ProjectViewSet()
        view.action_map = {"get": "payments"}
        view.request = view.initialize_request(raw)
        view.kwargs = {"code": self.project.code}
        view.action = "payments"
        view.get_object = lambda: self.project

        res = view.payments(view.request, code=self.project.code)
        self.assertEqual(res.status_code, 403)

    def test_cross_tenant_accountant_cannot_view_payments(self):
        res = self.api(self.tenant_b_accountant).get(self.url())
        self.assertEqual(res.status_code, 404, res.content[:300])
        self.assertNotIn("INV-SECRET-1", res.content.decode())
        self.assertNotIn("1234567", res.content.decode())
