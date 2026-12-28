from pathlib import Path
import ast

PERMS = Path(r"D:\solset-ir\source\backend\apps\projects\permissions.py")
content = PERMS.read_text(encoding="utf-8")

old = '''class IsInternalUser(BasePermission):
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
        return role_of(u) in self.INTERNAL_ROLES'''

new = '''class IsInternalUser(BasePermission):
    """BRD internal user = authenticated + has role + role is not client."""
    def has_permission(self, request, view):
        u = request.user
        if not (u and u.is_authenticated):
            return False
        if u.is_superuser:
            return True
        role = getattr(u, "role", None)
        if not role:
            return False
        return role.code != "client"'''

if new in content:
    print("SKIP: already applied")
elif old in content:
    content = content.replace(old, new, 1)
    try:
        ast.parse(content)
    except SyntaxError as e:
        print(f"SYNTAX ERROR: {e}")
        raise SystemExit(1)
    PERMS.write_text(content, encoding="utf-8")
    print("OK: IsInternalUser simplified")
else:
    print("MISS: pattern not found")
    raise SystemExit(1)