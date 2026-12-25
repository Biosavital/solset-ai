from rest_framework.permissions import BasePermission, SAFE_METHODS


def role_of(user):
    r = getattr(user, "role", None)
    return getattr(r, "code", None) if r else None


def tenant_of(user):
    t = getattr(user, "tenant", None)
    return getattr(t, "code", None) if t else None


class IsClientPortal(BasePermission):
    """PTS tenant user with role=client (superuser bypass)."""
    def has_permission(self, request, view):
        u = request.user
        if not (u and u.is_authenticated):
            return False
        if u.is_superuser:
            return True
        return role_of(u) == "client"


class IsInternalUser(BasePermission):
    """BRD internal user (any known internal role)."""
    INTERNAL_ROLES = {
        "CTO", "ceo", "EM", "project_director", "project_manager",
        "site_supervisor", "design_engineer", "procurement", "hse",
        "qc", "accountant", "sales", "planner", "pmo", "other",
    }
    def has_permission(self, request, view):
        u = request.user
        if not (u and u.is_authenticated):
            return False
        if u.is_superuser:
            return True
        return role_of(u) in self.INTERNAL_ROLES


class IsPlanner(BasePermission):
    def has_permission(self, request, view):
        u = request.user
        return u.is_superuser or role_of(u) in ("planner", "CTO", "ceo")


class IsPM(BasePermission):
    def has_permission(self, request, view):
        u = request.user
        return u.is_superuser or role_of(u) in ("project_manager", "project_director", "CTO", "ceo")


class IsPMO(BasePermission):
    def has_permission(self, request, view):
        u = request.user
        return u.is_superuser or role_of(u) in ("pmo", "CTO", "ceo")


class IsSameTenant(BasePermission):
    """Internal user can access object only if same tenant."""
    def has_object_permission(self, request, view, obj):
        if request.user.is_superuser:
            return True
        proj = getattr(obj, "project", obj)
        return proj.tenant_id == request.user.tenant_id


class CanViewProject(BasePermission):
    """Internal = same tenant; client = published only."""
    def has_object_permission(self, request, view, obj):
        u = request.user
        if u.is_superuser:
            return True
        if role_of(u) == "client":
            return obj.status == "published"
        return obj.tenant_id == u.tenant_id


class CanManageProject(BasePermission):
    """Internal user with write rights on project."""
    def has_object_permission(self, request, view, obj):
        u = request.user
        if u.is_superuser:
            return True
        if role_of(u) == "client":
            return False
        return obj.tenant_id == u.tenant_id