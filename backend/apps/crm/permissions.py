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
