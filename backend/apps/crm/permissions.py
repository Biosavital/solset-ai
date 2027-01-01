from rest_framework.permissions import BasePermission


def _has_any(user, attrs):
    role = getattr(user, "role", None)
    if role is None:
        return False
    return any(bool(getattr(role, attr, False)) for attr in attrs)


class InquiryAccessPermission(BasePermission):
    """Internal acquisition/triage access for PublicInquiry.

    - List/retrieve/triage: ``can_create_project`` or ``can_edit_project``
    - Convert: ``can_create_project``
    - Superuser: allowed
    - Missing tenant or role: denied (fail closed)
    """

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        if not getattr(user, "tenant_id", None):
            return False
        action = getattr(view, "action", None)
        if action == "convert":
            return _has_any(user, ("can_create_project",))
        return _has_any(user, ("can_create_project", "can_edit_project"))


class LeadConversionPermission(BasePermission):
    """BR-08-01: Lead→Project conversion requires ``can_create_project``.

    Non-conversion actions remain governed by the existing authentication
    requirement so Lead CRUD permissions do not change.
    """

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return False
        if getattr(view, "action", None) != "convert":
            return True
        if user.is_superuser:
            return True
        if not getattr(user, "tenant_id", None):
            return False
        role = getattr(user, "role", None)
        if role is None or getattr(role, "code", None) == "client":
            return False
        return bool(getattr(role, "can_create_project", False))


class QualificationRuleSetPermission(BasePermission):
    """Global qualification rulesets.

    - Read: authenticated superuser or any tenant user.
    - Create new version: superuser or tenant user with ``can_manage_roles``.
    - Missing tenant or role: denied (fail closed).
    """

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        if not getattr(user, "tenant_id", None):
            return False
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        return _has_any(user, ("can_manage_roles",))
