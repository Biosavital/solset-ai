from rest_framework.permissions import BasePermission, SAFE_METHODS

APPROVER_ROLES = {"CTO", "project_director", "pmo"}
WRITER_ROLES = {"design_engineer"}


def role_code(user):
    role = getattr(user, "role", None)
    return getattr(role, "code", None) if role else None


def is_superuser(user):
    return bool(getattr(user, "is_superuser", False))


def _is_internal_role(role):
    return role is not None and getattr(role, "code", None) not in (None, "client")


def can_read(user):
    """Internal same-tenant user with view-all-projects capability."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if is_superuser(user):
        return True
    if not getattr(user, "tenant_id", None):
        return False
    role = getattr(user, "role", None)
    if not _is_internal_role(role):
        return False
    return bool(getattr(role, "can_view_all_projects", False))


def can_write(user):
    """Engineering authoring roles: create/edit flags or design_engineer."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if is_superuser(user):
        return True
    if not getattr(user, "tenant_id", None):
        return False
    role = getattr(user, "role", None)
    if not _is_internal_role(role):
        return False
    if role_code(user) in WRITER_ROLES:
        return True
    return bool(
        getattr(role, "can_create_project", False)
        or getattr(role, "can_edit_project", False)
    )


def is_approver(user):
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if is_superuser(user):
        return True
    return _is_internal_role(getattr(user, "role", None)) and role_code(user) in APPROVER_ROLES


def same_tenant(user, tenant_id):
    if not user or tenant_id is None:
        return False
    if is_superuser(user):
        return True
    return getattr(user, "tenant_id", None) == tenant_id


def can_approve_report(user, assessment):
    """Only the designated approver (holding an approver role) may decide.

    Superuser bypasses. The responsible engineer may never self-approve
    unless they are a superuser.
    """
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if is_superuser(user):
        return True
    if not same_tenant(user, assessment.tenant_id):
        return False
    if not is_approver(user):
        return False
    if assessment.assigned_approver_id != getattr(user, "id", None):
        return False
    if (
        assessment.responsible_engineer_id
        and assessment.responsible_engineer_id == getattr(user, "id", None)
    ):
        return False
    return True


def can_publish_report(user):
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if is_superuser(user):
        return True
    return is_approver(user)


class EngineeringAccessPermission(BasePermission):
    """Tenant-scoped Engineering API access.

    - Safe methods: internal user with ``can_view_all_projects``.
    - Unsafe methods: ``can_write`` (create/edit flags or design_engineer).
    - Specific approval/publish rules are enforced in services.
    - Portal ``client`` role and missing tenant/role are always denied.
    """

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if not user or not getattr(user, "is_authenticated", False):
            return False
        if is_superuser(user):
            return True
        if not getattr(user, "tenant_id", None):
            return False
        role = getattr(user, "role", None)
        if not _is_internal_role(role):
            return False
        if request.method in SAFE_METHODS:
            return bool(getattr(role, "can_view_all_projects", False))
        return can_write(user)
