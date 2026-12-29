"""Tests for the standard role catalog and the role-aware overview endpoint."""
import io
from datetime import timedelta
from decimal import Decimal

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from core.models import Client, CurrencyRate, Role, Tenant, User
from core.role_catalog import DEFAULT_ROLES, STANDARD_ROLES, ensure_standard_roles
from apps.projects.models import (
    Document, MeetingRequest, Milestone, Payment, ProcurementItem,
    Project, Ticket,
)
from apps.crm.models import Activity, Lead


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class StandardRoleCatalogTests(TestCase):
    def test_new_tenant_gets_full_standard_role_list(self):
        tenant = Tenant.objects.create(name='Catalog Co')
        codes = set(tenant.roles.values_list('code', flat=True))
        expected = {r['code'] for r in STANDARD_ROLES if not r['portal_only']}
        self.assertEqual(codes, expected)
        self.assertEqual(len(DEFAULT_ROLES), 15)
        # legacy / removed codes are not seeded
        self.assertNotIn('PCU', codes)
        self.assertNotIn('client', codes)

    def test_home_view_and_description_are_populated(self):
        tenant = Tenant.objects.create(name='Catalog Co 2')
        pm = tenant.roles.get(code='project_manager')
        self.assertEqual(pm.home_view, 'delivery')
        self.assertTrue(pm.description)
        self.assertTrue(pm.is_system)
        acct = tenant.roles.get(code='accountant')
        self.assertTrue(acct.can_view_all_money)
        self.assertFalse(acct.can_create_project)
        designer = tenant.roles.get(code='design_engineer')
        self.assertEqual(designer.home_view, 'design')
        self.assertTrue(designer.can_view_all_projects)
        self.assertFalse(designer.can_view_all_money)

    def test_ensure_standard_roles_merges_legacy_pcu_into_planner(self):
        tenant = Tenant.objects.create(name='Legacy Co')
        tenant.roles.filter(code='planner').delete()
        legacy = Role.objects.create(
            tenant=tenant, code='PCU', name='PCU', can_view_all_projects=True,
        )
        user = User.objects.create_user(
            username='pcu-user', email='pcu@test.local', password='x',
            tenant=tenant, role=legacy,
        )
        ensure_standard_roles(tenant)
        self.assertFalse(Role.objects.filter(tenant=tenant, code='PCU').exists())
        user.refresh_from_db()
        self.assertEqual(user.role.code, 'planner')
        self.assertEqual(user.role.home_view, 'planning')
        self.assertTrue(user.role.can_create_project)

    def test_ensure_standard_roles_is_idempotent(self):
        tenant = Tenant.objects.create(name='Idem Co')
        ensure_standard_roles(tenant)
        ensure_standard_roles(tenant)
        self.assertEqual(
            Role.objects.filter(tenant=tenant, code='project_manager').count(), 1,
        )

    def test_ensure_updates_client_role_only_when_present(self):
        tenant = Tenant.objects.create(name='Portal Co')
        self.assertFalse(Role.objects.filter(tenant=tenant, code='client').exists())
        ensure_standard_roles(tenant)
        self.assertFalse(Role.objects.filter(tenant=tenant, code='client').exists())
        Role.objects.create(tenant=tenant, code='client', name='old')
        ensure_standard_roles(tenant)
        client_role = Role.objects.get(tenant=tenant, code='client')
        self.assertEqual(client_role.home_view, 'portal')

    def test_seed_roles_command_runs(self):
        Tenant.objects.create(name='Cmd Co')
        out = io.StringIO()
        call_command('seed_roles', stdout=out)
        self.assertIn('Done', out.getvalue())


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class OverviewEndpointTests(TestCase):
    def setUp(self):
        self.tenant = Tenant.objects.create(name='Overview Co')
        self.other_tenant = Tenant.objects.create(name='Other Co')
        self.admin = User.objects.create_user(
            username='ov-admin', email='ov-admin@test.local', password='x',
            tenant=self.tenant, is_superuser=True, is_staff=True,
        )
        self.roles = {r.code: r for r in self.tenant.roles.all()}

        self.client_obj = Client.objects.create(
            tenant=self.tenant, email='client@test.local', full_name='Client One',
            company_name='Client Co',
        )
        self.project = Project.objects.create(
            tenant=self.tenant, code='P-100', name='Solar One',
            client=self.client_obj, created_by=self.admin,
            e_progress=40, p_progress=30, c_progress=20, f_progress=10,
            status=Project.Status.PENDING_PM,
        )
        other_client = Client.objects.create(
            tenant=self.other_tenant, email='client2@test.local', full_name='Other',
        )
        self.other_project = Project.objects.create(
            tenant=self.other_tenant, code='X-1', name='Secret Project',
            client=other_client, created_by=self.admin, e_progress=99,
        )
        today = timezone.localdate()
        Milestone.objects.create(
            project=self.project, name='Design freeze', weight=Decimal('60'),
            progress=50, due_date=today + timedelta(days=5),
        )
        Milestone.objects.create(
            project=self.project, name='Site start', weight=Decimal('40'),
            progress=10, due_date=today - timedelta(days=3),
        )
        Milestone.objects.create(
            project=self.other_project, name='Hidden milestone', weight=Decimal('50'),
            due_date=today - timedelta(days=1),
        )
        ProcurementItem.objects.create(
            project=self.project, name='Inverter', status=ProcurementItem.Status.PO_ISSUED,
            expected_delivery=today - timedelta(days=2),
        )
        ProcurementItem.objects.create(
            project=self.other_project, name='Hidden item', status=ProcurementItem.Status.PO_ISSUED,
        )
        Ticket.objects.create(
            project=self.project, subject='Internal issue',
            source=Ticket.Source.INTERNAL, created_by=self.admin,
        )
        Ticket.objects.create(
            project=self.project, subject='Client issue',
            source=Ticket.Source.CLIENT, created_by_client=self.client_obj,
        )
        MeetingRequest.objects.create(
            project=self.project, purpose='Kickoff',
            proposed_date=timezone.now() + timedelta(days=1),
            requested_by_client=self.client_obj,
        )
        Document.objects.create(
            project=self.project, name='Single line diagram',
            discipline='electrical', status='submitted',
        )
        Payment.objects.create(
            project=self.project, amount=Decimal('1000000'), currency='IRR',
            due_date=today + timedelta(days=10), status=Payment.Status.PENDING,
        )
        CurrencyRate.objects.create(
            tenant=self.tenant, usd_free=Decimal('90000'), usd_exchange=Decimal('85000'),
        )
        lead = Lead.objects.create(
            tenant=self.tenant, title='Big lead', contact_name='Ali', phone='0912',
        )
        Activity.objects.create(lead=lead, description='Follow up', activity_type='call')
        self.lead = lead

    def _user(self, code):
        return User.objects.create_user(
            username=f'u-{code}', email=f'{code}@test.local', password='x',
            tenant=self.tenant, role=self.roles[code],
        )

    def _get(self, user):
        api = APIClient()
        api.force_authenticate(user=user)
        res = api.get('/api/me/overview/')
        self.assertEqual(res.status_code, 200, res.content[:300])
        return res.data

    def test_project_manager_overview(self):
        data = self._get(self._user('project_manager'))
        self.assertEqual(data['view'], 'delivery')
        self.assertEqual(data['role']['code'], 'project_manager')
        self.assertTrue(data['role']['description'])
        stats = data['stats']
        self.assertEqual(stats['projects_total'], 1)
        self.assertNotIn('Secret Project', str(data))
        self.assertEqual(stats['milestones_upcoming'], 1)
        self.assertEqual(stats['milestones_overdue'], 1)
        self.assertEqual(stats['procurement_delayed'], 1)
        self.assertEqual(stats['tasks_open'], 1)
        self.assertEqual(stats['leads_total'], 1)
        # PM can communicate with client -> client ticket/meeting visible
        self.assertEqual(stats['tickets_active'], 2)
        self.assertEqual(stats['meetings_pending'], 1)
        # PM has pending approval action on pending_pm project
        self.assertEqual(len(data['sections']['approvals']), 1)
        # no money / audit / team sections without flags
        self.assertNotIn('payments', data['sections'])
        self.assertNotIn('audit', data['sections'])
        self.assertNotIn('team', data['sections'])
        self.assertNotIn('payments_total', stats)

    def test_design_engineer_sees_no_leads_client_tickets_or_money(self):
        data = self._get(self._user('design_engineer'))
        self.assertEqual(data['view'], 'design')
        sections = data['sections']
        self.assertNotIn('leads', sections)
        self.assertNotIn('payments', sections)
        self.assertNotIn('audit', sections)
        self.assertNotIn('team', sections)
        stats = data['stats']
        self.assertNotIn('leads_total', stats)
        # client-origin ticket/meeting hidden without communicate flag
        self.assertEqual(stats['tickets_active'], 1)
        self.assertEqual(stats['meetings_pending'], 0)
        self.assertEqual(len(sections['documents']), 1)

    def test_accountant_sees_money_but_no_leads_or_audit(self):
        data = self._get(self._user('accountant'))
        self.assertEqual(data['view'], 'finance')
        sections = data['sections']
        self.assertIn('payments', sections)
        self.assertIn('currency', sections)
        self.assertEqual(data['stats']['payments_pending'], 1)
        self.assertNotIn('leads', sections)
        self.assertNotIn('audit', sections)
        self.assertNotIn('team', sections)
        self.assertNotIn('leads_total', data['stats'])

    def test_pmo_sees_audit_but_not_money_or_team(self):
        data = self._get(self._user('pmo'))
        self.assertEqual(data['view'], 'governance')
        sections = data['sections']
        self.assertIn('audit', sections)
        self.assertNotIn('payments', sections)
        self.assertNotIn('team', sections)
        # GOV preset includes audit + create/edit project flags, but never
        # exposes money or team management.
        self.assertNotIn('payments_total', data['stats'])

    def test_ceo_sees_everything_including_team_money_audit(self):
        data = self._get(self._user('ceo'))
        self.assertEqual(data['view'], 'executive')
        sections = data['sections']
        for key in ('projects', 'payments', 'currency', 'leads', 'audit', 'team'):
            self.assertIn(key, sections, key)
        self.assertEqual(data['stats']['team_users'], 2)

    def test_me_exposes_role_home_and_description(self):
        api = APIClient()
        api.force_authenticate(user=self._user('procurement'))
        res = api.get('/api/me/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['role_home'], 'procurement')
        self.assertTrue(res.data['role_description'])

    def test_overview_requires_auth(self):
        res = APIClient().get('/api/me/overview/')
        self.assertIn(res.status_code, (401, 403))

    def test_branding_exposes_and_updates_location(self):
        api = APIClient()
        api.force_authenticate(user=self._user('ceo'))
        res = api.patch('/api/tenant/branding/', {
            'city': 'تهران', 'latitude': '35.6892', 'longitude': '51.3890',
            'timezone': 'Asia/Tehran',
        }, format='json')
        self.assertEqual(res.status_code, 200, res.content[:300])
        self.assertEqual(res.data['city'], 'تهران')
        self.assertEqual(res.data['timezone'], 'Asia/Tehran')
        res2 = api.get('/api/tenant/branding/')
        self.assertEqual(res2.data['city'], 'تهران')

        api2 = APIClient()
        api2.force_authenticate(user=self._user('design_engineer'))
        res3 = api2.patch('/api/tenant/branding/', {'city': 'شیراز'}, format='json')
        self.assertEqual(res3.status_code, 403)
