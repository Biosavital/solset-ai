"""DEV-05: InquirySite -> canonical Site materialization tests."""
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.crm.models import InquirySite, Lead, PublicInquiry
from apps.projects.models import Site
from core.models import Role, Tenant, User


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class InquirySiteMaterializationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(code="MI1", name="Materialize Tenant")
        role = Role.objects.create(
            tenant=cls.tenant, code="inquiry_converter", name="Converter",
            can_view_all_projects=True, can_create_project=True,
            can_edit_project=True,
        )
        cls.sales = User.objects.create_user(
            username="mat-sales", email="mat-sales@test.local", password="x",
            tenant=cls.tenant, role=role,
        )

    def api(self, user=None):
        client = APIClient()
        if user is not None:
            client.force_authenticate(user=user)
        return client

    def make_inquiry(self, **overrides):
        data = {
            "tenant": self.tenant,
            "full_name": "Sara Ahmadi",
            "email": "sara@example.com",
            "phone": "09121112233",
            "company": "Solar Co",
            "title": "Detailed multi-site request",
            "description": "Request description",
            "intake_mode": PublicInquiry.IntakeMode.DETAILED,
            "capacity_per_unit_kw": Decimal("10.00"),
            "unit_count": 5,
            "total_capacity_kw": Decimal("50.00"),
            "site_count": 2,
            "province": "Tehran",
            "city": "Tehran",
            "province_distribution": {"Tehran": 5},
            "installation_type": "ground",
            "contract_type": "epc",
            "financing_type": "self",
            "consent_given": True,
            "consent_version": "v1.0",
            "consent_at": timezone.now(),
        }
        data.update(overrides)
        return PublicInquiry.objects.create(**data)

    def add_sites(self, inquiry):
        site_a = InquirySite.objects.create(
            inquiry=inquiry,
            name="Site A",
            province="Tehran",
            city="Tehran",
            address="Address A",
            latitude=Decimal("35.689200"),
            longitude=Decimal("51.389000"),
            unit_count=2,
            capacity_per_unit_kw=Decimal("10.00"),
            installation_type="roof",
        )
        site_b = InquirySite.objects.create(
            inquiry=inquiry,
            name="Site B",
            province="Fars",
            city="Shiraz",
            address="Address B",
            unit_count=3,
            capacity_per_unit_kw=Decimal("10.00"),
            installation_type="",
        )
        return site_a, site_b

    def test_detailed_inquiry_conversion_materializes_sites(self):
        inquiry = self.make_inquiry()
        source_a, source_b = self.add_sites(inquiry)
        r = self.api(self.sales).post(
            f"/api/crm/inquiries/{inquiry.id}/convert/", {}, format="json",
        )
        self.assertEqual(r.status_code, 201, r.content)
        body = r.json()
        self.assertTrue(body["created"])
        self.assertEqual(body["sites_created"], 2)

        inquiry.refresh_from_db()
        self.assertEqual(inquiry.status, PublicInquiry.Status.CONVERTED)
        self.assertIsNotNone(inquiry.converted_lead_id)
        canonical = Site.objects.filter(lead_id=body["lead"]["id"]).order_by("id")
        self.assertEqual(canonical.count(), 2)
        by_source = {site.source_inquiry_site_id: site for site in canonical}
        self.assertEqual(set(by_source), {source_a.id, source_b.id})

        copied_a = by_source[source_a.id]
        self.assertEqual(copied_a.tenant_id, self.tenant.id)
        self.assertEqual(copied_a.name, "Site A")
        self.assertEqual(copied_a.province, "Tehran")
        self.assertEqual(copied_a.city, "Tehran")
        self.assertEqual(copied_a.address, "Address A")
        self.assertEqual(copied_a.latitude, Decimal("35.689200"))
        self.assertEqual(copied_a.longitude, Decimal("51.389000"))
        self.assertEqual(copied_a.unit_count, 2)
        self.assertEqual(copied_a.total_capacity_kw, Decimal("20.00"))
        self.assertEqual(copied_a.installation_type, "roof")
        self.assertEqual(copied_a.status, Site.Status.PLANNED)
        self.assertEqual(copied_a.created_by_id, self.sales.id)
        self.assertIsNone(copied_a.program_id)

        copied_b = by_source[source_b.id]
        self.assertEqual(copied_b.unit_count, 3)
        self.assertEqual(copied_b.total_capacity_kw, Decimal("30.00"))
        self.assertEqual(copied_b.installation_type, "ground")
        self.assertIsNone(copied_b.latitude)
        self.assertIsNone(copied_b.longitude)
        # InquirySite stays intact as intake history.
        self.assertEqual(InquirySite.objects.filter(inquiry=inquiry).count(), 2)

        # Repeated conversion is idempotent: no extra sites or leads.
        r = self.api(self.sales).post(
            f"/api/crm/inquiries/{inquiry.id}/convert/", {}, format="json",
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.assertFalse(r.json()["created"])
        self.assertEqual(r.json()["sites_created"], 0)
        self.assertEqual(Site.objects.filter(lead_id=body["lead"]["id"]).count(), 2)
        self.assertEqual(Lead.objects.filter(tenant=self.tenant).count(), 1)

    def test_aggregate_inquiry_conversion_does_not_materialize_sites(self):
        inquiry = self.make_inquiry(
            intake_mode=PublicInquiry.IntakeMode.AGGREGATE,
            site_count=31,
            unit_count=500,
            capacity_per_unit_kw=Decimal("5.00"),
            total_capacity_kw=Decimal("2500.00"),
        )
        r = self.api(self.sales).post(
            f"/api/crm/inquiries/{inquiry.id}/convert/", {}, format="json",
        )
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["sites_created"], 0)
        self.assertEqual(Site.objects.filter(tenant=self.tenant).count(), 0)
        self.assertEqual(Lead.objects.filter(tenant=self.tenant).count(), 1)

    def test_materialization_failure_rolls_back_conversion_transaction(self):
        inquiry = self.make_inquiry()
        self.add_sites(inquiry)
        client = self.api(self.sales)
        client.raise_request_exception = False
        with patch(
            "apps.crm.views.materialize_inquiry_sites",
            side_effect=RuntimeError("boom"),
        ):
            r = client.post(
                f"/api/crm/inquiries/{inquiry.id}/convert/", {}, format="json",
            )
        self.assertEqual(r.status_code, 500)

        inquiry.refresh_from_db()
        self.assertEqual(inquiry.status, PublicInquiry.Status.NEW)
        self.assertIsNone(inquiry.converted_lead_id)
        self.assertIsNone(inquiry.converted_by_id)
        self.assertEqual(Lead.objects.filter(tenant=self.tenant).count(), 0)
        self.assertEqual(Site.objects.filter(tenant=self.tenant).count(), 0)
