"""DEV-07a: Engineering model invariants (6 model tests)."""
import atexit
import shutil
import tempfile
from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.crm.models import Lead, PublicInquiry
from apps.engineering.models import (
    EngineeringAssessment,
    EngineeringAttachment,
    EngineeringReportVersion,
)
from core.models import Client, Role, Tenant, User

_TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix="solset-eng-model-test-")
atexit.register(shutil.rmtree, _TEST_MEDIA_ROOT, True)


@override_settings(
    MEDIA_ROOT=_TEST_MEDIA_ROOT,
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class EngineeringModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(code="ENG-M1", name="Engineering Model One")
        cls.other_tenant = Tenant.objects.create(code="ENG-M2", name="Engineering Model Two")

        cls.designer_role = Role.objects.get(tenant=cls.tenant, code="design_engineer")
        cls.cto_role = Role.objects.get(tenant=cls.tenant, code="CTO")
        cls.other_designer_role = Role.objects.get(
            tenant=cls.other_tenant, code="design_engineer",
        )

        cls.designer = User.objects.create_user(
            username="eng-m-designer", email="eng-m-designer@test.local",
            password="x", tenant=cls.tenant, role=cls.designer_role,
        )
        cls.cto = User.objects.create_user(
            username="eng-m-cto", email="eng-m-cto@test.local",
            password="x", tenant=cls.tenant, role=cls.cto_role,
        )
        cls.other_designer = User.objects.create_user(
            username="eng-m-other", email="eng-m-other@test.local",
            password="x", tenant=cls.other_tenant, role=cls.other_designer_role,
        )

        cls.client = Client.objects.create(
            tenant=cls.tenant, full_name="Model Client",
            company_name="Model Co", email="eng-model-client@test.local",
        )
        cls.inquiry = PublicInquiry.objects.create(
            tenant=cls.tenant, full_name="Ali", email="ali@test.local",
            phone="09120000011", title="10kW rooftop", unit_count=2,
            capacity_per_unit_kw=Decimal("5.00"),
            total_capacity_kw=Decimal("10.00"), site_count=1,
            installation_type="roof", contract_type="epc",
            financing_type="self", consent_given=True,
        )
        cls.lead = Lead.objects.create(
            tenant=cls.tenant, title="Model Lead", contact_name="Sara",
            phone="09120000012", owner=cls.designer,
        )
        cls.other_lead = Lead.objects.create(
            tenant=cls.other_tenant, title="Other Lead", contact_name="Reza",
            phone="09120000013", owner=cls.other_designer,
        )

    def make_assessment(self, **overrides):
        data = {
            "tenant": self.tenant,
            "inquiry": self.inquiry,
            "title": "Technical assessment",
            "responsible_engineer": self.designer,
            "assigned_approver": self.cto,
        }
        data.update(overrides)
        return EngineeringAssessment.objects.create(**data)

    def make_report(self, assessment=None, **overrides):
        assessment = assessment or self.make_assessment()
        last = assessment.report_versions.count()
        data = {
            "assessment": assessment,
            "version": last + 1,
            "summary": "Report summary",
            "created_by": self.designer,
        }
        data.update(overrides)
        return EngineeringReportVersion.objects.create(**data)

    # 1
    def test_assessment_requires_anchor_constraint(self):
        assessment = EngineeringAssessment(
            tenant=self.tenant, title="No anchor",
            responsible_engineer=self.designer, assigned_approver=self.cto,
        )
        with self.assertRaises(ValidationError):
            assessment.full_clean()
        with self.assertRaises(IntegrityError), transaction.atomic():
            EngineeringAssessment.objects.create(
                tenant=self.tenant, title="No anchor",
                responsible_engineer=self.designer,
                assigned_approver=self.cto,
            )

    # 2
    def test_clean_rejects_tenant_mismatched_anchor_site_and_users(self):
        with self.assertRaises(ValidationError):
            self.make_assessment(tenant=self.tenant, inquiry=None, lead=self.other_lead).full_clean()

        with self.assertRaises(ValidationError):
            self.make_assessment(inquiry=None, lead=self.lead, tenant=self.other_tenant).full_clean()

        with self.assertRaises(ValidationError):
            self.make_assessment(responsible_engineer=self.other_designer).full_clean()

        with self.assertRaises(ValidationError):
            self.make_assessment(assigned_approver=self.other_designer).full_clean()

    # 3
    def test_report_version_unique_per_assessment(self):
        assessment = self.make_assessment()
        self.make_report(assessment, version=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            EngineeringReportVersion.objects.create(
                assessment=assessment, version=1, summary="Duplicate",
                created_by=self.designer,
            )
        other = self.make_assessment(title="Other assessment")
        EngineeringReportVersion.objects.create(
            assessment=other, version=1, summary="Same number other assessment",
            created_by=self.designer,
        )
        self.assertEqual(assessment.report_versions.count(), 1)
        self.assertEqual(other.report_versions.count(), 1)

    # 4
    def test_only_one_published_report_per_assessment(self):
        assessment = self.make_assessment()
        now = timezone.now()
        EngineeringReportVersion.objects.create(
            assessment=assessment, version=1, status="published",
            summary="Published v1", created_by=self.designer,
            approved_by=self.cto, approved_at=now,
            published_by=self.cto, published_at=now,
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            EngineeringReportVersion.objects.create(
                assessment=assessment, version=2, status="published",
                summary="Published v2", created_by=self.designer,
                approved_by=self.cto, approved_at=now,
                published_by=self.cto, published_at=now,
            )
        v2 = EngineeringReportVersion(
            assessment=assessment, version=2, status="published",
            summary="Published v2", approved_by=self.cto, approved_at=now,
            published_by=self.cto, published_at=now,
        )
        v1 = assessment.report_versions.get(version=1)
        v1.status = "superseded"
        v1.save(update_fields=["status"])
        v2.save()
        self.assertEqual(
            assessment.report_versions.filter(status="published").count(), 1,
        )

    # 5
    def test_status_check_constraints_require_actor_fields(self):
        now = timezone.now()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_report(status="approved")
        assessment = self.make_assessment(title="Published check")
        with self.assertRaises(IntegrityError), transaction.atomic():
            EngineeringReportVersion.objects.create(
                assessment=assessment, version=1, status="published",
                approved_by=self.cto, approved_at=now,
                created_by=self.designer,
            )
        # Valid approved row with actor fields succeeds.
        ok = EngineeringReportVersion.objects.create(
            assessment=self.make_assessment(title="Valid approved"),
            version=1, status="approved", approved_by=self.cto,
            approved_at=now, created_by=self.designer,
        )
        self.assertEqual(ok.status, "approved")

    # 6
    def test_attachment_cascade_escalation_fields_and_distinct_users(self):
        assessment = self.make_assessment(
            escalated_to=self.cto, escalation_reason="Outside standard rule",
            escalated_by=self.designer, escalated_at=timezone.now(),
        )
        self.make_report(assessment)
        upload = SimpleUploadedFile("layout.pdf", b"%PDF-1.4 test", content_type="application/pdf")
        EngineeringAttachment.objects.create(
            assessment=assessment, kind="drawing", file=upload,
            original_filename="layout.pdf", uploaded_by=self.designer,
        )
        self.assertEqual(assessment.attachments.count(), 1)
        assessment.delete()
        self.assertEqual(EngineeringReportVersion.objects.filter(pk__isnull=False).count(), 0)
        self.assertEqual(EngineeringAttachment.objects.count(), 0)

        invalid = EngineeringAssessment(
            tenant=self.tenant, lead=self.lead, title="Same users",
            responsible_engineer=self.designer, assigned_approver=self.designer,
        )
        with self.assertRaises(ValidationError):
            invalid.full_clean()
