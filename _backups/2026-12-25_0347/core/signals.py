from django.db.models.signals import post_save, pre_delete
from django.dispatch import receiver

from .models import Tenant, Role, Client, Invitation
from .request_context import get_current_request
from .audit import log_audit
from apps.crm.models import Lead, Activity


DEFAULT_ROLES = [
    {
        'code': 'ceo', 'name': 'مدیرعامل',
        'description': 'دسترسی کامل به همه بخش‌ها',
        'can_view_all_projects': True, 'can_create_project': True,
        'can_edit_project': True, 'can_delete_project': True,
        'can_communicate_with_client': True, 'can_invite_client': True,
        'can_manage_users': True, 'can_manage_roles': True,
        'can_view_audit_log': True, 'can_view_all_money': True,
        'is_system': True, 'order': 1,
    },
    {
        'code': 'project_director', 'name': 'مدیر طرح',
        'description': 'مدیریت پروژه‌های تخصیص یافته',
        'can_view_all_projects': True, 'can_create_project': True,
        'can_edit_project': True, 'can_delete_project': False,
        'can_communicate_with_client': True, 'can_invite_client': True,
        'can_manage_users': False, 'can_manage_roles': False,
        'can_view_audit_log': False, 'can_view_all_money': False,
        'is_system': False, 'order': 2,
    },
    {
        'code': 'project_manager', 'name': 'مدیر پروژه',
        'description': 'مدیریت پروژه و ارتباط با کارفرما',
        'can_view_all_projects': True, 'can_create_project': True,
        'can_edit_project': True, 'can_delete_project': False,
        'can_communicate_with_client': True, 'can_invite_client': True,
        'can_manage_users': False, 'can_manage_roles': False,
        'can_view_audit_log': False, 'can_view_all_money': False,
        'is_system': True, 'order': 3,
    },
    {
        'code': 'site_supervisor', 'name': 'سرپرست کارگاه',
        'description': 'نظارت بر اجرای پروژه در کارگاه',
        'can_view_all_projects': True, 'can_create_project': False,
        'can_edit_project': False, 'can_delete_project': False,
        'can_communicate_with_client': False, 'can_invite_client': False,
        'can_manage_users': False, 'can_manage_roles': False,
        'can_view_audit_log': False, 'can_view_all_money': False,
        'is_system': False, 'order': 4,
    },
    {
        'code': 'design_engineer', 'name': 'مهندس طراح',
        'description': 'طراحی فنی پروژه‌ها',
        'can_view_all_projects': True, 'can_create_project': False,
        'can_edit_project': False, 'can_delete_project': False,
        'can_communicate_with_client': False, 'can_invite_client': False,
        'can_manage_users': False, 'can_manage_roles': False,
        'can_view_audit_log': False, 'can_view_all_money': False,
        'is_system': False, 'order': 5,
    },
    {
        'code': 'procurement', 'name': 'کارشناس تدارکات',
        'description': 'تأمین اقلام و تجهیزات',
        'can_view_all_projects': True, 'can_create_project': False,
        'can_edit_project': False, 'can_delete_project': False,
        'can_communicate_with_client': False, 'can_invite_client': False,
        'can_manage_users': False, 'can_manage_roles': False,
        'can_view_audit_log': False, 'can_view_all_money': False,
        'is_system': False, 'order': 6,
    },
    {
        'code': 'hse', 'name': 'افسر HSE',
        'description': 'بهداشت، ایمنی و محیط زیست',
        'can_view_all_projects': True, 'can_create_project': False,
        'can_edit_project': False, 'can_delete_project': False,
        'can_communicate_with_client': False, 'can_invite_client': False,
        'can_manage_users': False, 'can_manage_roles': False,
        'can_view_audit_log': False, 'can_view_all_money': False,
        'is_system': False, 'order': 7,
    },
    {
        'code': 'qc', 'name': 'کنترل کیفیت',
        'description': 'کنترل کیفیت پروژه‌ها',
        'can_view_all_projects': True, 'can_create_project': False,
        'can_edit_project': False, 'can_delete_project': False,
        'can_communicate_with_client': False, 'can_invite_client': False,
        'can_manage_users': False, 'can_manage_roles': False,
        'can_view_audit_log': False, 'can_view_all_money': False,
        'is_system': False, 'order': 8,
    },
    {
        'code': 'accountant', 'name': 'حسابدار',
        'description': 'امور مالی و حسابداری',
        'can_view_all_projects': True, 'can_create_project': False,
        'can_edit_project': False, 'can_delete_project': False,
        'can_communicate_with_client': False, 'can_invite_client': False,
        'can_manage_users': False, 'can_manage_roles': False,
        'can_view_audit_log': False, 'can_view_all_money': True,
        'is_system': False, 'order': 9,
    },
    {
        'code': 'sales', 'name': 'کارشناس فروش',
        'description': 'پیگیری سرنخ‌ها و فروش',
        'can_view_all_projects': True, 'can_create_project': True,
        'can_edit_project': True, 'can_delete_project': False,
        'can_communicate_with_client': False, 'can_invite_client': False,
        'can_manage_users': False, 'can_manage_roles': False,
        'can_view_audit_log': False, 'can_view_all_money': False,
        'is_system': False, 'order': 10,
    },
    {
        'code': 'other', 'name': 'سایر',
        'description': 'دسترسی محدود',
        'can_view_all_projects': True, 'can_create_project': False,
        'can_edit_project': False, 'can_delete_project': False,
        'can_communicate_with_client': False, 'can_invite_client': False,
        'can_manage_users': False, 'can_manage_roles': False,
        'can_view_audit_log': False, 'can_view_all_money': False,
        'is_system': True, 'order': 99,
    },
]


@receiver(post_save, sender=Tenant)
def create_default_roles_for_new_tenant(sender, instance, created, **kwargs):
    if not created:
        return
    for role_data in DEFAULT_ROLES:
        data = {k: v for k, v in role_data.items() if k != 'code'}
        Role.objects.get_or_create(
            tenant=instance,
            code=role_data['code'],
            defaults=data,
        )


def _log_crud(action, instance, model_name, object_code, classification):
    request = get_current_request()
    tenant = getattr(instance, 'tenant', None)
    if tenant is None and hasattr(instance, 'lead'):
        try:
            tenant = instance.lead.tenant
        except Exception:
            tenant = None

    log_audit(
        request=request,
        action=action,
        model_name=model_name,
        object_id=instance.pk,
        object_code=object_code,
        classification=classification,
        tenant=tenant,
    )


# ===== Client =====

@receiver(post_save, sender=Client)
def log_client_save(sender, instance, created, **kwargs):
    if kwargs.get('raw'):
        return
    _log_crud(
        'create' if created else 'update',
        instance, 'Client', instance.email, 'confidential',
    )


@receiver(pre_delete, sender=Client)
def log_client_delete(sender, instance, **kwargs):
    _log_crud('delete', instance, 'Client', instance.email, 'confidential')


# ===== Role =====

@receiver(post_save, sender=Role)
def log_role_save(sender, instance, created, **kwargs):
    if kwargs.get('raw'):
        return
    request = get_current_request()
    if created and (
        request is None
        or not getattr(request, 'user', None)
        or not getattr(request.user, 'is_authenticated', False)
    ):
        return
    _log_crud(
        'create' if created else 'update',
        instance, 'Role', instance.code, 'internal',
    )


@receiver(pre_delete, sender=Role)
def log_role_delete(sender, instance, **kwargs):
    _log_crud('delete', instance, 'Role', instance.code, 'internal')


# ===== Invitation =====

@receiver(post_save, sender=Invitation)
def log_invitation_save(sender, instance, created, **kwargs):
    if kwargs.get('raw'):
        return
    _log_crud(
        'create' if created else 'update',
        instance, 'Invitation', instance.email, 'confidential',
    )


@receiver(pre_delete, sender=Invitation)
def log_invitation_delete(sender, instance, **kwargs):
    _log_crud('delete', instance, 'Invitation', instance.email, 'confidential')


# ===== Lead =====

@receiver(post_save, sender=Lead)
def log_lead_save(sender, instance, created, **kwargs):
    if kwargs.get('raw'):
        return
    _log_crud(
        'create' if created else 'update',
        instance, 'Lead', instance.title, 'confidential',
    )


@receiver(pre_delete, sender=Lead)
def log_lead_delete(sender, instance, **kwargs):
    _log_crud('delete', instance, 'Lead', instance.title, 'confidential')


# ===== Activity =====

@receiver(post_save, sender=Activity)
def log_activity_save(sender, instance, created, **kwargs):
    if kwargs.get('raw'):
        return
    code = f"{instance.lead.title}:{instance.activity_type}" if instance.lead_id else ''
    _log_crud(
        'create' if created else 'update',
        instance, 'Activity', code, 'internal',
    )


@receiver(pre_delete, sender=Activity)
def log_activity_delete(sender, instance, **kwargs):
    code = f"{instance.lead.title}:{instance.activity_type}" if instance.lead_id else ''
    _log_crud('delete', instance, 'Activity', code, 'internal')