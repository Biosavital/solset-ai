from .models import AuditLog


def log_audit(
    request=None,
    action='view',
    model_name='',
    object_id=None,
    object_code='',
    classification='internal',
    changes=None,
    actor_type=None,
    actor_id=None,
    actor_email=None,
    tenant=None,
):
    """
    ثبت یک رویداد در لاگ سیستم.
    اگر request داده شود، اطلاعات actor از آن استخراج می‌شود
    مگر اینکه پارامترهای actor_* صریح داده شده باشند (مثل زمان login).
    """
    if actor_type is None:
        if request is not None:
            client = getattr(request, '_client', None)
            if client is not None:
                actor_type = 'client'
                actor_id = client.id
                actor_email = client.email
                if tenant is None:
                    tenant = client.tenant
            elif hasattr(request, 'user') and request.user.is_authenticated:
                actor_type = 'user'
                actor_id = request.user.id
                actor_email = request.user.email
                if tenant is None and getattr(request.user, 'tenant_id', None):
                    tenant = request.user.tenant
            else:
                actor_type = 'system'
                actor_email = actor_email or ''
        else:
            actor_type = 'system'
            actor_email = actor_email or ''

    ip_address = None
    user_agent = ''
    if request is not None:
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        if xff:
            ip_address = xff.split(',')[0].strip()
        else:
            ip_address = request.META.get('REMOTE_ADDR')
        user_agent = (request.META.get('HTTP_USER_AGENT') or '')[:500]

    return AuditLog.objects.create(
        tenant=tenant,
        actor_type=actor_type,
        actor_id=actor_id,
        actor_email=actor_email or '',
        action=action,
        model_name=model_name,
        object_id=object_id,
        object_code=object_code or '',
        classification=classification,
        changes=changes or {},
        ip_address=ip_address,
        user_agent=user_agent,
    )