"""
Invitation Limit Tests — Plan Limits on Invitations
===================================================
تست‌های محدودیت دعوت‌نامه بر اساس پلن.

اجرا:
    python manage.py test core.test_invitations -v 2
"""
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from core.models import Tenant, User, Plan, Invitation


def _make_user(email, username, tenant=None, is_superuser=False):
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
class InvitationLimitTests(TestCase):
    def setUp(self):
        self.tenant = Tenant.objects.create(name="Company A")
        self.user = _make_user("admin@test.local", "admin", tenant=self.tenant, is_superuser=True)
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_invitation_blocked_at_user_limit(self):
        """اگر به سقف کاربر رسیده‌ایم، دعوت‌نامه جدید مسدود شود"""
        plan = Plan.objects.create(slug='free', name='رایگان', max_users=1)
        self.tenant.plan = plan
        self.tenant.save()

        # الان ۱ کاربر داریم (self.user) → به سقف رسیده
        r = self.client.post('/api/invitations/', {'email': 'new@test.local'})
        self.assertEqual(r.status_code, 403, f"Expected 403, got {r.status_code}: {r.content}")

    def test_invitation_blocked_by_pending_invitation(self):
        """اگر کاربر + دعوت معلق به سقف رسیده، دعوت جدید مسدود شود"""
        plan = Plan.objects.create(slug='free', name='رایگان', max_users=2)
        self.tenant.plan = plan
        self.tenant.save()

        # ۱ کاربر + ۱ دعوت معلق
        Invitation.objects.create(
            email='pending@test.local',
            tenant=self.tenant,
            invited_by=self.user,
            code='pending-code-123',
        )

        r = self.client.post('/api/invitations/', {'email': 'new@test.local'})
        self.assertEqual(r.status_code, 403, f"Expected 403, got {r.status_code}: {r.content}")

    def test_invitation_allowed_within_limit(self):
        """اگر جا داریم، دعوت‌نامه ساخته شود"""
        plan = Plan.objects.create(slug='free', name='رایگان', max_users=5)
        self.tenant.plan = plan
        self.tenant.save()

        r = self.client.post('/api/invitations/', {'email': 'new@test.local'})
        self.assertEqual(r.status_code, 201, f"Failed: {r.content}")

    def test_invitation_allowed_without_plan(self):
        """اگر پلن نداریم، محدودیتی نیست"""
        self.tenant.plan = None
        self.tenant.save()

        r = self.client.post('/api/invitations/', {'email': 'new@test.local'})
        self.assertEqual(r.status_code, 201, f"Failed: {r.content}")