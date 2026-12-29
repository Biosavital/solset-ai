"""
Tenant Isolation Tests for apps/crm
====================================
تست‌های امنیت چندمستأجری — هر Tenant فقط داده خودش را ببیند.

اجرا:
    python manage.py test apps.crm.tests -v 2
"""
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from rest_framework import status

from core.models import Tenant, User
from apps.crm.models import Lead


def _make_user(email, username, tenant=None, is_superuser=False):
    """ساخت کاربر بدون وابستگی به custom UserManager."""
    u = User(
        email=email,
        username=username,
        tenant=tenant,
        is_superuser=is_superuser,
        is_staff=is_superuser,
    )
    u.set_password("Test@12345")
    u.save()
    return u


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class BaseTestCase(TestCase):
    
    def setUp(self):
        self.tenant_a = Tenant.objects.create(name="Company A")
        self.tenant_b = Tenant.objects.create(name="Company B")

        self.user_a = _make_user("user_a@test.local", "user_a", tenant=self.tenant_a)
        self.user_b = _make_user("user_b@test.local", "user_b", tenant=self.tenant_b)
        self.superuser = _make_user("super@test.local", "super", is_superuser=True)
        self.orphan = _make_user("orphan@test.local", "orphan", tenant=None)

        self.lead_a = Lead.objects.create(
            title="Lead A",
            contact_name="Contact A",
            phone="09120000001",
            tenant=self.tenant_a,
            owner=self.user_a,
        )
        self.lead_b = Lead.objects.create(
            title="Lead B",
            contact_name="Contact B",
            phone="09120000002",
            tenant=self.tenant_b,
            owner=self.user_b,
        )

        self.client = APIClient()

    def as_user(self, user):
        self.client.force_authenticate(user=user)
        return self.client


# ─────────────────────────────────────────────────────────────────
# T1 — List isolation
# ─────────────────────────────────────────────────────────────────
class LeadListIsolationTests(BaseTestCase):
    def test_user_a_only_sees_tenant_a_leads(self):
        self.as_user(self.user_a)
        r = self.client.get("/api/crm/leads/?all=true")
        self.assertEqual(r.status_code, 200)
        titles = [lead["title"] for lead in r.json()]
        self.assertIn("Lead A", titles)
        self.assertNotIn("Lead B", titles)

    def test_user_b_only_sees_tenant_b_leads(self):
        self.as_user(self.user_b)
        r = self.client.get("/api/crm/leads/?all=true")
        titles = [lead["title"] for lead in r.json()]
        self.assertIn("Lead B", titles)
        self.assertNotIn("Lead A", titles)

    def test_superuser_sees_all_leads(self):
        self.as_user(self.superuser)
        r = self.client.get("/api/crm/leads/?all=true")
        titles = [lead["title"] for lead in r.json()]
        self.assertIn("Lead A", titles)
        self.assertIn("Lead B", titles)

    def test_orphan_user_sees_nothing(self):
        self.as_user(self.orphan)
        r = self.client.get("/api/crm/leads/?all=true")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [])


# ─────────────────────────────────────────────────────────────────
# T2 — Retrieve isolation
# ─────────────────────────────────────────────────────────────────
class LeadRetrieveIsolationTests(BaseTestCase):
    def test_user_a_retrieves_own_lead(self):
        self.as_user(self.user_a)
        r = self.client.get(f"/api/crm/leads/{self.lead_a.id}/")
        self.assertEqual(r.status_code, 200)

    def test_user_a_cannot_retrieve_tenant_b_lead(self):
        self.as_user(self.user_a)
        r = self.client.get(f"/api/crm/leads/{self.lead_b.id}/")
        self.assertEqual(r.status_code, 404)


# ─────────────────────────────────────────────────────────────────
# T3 — Create (tenant forced to user's tenant)
# ─────────────────────────────────────────────────────────────────
class LeadCreateTests(BaseTestCase):
    def test_create_lead_sets_owner_and_tenant(self):
        self.as_user(self.user_a)
        r = self.client.post("/api/crm/leads/", {
            "title": "New Lead",
            "contact_name": "X",
            "phone": "09120000999",
        })
        self.assertEqual(r.status_code, 201, f"Failed: {r.content}")
        created = Lead.objects.get(id=r.json()["id"])
        self.assertEqual(created.tenant_id, self.tenant_a.id)
        self.assertEqual(created.owner_id, self.user_a.id)

    def test_create_cannot_escape_own_tenant(self):
        """تلاش برای تزریق tenant_b — باید نادیده گرفته یا رد شود."""
        self.as_user(self.user_a)
        r = self.client.post("/api/crm/leads/", {
            "title": "Inject",
            "contact_name": "X",
            "phone": "09120000999",
            "tenant": self.tenant_b.id,
        })
        if r.status_code == 201:
            created = Lead.objects.get(id=r.json()["id"])
            self.assertEqual(
                created.tenant_id, self.tenant_a.id,
                "❌ TENANT ESCAPE — Lead در tenant اشتباه ساخته شد!",
            )
        else:
            self.assertIn(r.status_code, (400, 403))


# ─────────────────────────────────────────────────────────────────
# T4 — Update / Delete isolation
# ─────────────────────────────────────────────────────────────────
class LeadUpdateDeleteIsolationTests(BaseTestCase):
    def test_user_a_cannot_update_lead_b(self):
        self.as_user(self.user_a)
        r = self.client.patch(f"/api/crm/leads/{self.lead_b.id}/", {"title": "Hacked"})
        self.assertEqual(r.status_code, 404)
        self.lead_b.refresh_from_db()
        self.assertEqual(self.lead_b.title, "Lead B")

    def test_user_a_cannot_delete_lead_b(self):
        self.as_user(self.user_a)
        r = self.client.delete(f"/api/crm/leads/{self.lead_b.id}/")
        self.assertEqual(r.status_code, 404)
        self.assertTrue(Lead.objects.filter(id=self.lead_b.id).exists())

    def test_user_a_can_update_own_lead(self):
        self.as_user(self.user_a)
        r = self.client.patch(f"/api/crm/leads/{self.lead_a.id}/", {"title": "Updated A"})
        self.assertEqual(r.status_code, 200)


# ─────────────────────────────────────────────────────────────────
# T5 — Activities isolation (nested under lead)
# ─────────────────────────────────────────────────────────────────
class ActivityIsolationTests(BaseTestCase):
    def test_user_a_cannot_list_activities_of_tenant_b_lead(self):
        self.as_user(self.user_a)
        r = self.client.get(f"/api/crm/leads/{self.lead_b.id}/activities/")
        self.assertEqual(r.status_code, 404)

    def test_user_a_cannot_post_activity_on_tenant_b_lead(self):
        self.as_user(self.user_a)
        r = self.client.post(
            f"/api/crm/leads/{self.lead_b.id}/activities/",
            {"title": "X"},
        )
        self.assertEqual(r.status_code, 404)

    def test_user_a_can_create_and_list_own_lead_activities(self):
        self.as_user(self.user_a)
        create_r = self.client.post(
            f"/api/crm/leads/{self.lead_a.id}/activities/",
            {"description": "Activity A"},
        )
        self.assertEqual(create_r.status_code, 201, f"Setup failed: {create_r.content}")

        list_r = self.client.get(f"/api/crm/leads/{self.lead_a.id}/activities/")
        self.assertEqual(list_r.status_code, 200)
        descriptions = [a["description"] for a in list_r.json()]
        self.assertIn("Activity A", descriptions
         )
        


# ─────────────────────────────────────────────────────────────────
# T6 — ProjectLogs isolation (nested under lead)
# ─────────────────────────────────────────────────────────────────
class ProjectLogIsolationTests(BaseTestCase):
    def test_user_a_cannot_list_logs_of_tenant_b_lead(self):
        self.as_user(self.user_a)
        r = self.client.get(f"/api/crm/leads/{self.lead_b.id}/logs/")
        self.assertEqual(r.status_code, 404)


# ─────────────────────────────────────────────────────────────────
# T7 — Anonymous access blocked
# ─────────────────────────────────────────────────────────────────
class AnonymousAccessTests(BaseTestCase):
    def test_anonymous_cannot_list_leads(self):
        r = self.client.get("/api/crm/leads/")
        self.assertIn(r.status_code, (401, 403))

    def test_anonymous_cannot_retrieve_lead(self):
        r = self.client.get(f"/api/crm/leads/{self.lead_a.id}/")
        self.assertIn(r.status_code, (401, 403))

    def test_anonymous_cannot_create_lead(self):
        r = self.client.post("/api/crm/leads/", {
            "title": "Anon",
            "contact_name": "Anon",
            "phone": "09120000000",
        })
        self.assertIn(r.status_code, (401, 403))



# ─────────────────────────────────────────────────────────────────
# T8 — Plan limit enforcement
# ─────────────────────────────────────────────────────────────────
class PlanLimitTests(BaseTestCase):
    def test_free_plan_blocks_lead_over_limit(self):
        from core.models import Plan
        free = Plan.objects.create(
            slug='free', name='رایگان', max_leads=2,
        )
        self.tenant_a.plan = free
        self.tenant_a.save()

        # ۱ سرنخ داریم (lead_a). یکی اضافه می‌کنیم → ۲ (به سقف رسید)
        Lead.objects.create(
            title='Lead A2', contact_name='X',
            phone='09120000003',
            tenant=self.tenant_a, owner=self.user_a,
        )

        self.as_user(self.user_a)
        r = self.client.post('/api/crm/leads/', {
            'title': 'Lead A3',
            'contact_name': 'X',
            'phone': '09120000004',
        })
        self.assertEqual(r.status_code, 403, f"Expected 403, got {r.status_code}: {r.content}")

    def test_free_plan_allows_within_limit(self):
        from core.models import Plan
        free = Plan.objects.create(
            slug='free', name='رایگان', max_leads=10,
        )
        self.tenant_a.plan = free
        self.tenant_a.save()

        self.as_user(self.user_a)
        r = self.client.post('/api/crm/leads/', {
            'title': 'Within Limit',
            'contact_name': 'X',
            'phone': '09120000099',
        })
        self.assertEqual(r.status_code, 201, f"Failed: {r.content}")

    def test_null_max_leads_is_unlimited(self):
        from core.models import Plan
        unlimited = Plan.objects.create(
            slug='unlimited', name='نامحدود', max_leads=None,
        )
        self.tenant_a.plan = unlimited
        self.tenant_a.save()

        for i in range(10):
            Lead.objects.create(
                title=f'Lead {i}', contact_name='X',
                phone=f'09120000{i:03d}',
                tenant=self.tenant_a, owner=self.user_a,
            )

        self.as_user(self.user_a)
        r = self.client.post('/api/crm/leads/', {
            'title': 'Still Allowed',
            'contact_name': 'X',
            'phone': '09129999999',
        })
        self.assertEqual(r.status_code, 201, f"Failed: {r.content}")

    def test_no_plan_allows_anything(self):
        """اگر Tenant پلن ندارد، محدودیتی نیست."""
        self.tenant_a.plan = None
        self.tenant_a.save()

        self.as_user(self.user_a)
        r = self.client.post('/api/crm/leads/', {
            'title': 'No Plan',
            'contact_name': 'X',
            'phone': '09128888888',
        })
        self.assertEqual(r.status_code, 201)