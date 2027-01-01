"""DEV-08b: Delivery + Installation Units + Portal Delivery API tests."""
from decimal import Decimal
from unittest.mock import patch

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase, override_settings
from rest_framework.exceptions import APIException
from rest_framework.test import APIClient

from apps.crm.models import Lead
from apps.projects.models import (
    DeliveryRecord, InstallationUnit, Package, Program, Project, Site,
)
from apps.projects.services.delivery import (
    DeliveryConflict, DeliveryError, ELIGIBLE_TRANSITIONS,
    add_installation_unit, create_delivery, delete_unit, derive_project_from_site,
    install_unit, transition_delivery, verify_unit,
)
from core.client_auth import create_client_tokens
from core.models import AuditLog, Client, Role, Tenant, User


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class BaseDeliveryTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(code="DLV", name="Delivery Tenant")
        cls.other_tenant = Tenant.objects.create(code="DLX", name="Other Tenant")

        cls.reader_role = Role.objects.create(
            tenant=cls.tenant, code="dlv_reader", name="Reader",
            can_view_all_projects=True,
            can_create_project=False, can_edit_project=False,
        )
        cls.writer_role = Role.objects.create(
            tenant=cls.tenant, code="dlv_writer", name="Writer",
            can_view_all_projects=True,
            can_create_project=True, can_edit_project=True,
        )
        cls.blocked_role = Role.objects.create(
            tenant=cls.tenant, code="dlv_blocked", name="Blocked",
            can_view_all_projects=False,
            can_create_project=False, can_edit_project=False,
        )
        cls.portal_role = Role.objects.create(
            tenant=cls.tenant, code="client", name="Portal Client Role",
            can_view_all_projects=True,
            can_create_project=True, can_edit_project=True,
        )
        cls.other_writer_role = Role.objects.create(
            tenant=cls.other_tenant, code="dlv_writer", name="Other Writer",
            can_view_all_projects=True,
            can_create_project=True, can_edit_project=True,
        )

        cls.reader = User.objects.create_user(
            username="dlv-reader", email="dlv-reader@test.local", password="x",
            full_name="Delivery Reader", tenant=cls.tenant, role=cls.reader_role,
        )
        cls.writer = User.objects.create_user(
            username="dlv-writer", email="dlv-writer@test.local", password="x",
            full_name="Delivery Writer", tenant=cls.tenant, role=cls.writer_role,
        )
        cls.blocked = User.objects.create_user(
            username="dlv-blocked", email="dlv-blocked@test.local", password="x",
            full_name="Delivery Blocked", tenant=cls.tenant, role=cls.blocked_role,
        )
        cls.portal_user = User.objects.create_user(
            username="dlv-portal", email="dlv-portal@test.local", password="x",
            full_name="Delivery Portal User", tenant=cls.tenant, role=cls.portal_role,
        )
        cls.other_writer = User.objects.create_user(
            username="dlv-other-writer", email="dlv-other@test.local", password="x",
            full_name="Other Writer", tenant=cls.other_tenant,
            role=cls.other_writer_role,
        )
        cls.no_tenant = User.objects.create_user(
            username="dlv-no-tenant", email="dlv-no-tenant@test.local",
            password="x", full_name="No Tenant", tenant=None, role=None,
        )
        cls.superuser = User.objects.create_user(
            username="dlv-root", email="dlv-root@test.local", password="x",
            full_name="Root", tenant=None, role=None,
            is_staff=True, is_superuser=True,
        )

        cls.client_a = Client.objects.create(
            tenant=cls.tenant, full_name="Client One",
            company_name="Client One Co", email="dlv-client1@test.local",
        )
        cls.client_other = Client.objects.create(
            tenant=cls.tenant, full_name="Client Other",
            company_name="Client Other Co", email="dlv-client2@test.local",
        )
        cls.client_other_tenant = Client.objects.create(
            tenant=cls.other_tenant, full_name="Client T2",
            company_name="Client T2 Co", email="dlv-client3@test.local",
        )

        cls.lead1 = Lead.objects.create(
            tenant=cls.tenant, code="DLV-LD-0001", title="Lead One",
            contact_name="Ali", phone="09120000011", owner=cls.writer,
        )
        cls.lead2 = Lead.objects.create(
            tenant=cls.tenant, code="DLV-LD-0002", title="Lead Two",
            contact_name="Sara", phone="09120000012", owner=cls.writer,
        )
        cls.project = Project.objects.create(
            tenant=cls.tenant, code=cls.lead1.code, name="Delivery Project",
            client=cls.client_a, lead=cls.lead1,
            status=Project.Status.PUBLISHED, created_by=cls.writer,
        )
        cls.project2 = Project.objects.create(
            tenant=cls.tenant, code=cls.lead2.code, name="Second Project",
            client=cls.client_a, lead=cls.lead2,
            status=Project.Status.PUBLISHED, created_by=cls.writer,
        )
        cls.other_project = Project.objects.create(
            tenant=cls.other_tenant, code="DLX-P-0001", name="Other Project",
            client=cls.client_other_tenant, created_by=cls.other_writer,
        )

        cls.program = Program.objects.create(
            tenant=cls.tenant, project=cls.project, code="DLV-PRG-001",
            name="Delivery Program", created_by=cls.writer,
        )
        cls.package = Package.objects.create(
            program=cls.program, name="Tehran", province="Tehran",
        )
        cls.other_program = Program.objects.create(
            tenant=cls.other_tenant, project=cls.other_project,
            code="DLX-PRG-001", name="Other Program",
            created_by=cls.other_writer,
        )

        cls.site = Site.objects.create(
            tenant=cls.tenant, program=cls.program, package=cls.package,
            code="DLV-ST-0001", name="Site One",
            province="Tehran", city="Tehran",
            unit_count=10, capacity_per_unit_kw=Decimal("5.00"),
        )
        cls.lead_site = Site.objects.create(
            tenant=cls.tenant, lead=cls.lead1, code="DLV-ST-0002",
            name="Lead Site", province="Fars", city="Shiraz",
            unit_count=4, capacity_per_unit_kw=Decimal("5.00"),
        )
        cls.other_site = Site.objects.create(
            tenant=cls.other_tenant, program=cls.other_program,
            code="DLX-ST-0001", name="Other Site",
            province="Fars", city="Shiraz",
            unit_count=1, capacity_per_unit_kw=Decimal("5.00"),
        )

    def setUp(self):
        self._seq = 0

    def _next(self):
        self._seq += 1
        return self._seq

    def make_site(self, **overrides):
        data = {
            "tenant": self.tenant,
            "program": self.program,
            "province": "Tehran",
            "city": "Tehran",
            "unit_count": 1,
            "capacity_per_unit_kw": Decimal("5.00"),
        }
        data.update(overrides)
        return Site.objects.create(**data)

    def make_delivery(self, *, site=None, user=None, notes="", **overrides):
        site = site or self.site
        user = user or self.writer
        if overrides:
            delivery = DeliveryRecord.objects.create(
                tenant=overrides.pop("tenant", site.tenant),
                project=overrides.pop("project", self.project),
                site=site,
                status=overrides.pop("status", DeliveryRecord.Status.PLANNED),
                notes=notes,
                created_by=user,
                updated_by=user,
                **overrides,
            )
            return delivery
        return create_delivery(site_id=site.pk, user=user, notes=notes)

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

    def results(self, response):
        data = response.json()
        return data if isinstance(data, list) else data.get("results", [])

    def assert_error(self, exc_cls, key, fn):
        with self.assertRaises(exc_cls) as ctx:
            fn()
        detail = ctx.exception.detail
        self.assertIn(key, detail)
        return ctx.exception


class DeliveryModelTests(BaseDeliveryTest):
    def test_delivery_record_has_no_code_field(self):
        field_names = {f.name for f in DeliveryRecord._meta.get_fields()}
        self.assertNotIn("code", field_names)
        delivery = self.make_delivery()
        self.assertIsInstance(delivery.id, int)

    def test_delivery_record_constraints_and_tenant_integrity(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                DeliveryRecord.objects.create(
                    tenant=self.tenant, project=self.project, site=self.site,
                    status=DeliveryRecord.Status.PLANNED, progress_pct=101,
                )
        # DB partial unique: only one active delivery per site.
        self.make_delivery()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                DeliveryRecord.objects.create(
                    tenant=self.tenant, project=self.project, site=self.site,
                    status=DeliveryRecord.Status.IN_PROGRESS,
                )
        # canceled delivery does not occupy the active slot.
        DeliveryRecord.objects.create(
            tenant=self.tenant, project=self.project, site=self.site,
            status=DeliveryRecord.Status.CANCELLED,
        )

    def test_installation_unit_clean_rejects_serial_for_quantity_gt_one(self):
        delivery = self.make_delivery()
        unit = InstallationUnit(
            tenant=self.tenant, delivery=delivery, unit_type="panel",
            quantity=Decimal("2"), serial_number="SN-1",
        )
        with self.assertRaises(DjangoValidationError) as ctx:
            unit.clean()
        self.assertIn("serial_number", ctx.exception.message_dict)
        direct = InstallationUnit(
            tenant=self.tenant, delivery=delivery, unit_type="panel",
            quantity=Decimal("2"), serial_number="",
        )
        direct.clean()

    def test_installation_unit_clean_rejects_tenant_mismatch(self):
        delivery = self.make_delivery()
        unit = InstallationUnit(
            tenant=self.other_tenant, delivery=delivery, unit_type="panel",
        )
        with self.assertRaises(DjangoValidationError) as ctx:
            unit.clean()
        self.assertIn("tenant", ctx.exception.message_dict)

    def test_unit_quantity_check_constraint(self):
        delivery = self.make_delivery()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                InstallationUnit.objects.create(
                    tenant=self.tenant, delivery=delivery,
                    unit_type="panel", quantity=Decimal("0"),
                )

    def test_protected_deletes_and_unit_cascade(self):
        delivery = self.make_delivery()
        unit = add_installation_unit(
            delivery_id=delivery.pk, unit_type="panel", quantity=1,
            serial_number="SN-CASCADE", user=self.writer,
        )
        with self.assertRaises(ProtectedError):
            self.site.delete()
        with self.assertRaises(ProtectedError):
            self.project.delete()
        delivery.delete()
        self.assertFalse(InstallationUnit.objects.filter(pk=unit.pk).exists())

    def test_status_choices_are_complete(self):
        self.assertEqual(
            {choice for choice, _label in DeliveryRecord.Status.choices},
            {"planned", "in_progress", "installed", "commissioned",
             "handed_over", "on_hold", "cancelled"},
        )
        self.assertEqual(set(ELIGIBLE_TRANSITIONS), {
            "planned", "in_progress", "installed", "commissioned",
            "handed_over", "on_hold", "cancelled",
        })


class DeliveryServiceTests(BaseDeliveryTest):
    def test_create_delivery_from_program_chain_and_audit(self):
        delivery = create_delivery(
            site_id=self.site.pk, user=self.writer, notes="  initial  ",
        )
        self.assertEqual(delivery.tenant_id, self.tenant.id)
        self.assertEqual(delivery.project_id, self.project.id)
        self.assertEqual(delivery.site_id, self.site.id)
        self.assertEqual(delivery.status, DeliveryRecord.Status.PLANNED)
        self.assertEqual(delivery.notes, "  initial  ")
        self.assertEqual(delivery.created_by_id, self.writer.id)
        self.assertEqual(delivery.updated_by_id, self.writer.id)

        audit = AuditLog.objects.get(
            model_name="DeliveryRecord", object_id=delivery.id,
        )
        self.assertEqual(audit.action, "create")
        self.assertEqual(audit.object_code, f"DLV-{delivery.id}")
        self.assertEqual(audit.tenant_id, self.tenant.id)
        self.assertEqual(audit.actor_id, self.writer.id)
        self.assertEqual(audit.changes["project_id"], str(self.project.id))
        self.assertEqual(audit.changes["site_id"], self.site.id)
        self.assertEqual(audit.changes["status"], "planned")
        self.assertEqual(audit.changes["delivery_id"], delivery.id)

    def test_create_delivery_from_lead_project_chain(self):
        delivery = create_delivery(site_id=self.lead_site.pk, user=self.writer)
        self.assertEqual(delivery.project_id, self.project.id)
        self.assertEqual(delivery.tenant_id, self.tenant.id)

    def test_derive_project_errors(self):
        unconverted_lead = Lead.objects.create(
            tenant=self.tenant, code="DLV-LD-UNCONV", title="Unconverted",
            contact_name="Nima", phone="09120000019", owner=self.writer,
        )
        orphan = self.make_site(
            program=None, lead=unconverted_lead, code="DLV-ORPHAN",
        )
        self.assert_error(
            DeliveryError, "site",
            lambda: derive_project_from_site(orphan),
        )

        ambiguous = self.make_site(
            program=self.program, lead=self.lead2, code="DLV-AMBIG",
        )
        self.assert_error(
            DeliveryError, "site",
            lambda: derive_project_from_site(ambiguous),
        )
        self.assert_error(
            DeliveryError, "site",
            lambda: create_delivery(site_id=ambiguous.pk, user=self.writer),
        )
        self.assertFalse(DeliveryRecord.objects.exists())

    def test_create_delivery_requires_site_and_same_tenant(self):
        self.assert_error(
            DeliveryError, "site",
            lambda: create_delivery(site_id=999999, user=self.writer),
        )
        self.assert_error(
            DeliveryError, "tenant",
            lambda: create_delivery(site_id=self.site.pk, user=self.other_writer),
        )
        self.assertFalse(DeliveryRecord.objects.exists())

    def test_create_delivery_project_site_tenant_mismatch(self):
        # Program tenant matches site, but its project belongs to another tenant.
        program = Program.objects.create(
            tenant=self.tenant, project=self.other_project,
            code="DLV-PRG-BAD", name="Bad Program",
            created_by=self.writer,
        )
        site = self.make_site(program=program, code="DLV-ST-BAD")
        self.assert_error(
            DeliveryError, "tenant",
            lambda: create_delivery(site_id=site.pk, user=self.writer),
        )
        self.assertFalse(DeliveryRecord.objects.exists())

    def test_duplicate_active_delivery_conflict_and_cancelled_retry(self):
        delivery = create_delivery(site_id=self.site.pk, user=self.writer)
        self.assert_error(
            DeliveryConflict, "site",
            lambda: create_delivery(site_id=self.site.pk, user=self.writer),
        )
        transition_delivery(
            delivery_id=delivery.pk, to_status="cancelled", user=self.writer,
        )
        second = create_delivery(site_id=self.site.pk, user=self.writer)
        self.assertNotEqual(second.pk, delivery.pk)

    def test_transition_happy_path_timestamps_and_audit(self):
        delivery = create_delivery(site_id=self.site.pk, user=self.writer)
        steps = [
            "in_progress", "installed", "commissioned", "handed_over",
        ]
        previous = "planned"
        for step in steps:
            updated = transition_delivery(
                delivery_id=delivery.pk, to_status=step,
                user=self.writer, note=f"to {step}",
            )
            self.assertEqual(updated.status, step)
            self.assertEqual(updated.updated_by_id, self.writer.id)
            audit = AuditLog.objects.filter(
                model_name="DeliveryRecord", object_id=delivery.pk,
                action="update",
            ).order_by("-id").first()
            self.assertEqual(audit.changes["status"], [previous, step])
            self.assertEqual(audit.changes["note"], f"to {step}")
            previous = step
        delivery.refresh_from_db()
        for field in (
            "started_at", "installed_at", "commissioned_at", "handed_over_at",
        ):
            self.assertIsNotNone(getattr(delivery, field), field)

    def test_on_hold_and_cancelled_paths(self):
        delivery = create_delivery(site_id=self.site.pk, user=self.writer)
        transition_delivery(
            delivery_id=delivery.pk, to_status="on_hold", user=self.writer,
        )
        transition_delivery(
            delivery_id=delivery.pk, to_status="in_progress", user=self.writer,
        )
        transition_delivery(
            delivery_id=delivery.pk, to_status="on_hold", user=self.writer,
        )
        cancelled = transition_delivery(
            delivery_id=delivery.pk, to_status="cancelled", user=self.writer,
        )
        self.assertEqual(cancelled.status, "cancelled")
        self.assert_error(
            DeliveryError, "status",
            lambda: transition_delivery(
                delivery_id=delivery.pk, to_status="in_progress",
                user=self.writer,
            ),
        )

    def test_transition_invalid_and_tenant_errors(self):
        delivery = create_delivery(site_id=self.site.pk, user=self.writer)
        self.assert_error(
            DeliveryError, "status",
            lambda: transition_delivery(
                delivery_id=delivery.pk, to_status="planned", user=self.writer,
            ),
        )
        for target in ("installed", "commissioned", "handed_over", "bogus"):
            with self.subTest(target=target):
                self.assert_error(
                    DeliveryError, "status",
                    lambda target=target: transition_delivery(
                        delivery_id=delivery.pk, to_status=target,
                        user=self.writer,
                    ),
                )
        self.assert_error(
            DeliveryError, "tenant",
            lambda: transition_delivery(
                delivery_id=delivery.pk, to_status="in_progress",
                user=self.other_writer,
            ),
        )
        self.assert_error(
            DeliveryError, "delivery",
            lambda: transition_delivery(
                delivery_id=999999, to_status="in_progress", user=self.writer,
            ),
        )
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, "planned")

    def test_add_unit_validation_and_audit(self):
        delivery = create_delivery(site_id=self.site.pk, user=self.writer)
        unit = add_installation_unit(
            delivery_id=delivery.pk, unit_type="panel", quantity=1,
            serial_number="SN-0001", notes="first", user=self.writer,
        )
        self.assertEqual(unit.tenant_id, delivery.tenant_id)
        self.assertEqual(unit.delivery_id, delivery.id)
        self.assertEqual(unit.status, "pending")
        self.assertEqual(unit.serial_number, "SN-0001")
        audit = AuditLog.objects.get(
            model_name="InstallationUnit", object_id=unit.id,
        )
        self.assertEqual(audit.object_code, f"UNIT-{unit.id}")
        self.assertEqual(audit.changes["delivery_id"], delivery.id)
        self.assertEqual(audit.changes["quantity"], "1")
        self.assertEqual(audit.changes["serial_number"], "SN-0001")

        multi = add_installation_unit(
            delivery_id=delivery.pk, unit_type="panel", quantity=5,
            serial_number="", user=self.writer,
        )
        self.assertEqual(multi.quantity, Decimal("5"))

        self.assert_error(
            DeliveryError, "serial_number",
            lambda: add_installation_unit(
                delivery_id=delivery.pk, unit_type="panel", quantity=2,
                serial_number="SN-BAD", user=self.writer,
            ),
        )
        self.assert_error(
            DeliveryError, "__all__",
            lambda: add_installation_unit(
                delivery_id=delivery.pk, unit_type="panel", quantity=0,
                user=self.writer,
            ),
        )
        self.assert_error(
            DeliveryError, "delivery",
            lambda: add_installation_unit(
                delivery_id=999999, unit_type="panel", user=self.writer,
            ),
        )
        self.assert_error(
            DeliveryError, "tenant",
            lambda: add_installation_unit(
                delivery_id=delivery.pk, unit_type="panel",
                user=self.other_writer,
            ),
        )

    def test_add_unit_only_planned_or_in_progress(self):
        delivery = create_delivery(site_id=self.site.pk, user=self.writer)
        transition_delivery(
            delivery_id=delivery.pk, to_status="on_hold", user=self.writer,
        )
        self.assert_error(
            DeliveryError, "delivery_status",
            lambda: add_installation_unit(
                delivery_id=delivery.pk, unit_type="panel", user=self.writer,
            ),
        )
        transition_delivery(
            delivery_id=delivery.pk, to_status="in_progress", user=self.writer,
        )
        unit = add_installation_unit(
            delivery_id=delivery.pk, unit_type="inverter", user=self.writer,
        )
        self.assertEqual(unit.unit_type, "inverter")

    def test_install_and_verify_lifecycle(self):
        delivery = create_delivery(site_id=self.site.pk, user=self.writer)
        unit = add_installation_unit(
            delivery_id=delivery.pk, unit_type="panel", quantity=1,
            serial_number="SN-LIFE", user=self.writer,
        )
        self.assert_error(
            DeliveryError, "delivery_status",
            lambda: install_unit(unit_id=unit.pk, user=self.writer),
        )
        self.assert_error(
            DeliveryError, "tenant",
            lambda: install_unit(unit_id=unit.pk, user=self.other_writer),
        )

        transition_delivery(
            delivery_id=delivery.pk, to_status="in_progress", user=self.writer,
        )
        installed = install_unit(unit_id=unit.pk, user=self.writer)
        self.assertEqual(installed.status, "installed")
        self.assertIsNotNone(installed.installed_at)
        self.assertEqual(installed.installed_by_id, self.writer.id)
        install_audit = AuditLog.objects.filter(
            model_name="InstallationUnit", object_id=unit.pk,
            action="update",
        ).order_by("-id").first()
        self.assertEqual(install_audit.changes["status"], ["pending", "installed"])
        self.assert_error(
            DeliveryError, "status",
            lambda: install_unit(unit_id=unit.pk, user=self.writer),
        )

        self.assert_error(
            DeliveryError, "delivery_status",
            lambda: verify_unit(unit_id=unit.pk, user=self.writer),
        )
        transition_delivery(
            delivery_id=delivery.pk, to_status="installed", user=self.writer,
        )
        verified = verify_unit(unit_id=unit.pk, user=self.writer)
        self.assertEqual(verified.status, "verified")
        self.assertIsNotNone(verified.verified_at)
        self.assertEqual(verified.verified_by_id, self.writer.id)
        verify_audit = AuditLog.objects.filter(
            model_name="InstallationUnit", object_id=unit.pk,
            action="update",
        ).order_by("-id").first()
        self.assertEqual(verify_audit.changes["status"], ["installed", "verified"])
        self.assert_error(
            DeliveryError, "status",
            lambda: verify_unit(unit_id=unit.pk, user=self.writer),
        )

    def test_verify_requires_installed_at_recorded(self):
        delivery = self.make_delivery(status="installed")
        unit = InstallationUnit.objects.create(
            tenant=self.tenant, delivery=delivery, unit_type="panel",
            quantity=1, status="installed", installed_at=None,
        )
        self.assert_error(
            DeliveryError, "installed_at",
            lambda: verify_unit(unit_id=unit.pk, user=self.writer),
        )
        unit.refresh_from_db()
        self.assertEqual(unit.status, "installed")
        self.assertIsNone(unit.verified_by_id)

    def test_install_requires_pending_unit(self):
        delivery = self.make_delivery(status="in_progress")
        unit = InstallationUnit.objects.create(
            tenant=self.tenant, delivery=delivery, unit_type="panel",
            quantity=1, status="installed",
        )
        self.assert_error(
            DeliveryError, "status",
            lambda: install_unit(unit_id=unit.pk, user=self.writer),
        )

    def test_delete_unit_only_pending_and_audit(self):
        delivery = create_delivery(site_id=self.site.pk, user=self.writer)
        pending = add_installation_unit(
            delivery_id=delivery.pk, unit_type="panel", user=self.writer,
        )
        delete_unit(unit_id=pending.pk, user=self.writer)
        self.assertFalse(InstallationUnit.objects.filter(pk=pending.pk).exists())
        audit = AuditLog.objects.filter(
            model_name="InstallationUnit", action="delete",
            object_id=pending.pk,
        ).first()
        self.assertIsNotNone(audit)
        self.assertTrue(audit.changes["deleted"])
        self.assertEqual(audit.changes["delivery_id"], delivery.id)

        installed = add_installation_unit(
            delivery_id=delivery.pk, unit_type="panel", user=self.writer,
        )
        transition_delivery(
            delivery_id=delivery.pk, to_status="in_progress", user=self.writer,
        )
        install_unit(unit_id=installed.pk, user=self.writer)
        self.assert_error(
            DeliveryError, "status",
            lambda: delete_unit(unit_id=installed.pk, user=self.writer),
        )
        self.assertTrue(InstallationUnit.objects.filter(pk=installed.pk).exists())

    def test_deleting_user_set_null_preserves_unit_history(self):
        delivery = create_delivery(site_id=self.site.pk, user=self.writer)
        unit = add_installation_unit(
            delivery_id=delivery.pk, unit_type="panel", user=self.writer,
        )
        transition_delivery(
            delivery_id=delivery.pk, to_status="in_progress", user=self.writer,
        )
        install_unit(unit_id=unit.pk, user=self.writer)
        transition_delivery(
            delivery_id=delivery.pk, to_status="installed", user=self.writer,
        )
        verify_unit(unit_id=unit.pk, user=self.writer)

        installer = User.objects.create_user(
            username="dlv-installer", email="dlv-installer@test.local",
            password="x", tenant=self.tenant, role=self.writer_role,
        )
        unit.installed_by = installer
        unit.verified_by = installer
        unit.save(update_fields=["installed_by", "verified_by"])
        installer.delete()

        unit.refresh_from_db()
        self.assertEqual(unit.status, "verified")
        self.assertIsNone(unit.installed_by_id)
        self.assertIsNone(unit.verified_by_id)
        self.assertIsNotNone(unit.installed_at)
        self.assertIsNotNone(unit.verified_at)

    def test_audit_failure_rolls_back_every_state_change(self):
        with patch(
            "apps.projects.services.delivery.log_audit",
            side_effect=RuntimeError("audit down"),
        ):
            with self.assertRaises(RuntimeError):
                create_delivery(site_id=self.site.pk, user=self.writer)
        self.assertFalse(DeliveryRecord.objects.exists())

        delivery = create_delivery(site_id=self.site.pk, user=self.writer)
        with patch(
            "apps.projects.services.delivery.log_audit",
            side_effect=RuntimeError("audit down"),
        ):
            with self.assertRaises(RuntimeError):
                transition_delivery(
                    delivery_id=delivery.pk, to_status="in_progress",
                    user=self.writer,
                )
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, "planned")

        with patch(
            "apps.projects.services.delivery.log_audit",
            side_effect=RuntimeError("audit down"),
        ):
            with self.assertRaises(RuntimeError):
                add_installation_unit(
                    delivery_id=delivery.pk, unit_type="panel", user=self.writer,
                )
        self.assertEqual(delivery.units.count(), 0)

        unit = add_installation_unit(
            delivery_id=delivery.pk, unit_type="panel", user=self.writer,
        )
        with patch(
            "apps.projects.services.delivery.log_audit",
            side_effect=RuntimeError("audit down"),
        ):
            with self.assertRaises(RuntimeError):
                delete_unit(unit_id=unit.pk, user=self.writer)
        self.assertTrue(InstallationUnit.objects.filter(pk=unit.pk).exists())

        transition_delivery(
            delivery_id=delivery.pk, to_status="in_progress", user=self.writer,
        )
        with patch(
            "apps.projects.services.delivery.log_audit",
            side_effect=RuntimeError("audit down"),
        ):
            with self.assertRaises(RuntimeError):
                install_unit(unit_id=unit.pk, user=self.writer)
        unit.refresh_from_db()
        self.assertEqual(unit.status, "pending")
        self.assertIsNone(unit.installed_at)

        transition_delivery(
            delivery_id=delivery.pk, to_status="installed", user=self.writer,
        )
        unit.status = "installed"
        from django.utils import timezone
        unit.installed_at = timezone.now()
        unit.installed_by = self.writer
        unit.save()
        with patch(
            "apps.projects.services.delivery.log_audit",
            side_effect=RuntimeError("audit down"),
        ):
            with self.assertRaises(RuntimeError):
                verify_unit(unit_id=unit.pk, user=self.writer)
        unit.refresh_from_db()
        self.assertEqual(unit.status, "installed")
        self.assertIsNone(unit.verified_at)


class DeliveryAPITests(BaseDeliveryTest):
    def test_delivery_list_retrieve_create_and_tenant_scope(self):
        own = self.make_delivery()
        foreign_delivery = DeliveryRecord.objects.create(
            tenant=self.other_tenant, project=self.other_project,
            site=self.other_site, created_by=self.other_writer,
        )
        reader = self.api(self.reader)
        listed = reader.get("/api/deliveries/")
        self.assertEqual(listed.status_code, 200)
        ids = {row["id"] for row in self.results(listed)}
        self.assertEqual(ids, {own.id})
        detail = reader.get(f"/api/deliveries/{own.id}/")
        self.assertEqual(detail.status_code, 200)
        data = detail.json()
        self.assertEqual(data["project_code"], self.project.code)
        self.assertEqual(data["site_code"], self.site.code)
        self.assertEqual(data["status"], "planned")
        self.assertEqual(reader.get(
            f"/api/deliveries/{foreign_delivery.id}/",
        ).status_code, 404)

        writer = self.api(self.writer)
        created = writer.post(
            "/api/deliveries/",
            {"site_id": self.lead_site.id, "notes": "api note"},
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.content)
        payload = created.json()
        self.assertEqual(payload["status"], "planned")
        self.assertEqual(payload["notes"], "api note")
        self.assertEqual(payload["project"], str(self.project.id))
        self.assertNotIn("code", payload)
        self.assertEqual(
            writer.post("/api/deliveries/", {}, format="json").status_code, 400,
        )
        alias_bad = writer.post(
            "/api/deliveries/",
            {"site": self.site.id, "site_id": self.lead_site.id},
            format="json",
        )
        self.assertEqual(alias_bad.status_code, 400)
        self.assertIn("site_id", alias_bad.json())

    def test_delivery_create_duplicate_conflict_and_validation(self):
        writer = self.api(self.writer)
        first = writer.post(
            "/api/deliveries/", {"site": self.site.id}, format="json",
        )
        self.assertEqual(first.status_code, 201)
        duplicate = writer.post(
            "/api/deliveries/", {"site": self.site.id}, format="json",
        )
        self.assertEqual(duplicate.status_code, 409)
        self.assertIn("site", duplicate.json())

        ambiguous = self.make_site(
            program=self.program, lead=self.lead2, code="DLV-API-AMB",
        )
        bad = writer.post(
            "/api/deliveries/", {"site": ambiguous.id}, format="json",
        )
        self.assertEqual(bad.status_code, 400)
        self.assertIn("site", bad.json())

        cross = self.api(self.other_writer).post(
            "/api/deliveries/", {"site": self.site.id}, format="json",
        )
        self.assertEqual(cross.status_code, 400)
        self.assertIn("tenant", cross.json())

    def test_delivery_transition_api_and_alias_validation(self):
        delivery = self.make_delivery()
        writer = self.api(self.writer)
        reader = self.api(self.reader)
        url = f"/api/deliveries/{delivery.id}/transition/"
        self.assertEqual(
            reader.post(url, {"status": "in_progress"}, format="json").status_code,
            403,
        )
        missing = writer.post(url, {}, format="json")
        self.assertEqual(missing.status_code, 400)
        mismatch = writer.post(
            url, {"to_status": "in_progress", "status": "cancelled"},
            format="json",
        )
        self.assertEqual(mismatch.status_code, 400)
        invalid = writer.post(url, {"status": "installed"}, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("status", invalid.json())
        ok = writer.post(
            url, {"to_status": "in_progress", "note": "go"}, format="json",
        )
        self.assertEqual(ok.status_code, 200, ok.content)
        self.assertEqual(ok.json()["status"], "in_progress")
        delivery.refresh_from_db()
        self.assertEqual(delivery.status, "in_progress")
        self.assertIsNotNone(delivery.started_at)

    def test_delivery_units_action_and_filters(self):
        delivery = self.make_delivery()
        unit = add_installation_unit(
            delivery_id=delivery.pk, unit_type="panel", quantity=1,
            serial_number="SN-API-1", user=self.writer,
        )
        other_delivery = self.make_delivery(site=self.lead_site)
        add_installation_unit(
            delivery_id=other_delivery.pk, unit_type="inverter",
            user=self.writer,
        )
        reader = self.api(self.reader)
        r = reader.get(f"/api/deliveries/{delivery.id}/units/")
        self.assertEqual(r.status_code, 200, r.content)
        rows = r.json()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], unit.id)
        self.assertEqual(rows[0]["serial_number"], "SN-API-1")

        filtered = reader.get(f"/api/deliveries/?site={self.site.id}")
        self.assertEqual(
            {row["id"] for row in self.results(filtered)}, {delivery.id},
        )
        filtered = reader.get(f"/api/deliveries/?status=planned")
        self.assertEqual(len(self.results(filtered)), 2)
        filtered = reader.get(f"/api/deliveries/?project={self.project.code}")
        self.assertEqual(
            {row["id"] for row in self.results(filtered)},
            {delivery.id, other_delivery.id},
        )

    def test_installation_unit_api_lifecycle(self):
        delivery = self.make_delivery()
        writer = self.api(self.writer)
        reader = self.api(self.reader)

        created = writer.post(
            "/api/installation-units/",
            {
                "delivery_id": delivery.id, "unit_type": "panel",
                "quantity": "2", "serial_number": "",
                "notes": "batch",
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.content)
        unit_id = created.json()["id"]
        self.assertEqual(created.json()["status"], "pending")
        self.assertEqual(created.json()["tenant"], self.tenant.id)

        bad_serial = writer.post(
            "/api/installation-units/",
            {
                "delivery": delivery.id, "unit_type": "panel",
                "quantity": "2", "serial_number": "SN-NOPE",
            },
            format="json",
        )
        self.assertEqual(bad_serial.status_code, 400)
        self.assertIn("serial_number", bad_serial.json())

        alias_bad = writer.post(
            "/api/installation-units/",
            {
                "delivery": delivery.id, "delivery_id": delivery.id + 1,
                "unit_type": "panel",
            },
            format="json",
        )
        self.assertEqual(alias_bad.status_code, 400)

        listed = reader.get("/api/installation-units/")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(
            {row["id"] for row in self.results(listed)}, {unit_id},
        )
        self.assertEqual(reader.get(
            f"/api/installation-units/{unit_id}/",
        ).status_code, 200)

        # Reader cannot mutate units.
        self.assertEqual(reader.post(
            f"/api/installation-units/{unit_id}/install/",
        ).status_code, 403)
        self.assertEqual(reader.delete(
            f"/api/installation-units/{unit_id}/",
        ).status_code, 403)

        early = writer.post(
            f"/api/installation-units/{unit_id}/install/", {},
            format="json",
        )
        self.assertEqual(early.status_code, 400)
        self.assertIn("delivery_status", early.json())

        writer.post(
            f"/api/deliveries/{delivery.id}/transition/",
            {"status": "in_progress"}, format="json",
        )
        installed = writer.post(
            f"/api/installation-units/{unit_id}/install/", {},
            format="json",
        )
        self.assertEqual(installed.status_code, 200, installed.content)
        self.assertEqual(installed.json()["status"], "installed")
        self.assertEqual(installed.json()["installed_by"], self.writer.id)

        early_verify = writer.post(
            f"/api/installation-units/{unit_id}/verify/", {}, format="json",
        )
        self.assertEqual(early_verify.status_code, 400)
        self.assertIn("delivery_status", early_verify.json())

        writer.post(
            f"/api/deliveries/{delivery.id}/transition/",
            {"status": "installed"}, format="json",
        )
        verified = writer.post(
            f"/api/installation-units/{unit_id}/verify/", {}, format="json",
        )
        self.assertEqual(verified.status_code, 200, verified.content)
        self.assertEqual(verified.json()["status"], "verified")

        # Non-pending unit cannot be deleted through API.
        self.assertEqual(writer.delete(
            f"/api/installation-units/{unit_id}/",
        ).status_code, 400)
        # Add a second unit in the delivered flow so it stays pending.
        delivery2 = create_delivery(
            site_id=self.lead_site.pk, user=self.writer,
        )
        pending = add_installation_unit(
            delivery_id=delivery2.id, unit_type="meter", user=self.writer,
        )
        self.assertEqual(writer.delete(
            f"/api/installation-units/{pending.id}/",
        ).status_code, 204)
        self.assertFalse(
            InstallationUnit.objects.filter(pk=pending.id).exists(),
        )

    def test_unit_api_tenant_scope(self):
        delivery = self.make_delivery()
        unit = add_installation_unit(
            delivery_id=delivery.pk, unit_type="panel", user=self.writer,
        )
        other_delivery = DeliveryRecord.objects.create(
            tenant=self.other_tenant, project=self.other_project,
            site=self.other_site, created_by=self.other_writer,
        )
        other_unit = InstallationUnit.objects.create(
            tenant=self.other_tenant, delivery=other_delivery,
            unit_type="panel", quantity=1,
        )
        reader = self.api(self.reader)
        ids = {row["id"] for row in self.results(reader.get("/api/installation-units/"))}
        self.assertEqual(ids, {unit.id})
        self.assertEqual(reader.get(
            f"/api/installation-units/{other_unit.id}/",
        ).status_code, 404)
        self.assertEqual(reader.get(
            f"/api/deliveries/{other_delivery.id}/",
        ).status_code, 404)

        other_writer = self.api(self.other_writer)
        cross = other_writer.post(
            "/api/installation-units/",
            {"delivery": delivery.id, "unit_type": "panel"},
            format="json",
        )
        self.assertEqual(cross.status_code, 400)
        self.assertIn("tenant", cross.json())

    def test_internal_permission_matrix_and_superuser(self):
        delivery = self.make_delivery()
        unit = add_installation_unit(
            delivery_id=delivery.pk, unit_type="panel", user=self.writer,
        )
        anon = APIClient()
        for url in (
            "/api/deliveries/",
            f"/api/deliveries/{delivery.id}/",
            f"/api/deliveries/{delivery.id}/units/",
            "/api/installation-units/",
            f"/api/installation-units/{unit.id}/",
        ):
            self.assertIn(anon.get(url).status_code, (401, 403), url)

        for user in (self.blocked, self.no_tenant, self.portal_user):
            with self.subTest(user=user.username):
                api = self.api(user)
                self.assertEqual(api.get("/api/deliveries/").status_code, 403)
                self.assertEqual(
                    api.get(f"/api/deliveries/{delivery.id}/units/").status_code,
                    403,
                )
                self.assertEqual(
                    api.post(
                        f"/api/deliveries/{delivery.id}/transition/",
                        {"status": "in_progress"}, format="json",
                    ).status_code,
                    403,
                )
                self.assertEqual(api.get("/api/installation-units/").status_code, 403)

        reader = self.api(self.reader)
        self.assertEqual(reader.get("/api/deliveries/").status_code, 200)
        self.assertEqual(
            reader.get(f"/api/deliveries/{delivery.id}/units/").status_code, 200,
        )
        self.assertEqual(reader.post(
            "/api/deliveries/", {"site": self.site.id}, format="json",
        ).status_code, 403)
        self.assertEqual(reader.post(
            "/api/installation-units/",
            {"delivery": delivery.id, "unit_type": "panel"}, format="json",
        ).status_code, 403)

        root = self.api(self.superuser)
        self.assertEqual(root.get(
            f"/api/deliveries/{delivery.id}/",
        ).status_code, 200)
        created = root.post(
            "/api/deliveries/", {"site": self.lead_site.id}, format="json",
        )
        self.assertEqual(created.status_code, 201, created.content)
        self.assertEqual(created.json()["tenant"], self.tenant.id)
        root_install = root.post(
            f"/api/installation-units/{unit.id}/install/", {}, format="json",
        )
        self.assertEqual(root_install.status_code, 400)

    def test_api_error_status_classes(self):
        self.assertEqual(DeliveryError.status_code, 400)
        self.assertEqual(DeliveryConflict.status_code, 409)
        self.assertTrue(issubclass(DeliveryError, APIException))
        self.assertTrue(issubclass(DeliveryConflict, APIException))


class PortalDeliveryAPITests(BaseDeliveryTest):
    def setUp(self):
        super().setUp()
        self.delivery = create_delivery(
            site_id=self.site.pk, user=self.writer, notes="portal visible",
        )
        self.unit = add_installation_unit(
            delivery_id=self.delivery.pk, unit_type="panel", quantity=1,
            serial_number="SECRET-SERIAL-001", notes="unit note",
            user=self.writer,
        )
        self.other_delivery = DeliveryRecord.objects.create(
            tenant=self.tenant, project=self.project2, site=self.lead_site,
            created_by=self.writer,
        )
        # site belong to project2 via lead2? Fix relation for a clean fixture.
        self.site2 = self.make_site(
            program=None, lead=self.lead2, code="DLV-ST-PORTAL2",
        )
        self.other_delivery.site = self.site2
        self.other_delivery.save(update_fields=["site"])
        InstallationUnit.objects.create(
            tenant=self.tenant, delivery=self.other_delivery,
            unit_type="inverter", serial_number="OTHER-SECRET",
        )

    def test_portal_deliveries_read_only_and_hides_serial_number(self):
        portal = self.portal_api(self.client_a)
        url = f"/api/portal/projects/{self.project.code}/deliveries/"
        r = portal.get(url)
        self.assertEqual(r.status_code, 200, r.content)
        rows = r.json()
        self.assertEqual([row["id"] for row in rows], [self.delivery.id])
        self.assertEqual(rows[0]["status"], "planned")
        self.assertEqual(rows[0]["notes"], "portal visible")
        self.assertEqual(len(rows[0]["units"]), 1)
        self.assertNotIn("serial_number", rows[0]["units"][0])
        self.assertNotIn("SECRET-SERIAL-001", r.content.decode("utf-8"))
        for forbidden in ("tenant", "project", "site", "created_by", "updated_by"):
            self.assertNotIn(forbidden, rows[0])

        detail = portal.get(
            f"/api/portal/projects/{self.project.code}/deliveries/"
            f"{self.delivery.id}/",
        )
        self.assertEqual(detail.status_code, 200, detail.content)
        self.assertNotIn("serial_number", detail.json()["units"][0])
        self.assertNotIn("SECRET-SERIAL-001", detail.content.decode("utf-8"))

        units = portal.get(
            f"/api/portal/projects/{self.project.code}/deliveries/"
            f"{self.delivery.id}/units/",
        )
        self.assertEqual(units.status_code, 200, units.content)
        self.assertEqual(len(units.json()), 1)
        self.assertNotIn("serial_number", units.json()[0])
        self.assertNotIn("SECRET-SERIAL-001", units.content.decode("utf-8"))

        # Delivery from another project is not reachable via this project's URL.
        self.assertEqual(portal.get(
            f"/api/portal/projects/{self.project.code}/deliveries/"
            f"{self.other_delivery.id}/",
        ).status_code, 404)
        self.assertEqual(portal.get(
            f"/api/portal/projects/{self.project.code}/deliveries/"
            f"{self.other_delivery.id}/units/",
        ).status_code, 404)

    def test_portal_delivery_endpoints_are_get_only(self):
        portal = self.portal_api(self.client_a)
        url = f"/api/portal/projects/{self.project.code}/deliveries/"
        for method in ("post", "put", "patch", "delete"):
            r = getattr(portal, method)(url, {}, format="json")
            self.assertEqual(r.status_code, 405, method)

    def test_draft_project_and_foreign_client_hidden(self):
        portal = self.portal_api(self.client_a)
        self.project.status = Project.Status.DRAFT
        self.project.save(update_fields=["status"])
        for suffix in (
            "deliveries/",
            f"deliveries/{self.delivery.id}/",
            f"deliveries/{self.delivery.id}/units/",
        ):
            r = portal.get(
                f"/api/portal/projects/{self.project.code}/{suffix}",
            )
            self.assertEqual(r.status_code, 404, suffix)
        self.project.status = Project.Status.PUBLISHED
        self.project.save(update_fields=["status"])
        self.assertEqual(portal.get(
            f"/api/portal/projects/{self.project.code}/deliveries/",
        ).status_code, 200)

        # Another client in the same tenant cannot see client1's project.
        foreign_client = self.portal_api(self.client_other)
        self.assertEqual(foreign_client.get(
            f"/api/portal/projects/{self.project.code}/deliveries/",
        ).status_code, 404)
        # Client from another tenant also blocked.
        foreign_tenant_client = self.portal_api(self.client_other_tenant)
        self.assertEqual(foreign_tenant_client.get(
            f"/api/portal/projects/{self.project.code}/deliveries/",
        ).status_code, 404)

    def test_internal_and_anonymous_cannot_use_portal_delivery_endpoints(self):
        url = f"/api/portal/projects/{self.project.code}/deliveries/"
        self.assertEqual(self.api(self.writer).get(url).status_code, 403)
        self.assertIn(APIClient().get(url).status_code, (401, 403))

    def test_portal_project_detail_document_and_delivery_privacy(self):
        # PM-12: portal counts only client-visible published documents.
        from apps.projects.models import Document
        Document.objects.create(
            project=self.project, name="client visible",
            visibility=Document.Visibility.CLIENT,
            status=Document.Status.PUBLISHED,
        )
        Document.objects.create(
            project=self.project, name="internal only",
            visibility=Document.Visibility.INTERNAL,
            status=Document.Status.PUBLISHED,
        )
        portal = self.portal_api(self.client_a)
        detail = portal.get(f"/api/portal/projects/{self.project.code}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["documents_count"], 1)
        docs = portal.get(f"/api/portal/projects/{self.project.code}/documents/")
        self.assertEqual(docs.status_code, 200)
        self.assertEqual([d["name"] for d in docs.json()], ["client visible"])
