"""چک محدودیت‌های پلن"""
from rest_framework.exceptions import PermissionDenied


def get_plan(tenant):
    """پلن Tenant یا None اگر پلن ندارد"""
    if not tenant:
        return None
    return tenant.plan


def _check(tenant, current_count, max_value, field_name, message):
    """خروجی: (allowed, msg)"""
    if max_value is None:
        return True, None
    if current_count >= max_value:
        return False, f"محدودیت پلن: حداکثر {max_value} {message}"
    return True, None


def check_user_limit(tenant):
    """آیا کاربر می‌تواند به تیم اضافه شود؟"""
    plan = get_plan(tenant)
    if not plan:
        return True, None
    current = tenant.users.count() if tenant else 0
    return _check(tenant, current, plan.max_users, 'users', 'کاربر')


def check_lead_limit(tenant):
    """آیا می‌توان سرنخ جدید ساخت؟"""
    from apps.crm.models import Lead
    plan = get_plan(tenant)
    if not plan:
        return True, None
    current = Lead.objects.filter(tenant=tenant).count()
    return _check(tenant, current, plan.max_leads, 'leads', 'سرنخ')


def enforce_lead_limit(tenant):
    """اگر به محدودیت رسیده باشد، PermissionDenied می‌دهد"""
    allowed, msg = check_lead_limit(tenant)
    if not allowed:
        raise PermissionDenied(msg)


def enforce_user_limit(tenant):
    """اگر به محدودیت کاربر رسیده باشد، PermissionDenied می‌دهد"""
    allowed, msg = check_user_limit(tenant)
    if not allowed:
        raise PermissionDenied(msg)


def has_feature(tenant, feature_key):
    """آیا پلن این قابلیت را دارد؟"""
    plan = get_plan(tenant)
    if not plan:
        return False
    return bool(plan.features.get(feature_key, False))