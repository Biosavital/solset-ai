"""Lead permission tests"""
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from core.models import Tenant, Role, User
from apps.crm.models import Lead


def _mk(email, username, tenant, role=None, superuser=False):
    u = User(email=email, username=username, tenant=tenant, role=role,
             is_superuser=superuser, is_staff=superuser)
    u.set_password("x")
    u.save()
    return u


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class LeadPermissionTests(TestCase):
    def setUp(self):
        self.tenant = Tenant.objects.create(code="T1", name="T1")
        
        # Signal auto-creates default roles on Tenant creation.
        # Use update_or_create to avoid IntegrityError.
        self.role_sales, _ = Role.objects.update_or_create(
            tenant=self.tenant, code="sales",
            defaults={
                "name": "Sales",
                "can_create_project": True,
                "can_edit_project": True,
                "can_view_all_projects": True,
            },
        )
        self.role_accountant, _ = Role.objects.update_or_create(
            tenant=self.tenant, code="accountant",
            defaults={
                "name": "Accountant",
                "can_view_all_projects": True,
                "can_view_all_money": True,
            },
        )
        self.role_other, _ = Role.objects.update_or_create(
            tenant=self.tenant, code="other",
            defaults={
                "name": "Other",
                "can_view_all_projects": True,
            },
        )
        
        self.sales = _mk("sales@t.local", "sales", self.tenant, self.role_sales)
        self.accountant = _mk("acc@t.local", "acc", self.tenant, self.role_accountant)
        self.other = _mk("other@t.local", "other", self.tenant, self.role_other)
        self.superuser = _mk("super@t.local", "super", self.tenant, None, superuser=True)
        
        Lead.objects.create(
            title="Sales Lead", contact_name="C1", phone="09120000001",
            tenant=self.tenant, owner=self.sales,
        )
        Lead.objects.create(
            title="Other Lead", contact_name="C2", phone="09120000002",
            tenant=self.tenant, owner=self.other,
        )
        self.client = APIClient()
    
    def test_sales_sees_all(self):
        self.client.force_authenticate(user=self.sales)
        r = self.client.get("/api/crm/leads/?all=true")
        titles = [l["title"] for l in r.json()]
        self.assertIn("Sales Lead", titles)
        self.assertIn("Other Lead", titles)
    
    def test_accountant_sees_none(self):
        self.client.force_authenticate(user=self.accountant)
        r = self.client.get("/api/crm/leads/?all=true")
        # Accountant has no leads, no create/edit perms → sees only own leads = empty
        self.assertEqual(r.json(), [])
    
    def test_other_sees_own_only(self):
        self.client.force_authenticate(user=self.other)
        r = self.client.get("/api/crm/leads/?all=true")
        titles = [l["title"] for l in r.json()]
        self.assertIn("Other Lead", titles)
        self.assertNotIn("Sales Lead", titles)
    
    def test_superuser_sees_all(self):
        self.client.force_authenticate(user=self.superuser)
        r = self.client.get("/api/crm/leads/?all=true")
        titles = [l["title"] for l in r.json()]
        self.assertIn("Sales Lead", titles)
        self.assertIn("Other Lead", titles)