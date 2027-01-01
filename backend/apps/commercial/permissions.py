from rest_framework.permissions import BasePermission, SAFE_METHODS


def role_code(user):
    role = getattr(user, "role", None)
    return getattr(role, "code", None) if role else None


def is_superuser(user):
    return bool(getattr(user, "is_superuser", False))


def _role(user):
    return getattr(user, "role", None)


def _is_internal_role(role):
    return role is not None and getattr(role, "code", None) not in (None, "client")


def is_accountant(user):
    if not user or not getattr(user, "is_authenticated", False):
        return False
    return _is_internal_role(_role(user)) and role_code(user) == "accountant"


def can_manage_commercial(user):
    """Write capability: internal same-tenant user with can_manage_commercial."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if is_superuser(user):
        return True
    if not getattr(user, "tenant_id", None):
        return False
    role = _role(user)
    if not _is_internal_role(role):
        return False
    return bool(getattr(role, "can_manage_commercial", False))


def can_read_commercial(user):
    """Read capability: can_manage_commercial OR accountant role."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if is_superuser(user):
        return True
    if not getattr(user, "tenant_id", None):
        return False
    role = _role(user)
    if not _is_internal_role(role):
        return False
    if getattr(role, "can_manage_commercial", False):
        return True
    return role_code(user) == "accountant"


def same_tenant(user, tenant_id):
    if not user or tenant_id is None:
        return False
    if is_superuser(user):
        return True
    return getattr(user, "tenant_id", None) == tenant_id


class CommercialAccessPermission(BasePermission):
    """Tenant-scoped commercial API access.

    - Safe methods: can_manage_commercial OR accountant role.
    - Unsafe methods: can_manage_commercial only.
    - Portal client / missing tenant / anonymous denied.
    """

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if not user or not getattr(user, "is_authenticated", False):
            return False
        if is_superuser(user):
            return True
        if not getattr(user, "tenant_id", None):
            return False
        role = _role(user)
        if not _is_internal_role(role):
            return False
        if request.method in SAFE_METHODS:
            return can_read_commercial(user)
        return can_manage_commercial(user)
