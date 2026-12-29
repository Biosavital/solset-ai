from django.db.models.signals import post_save, pre_delete
from django.dispatch import receiver

from .models import Tenant, Role, Client, Invitation
from .request_context import get_current_request
from .audit import log_audit
from apps.crm.models import Lead, Activity


from .role_catalog import DEFAULT_ROLES, ensure_standard_roles  # noqa: F401


@receiver(post_save, sender=Tenant)
def create_default_roles_for_new_tenant(sender, instance, created, **kwargs):
    if not created:
        return
    ensure_standard_roles(instance, role_model=Role)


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