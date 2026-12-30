"""DEV-04: Public inquiry intake endpoint tests."""
from decimal import Decimal

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.crm.models import PublicInquiry, InquirySite, Lead
from core.models import AuditLog, Tenant


def valid_aggregate_payload(**overrides):
    data = {
        "full_name": "Ali Rezaei",
        "email": "ali@example.com",
        "phone": "09123456789",
        "company": "Sun Co",
        "title": "500 rooftop units",
        "description": "Distributed rooftop project",
        "intake_mode": "aggregate",
        "capacity_per_unit_kw": "5.00",
        "unit_count": 500,
        "total_capacity_kw": "2500.00",
        "site_count": 31,
        "province": "تهران",
        "city": "تهران",
        "installation_type": "ground",
        "contract_type": "epc",
        "financing_type": "self",
        "consent_given": True,
    }
    data.update(overrides)
    return data


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    PUBLIC_INQUIRY_TENANT_CODE="T1",
    PUBLIC_INQUIRY_CONSENT_VERSION="v1.0",
    PUBLIC_INQUIRY_PRIVACY_URL="https://example.test/privacy",
    PUBLIC_INQUIRY_THROTTLE_COUNT=100,
    PUBLIC_INQUIRY_THROTTLE_WINDOW_SECONDS=3600,
    PUBLIC_INQUIRY_TRUST_XFF=False,
)
class PublicInquirySubmitTests(TestCase):
    def setUp(self):
        cache.clear()
        self.tenant = Tenant.objects.create(code="T1", name="Tenant One")

    def tearDown(self):
        cache.clear()

    def post(self, data=None, ip="10.0.0.1", **extra):
        client = APIClient()
        return client.post(
            "/api/public/inquiries/",
            data if data is not None else valid_aggregate_payload(),
            format="json",
            REMOTE_ADDR=ip,
            **extra,
        )

    def test_aggregate_submission_creates_inquiry_and_no_lead(self):
        r = self.post()
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["status"], "new")
        self.assertRegex(r.json()["reference"], r"^INQ-[0-9A-F]{8}$")
        self.assertNotIn("email", r.json())

        self.assertEqual(PublicInquiry.objects.count(), 1)
        inquiry = PublicInquiry.objects.get()
        self.assertEqual(inquiry.reference, r.json()["reference"])
        self.assertEqual(inquiry.tenant_id, self.tenant.id)
        self.assertEqual(inquiry.intake_mode, PublicInquiry.IntakeMode.AGGREGATE)
        self.assertEqual(inquiry.status, PublicInquiry.Status.NEW)
        self.assertEqual(inquiry.source, PublicInquiry.Source.PUBLIC_FORM)
        self.assertEqual(inquiry.total_capacity_kw, Decimal("2500.00"))
        self.assertEqual(inquiry.unit_count, 500)
        self.assertTrue(inquiry.consent_given)
        self.assertEqual(inquiry.consent_version, "v1.0")
        self.assertEqual(inquiry.consent_policy_url, "https://example.test/privacy")
        self.assertIsNotNone(inquiry.consent_at)
        self.assertEqual(inquiry.sites.count(), 0)
        self.assertEqual(Lead.objects.count(), 0)

        # Public endpoint exposes no list/GET surface.
        self.assertEqual(APIClient().get("/api/public/inquiries/").status_code, 405)

    def test_detailed_submission_creates_sites_and_computes_totals(self):
        payload = valid_aggregate_payload(
            intake_mode="detailed",
            installation_type="ground",
        )
        for key in (
            "capacity_per_unit_kw", "unit_count", "total_capacity_kw",
            "site_count", "province", "city",
        ):
            payload.pop(key, None)
        payload["sites"] = [
            {
                "name": "Site A",
                "province": "تهران",
                "city": "تهران",
                "unit_count": 2,
                "capacity_per_unit_kw": "10.00",
            },
            {
                "name": "Site B",
                "province": "اصفهان",
                "city": "کاشان",
                "unit_count": 3,
                "capacity_per_unit_kw": "20.00",
                "installation_type": "roof",
            },
        ]

        r = self.post(payload)
        self.assertEqual(r.status_code, 201, r.content)
        inquiry = PublicInquiry.objects.get()
        self.assertEqual(inquiry.intake_mode, PublicInquiry.IntakeMode.DETAILED)
        self.assertEqual(inquiry.unit_count, 5)
        self.assertEqual(inquiry.total_capacity_kw, Decimal("80.00"))
        self.assertEqual(inquiry.site_count, 2)
        self.assertIsNone(inquiry.capacity_per_unit_kw)
        self.assertEqual(inquiry.province, "")
        self.assertEqual(inquiry.city, "")
        self.assertEqual(
            inquiry.province_distribution, {"تهران": 2, "اصفهان": 3}
        )
        self.assertEqual(inquiry.sites.count(), 2)
        sites = list(inquiry.sites.order_by("id"))
        self.assertEqual(sites[0].installation_type, "ground")
        self.assertEqual(sites[1].installation_type, "roof")
        self.assertEqual(sites[0].total_capacity_kw, Decimal("20.00"))
        self.assertEqual(sites[1].total_capacity_kw, Decimal("60.00"))
        self.assertEqual(
            InquirySite.objects.filter(inquiry=inquiry).count(), 2
        )

    def test_missing_or_false_consent_rejected(self):
        payload = valid_aggregate_payload()
        payload.pop("consent_given")
        r = self.post(payload)
        self.assertEqual(r.status_code, 400)
        self.assertIn("consent_given", r.json())

        r = self.post(valid_aggregate_payload(consent_given=False))
        self.assertEqual(r.status_code, 400)
        self.assertIn("consent_given", r.json())
        self.assertEqual(PublicInquiry.objects.count(), 0)

    def test_missing_required_contact_and_request_fields_rejected(self):
        for field in ("full_name", "email", "phone", "title"):
            with self.subTest(field=field):
                payload = valid_aggregate_payload()
                payload.pop(field)
                r = self.post(payload)
                self.assertEqual(r.status_code, 400)
                self.assertIn(field, r.json())
        self.assertEqual(PublicInquiry.objects.count(), 0)

    def test_aggregate_capacity_arithmetic_mismatch_rejected(self):
        r = self.post(valid_aggregate_payload(total_capacity_kw="2501.00"))
        self.assertEqual(r.status_code, 400)
        self.assertIn("total_capacity_kw", r.json())

        r = self.post(valid_aggregate_payload(capacity_per_unit_kw="0.00"))
        self.assertEqual(r.status_code, 400)
        self.assertIn("capacity_per_unit_kw", r.json())
        self.assertEqual(PublicInquiry.objects.count(), 0)

    def test_distribution_validation(self):
        valid = valid_aggregate_payload(
            site_count=3,
            province_distribution={"تهران": 400, "اصفهان": 100},
        )
        r = self.post(valid)
        self.assertEqual(r.status_code, 201, r.content)

        bad_sum = valid_aggregate_payload(
            site_count=3,
            province_distribution={"تهران": 400, "اصفهان": 99},
        )
        r = self.post(bad_sum)
        self.assertEqual(r.status_code, 400)
        self.assertIn("province_distribution", r.json())

        bad_sites = valid_aggregate_payload(
            site_count=1,
            province_distribution={"تهران": 250, "اصفهان": 250},
        )
        r = self.post(bad_sites)
        self.assertEqual(r.status_code, 400)
        self.assertIn("site_count", r.json())
        self.assertEqual(PublicInquiry.objects.count(), 1)

    def test_mode_shape_and_site_limit_rejected(self):
        aggregate_with_sites = valid_aggregate_payload(
            sites=[{
                "province": "تهران", "city": "تهران",
                "unit_count": 1, "capacity_per_unit_kw": "5.00",
            }]
        )
        r = self.post(aggregate_with_sites)
        self.assertEqual(r.status_code, 400)
        self.assertIn("sites", r.json())

        detailed_empty = valid_aggregate_payload(intake_mode="detailed")
        for key in (
            "capacity_per_unit_kw", "unit_count",
            "total_capacity_kw", "site_count",
        ):
            detailed_empty.pop(key, None)
        detailed_empty["sites"] = []
        r = self.post(detailed_empty)
        self.assertEqual(r.status_code, 400)
        self.assertIn("sites", r.json())

        detailed_huge = valid_aggregate_payload(intake_mode="detailed")
        for key in (
            "capacity_per_unit_kw", "unit_count",
            "total_capacity_kw", "site_count",
        ):
            detailed_huge.pop(key, None)
        detailed_huge["sites"] = [
            {
                "province": "تهران", "city": "تهران",
                "unit_count": 1, "capacity_per_unit_kw": "5.00",
            }
            for _ in range(101)
        ]
        r = self.post(detailed_huge)
        self.assertEqual(r.status_code, 400)
        self.assertIn("sites", r.json())
        self.assertEqual(PublicInquiry.objects.count(), 0)

    def test_consent_snapshot_ignores_client_values(self):
        payload = valid_aggregate_payload(
            consent_version="evil",
            consent_at="2000-01-01T00:00:00Z",
            consent_policy_url="https://evil.test",
        )
        r = self.post(payload)
        self.assertEqual(r.status_code, 201, r.content)
        inquiry = PublicInquiry.objects.get()
        self.assertEqual(inquiry.consent_version, "v1.0")
        self.assertEqual(inquiry.consent_policy_url, "https://example.test/privacy")
        self.assertGreater(inquiry.consent_at.year, 2000)

    def test_unset_tenant_code_returns_503(self):
        with override_settings(PUBLIC_INQUIRY_TENANT_CODE=""):
            r = self.post()
        self.assertEqual(r.status_code, 503)
        self.assertEqual(PublicInquiry.objects.count(), 0)

    def test_unknown_tenant_code_returns_503(self):
        with override_settings(PUBLIC_INQUIRY_TENANT_CODE="NO-SUCH"):
            r = self.post()
        self.assertEqual(r.status_code, 503)
        self.assertEqual(PublicInquiry.objects.count(), 0)

    def test_public_endpoint_ignores_invalid_bearer_token(self):
        r = self.post(HTTP_AUTHORIZATION="Bearer not-a-real-token")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(PublicInquiry.objects.count(), 1)

    def test_submission_writes_audit_log(self):
        r = self.post()
        self.assertEqual(r.status_code, 201, r.content)
        inquiry = PublicInquiry.objects.get()
        log = AuditLog.objects.get(
            model_name="PublicInquiry", object_id=inquiry.id, action="create"
        )
        self.assertEqual(log.object_code, inquiry.reference)
        self.assertEqual(log.tenant_id, self.tenant.id)
        self.assertEqual(log.classification, "confidential")
        self.assertEqual(log.actor_type, "system")


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    PUBLIC_INQUIRY_TENANT_CODE="T9",
    PUBLIC_INQUIRY_CONSENT_VERSION="v1.0",
    PUBLIC_INQUIRY_PRIVACY_URL="https://example.test/privacy",
    PUBLIC_INQUIRY_THROTTLE_COUNT=2,
    PUBLIC_INQUIRY_THROTTLE_WINDOW_SECONDS=3600,
    PUBLIC_INQUIRY_TRUST_XFF=False,
)
class PublicInquiryRateLimitTests(TestCase):
    def setUp(self):
        cache.clear()
        self.tenant = Tenant.objects.create(code="T9", name="Tenant Nine")

    def tearDown(self):
        cache.clear()

    def post(self, ip):
        return APIClient().post(
            "/api/public/inquiries/", valid_aggregate_payload(),
            format="json", REMOTE_ADDR=ip,
        )

    def test_rate_limit_blocks_excess_requests_per_ip(self):
        self.assertEqual(self.post("10.1.1.1").status_code, 201)
        self.assertEqual(self.post("10.1.1.1").status_code, 201)
        r = self.post("10.1.1.1")
        self.assertEqual(r.status_code, 429)
        self.assertEqual(PublicInquiry.objects.count(), 2)

    def test_rate_limit_isolated_per_ip(self):
        self.assertEqual(self.post("10.2.2.1").status_code, 201)
        self.assertEqual(self.post("10.2.2.1").status_code, 201)
        self.assertEqual(self.post("10.2.2.2").status_code, 201)
        self.assertEqual(self.post("10.2.2.1").status_code, 429)
        self.assertEqual(PublicInquiry.objects.count(), 3)
