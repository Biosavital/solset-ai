"""
PATCH 002 — RBAC Guard (Backend + Frontend)
============================================
Run from D:\solset-ir\source:
    backend\.venv\Scripts\python.exe _scripts\patches\patch_002_rbac.py
"""
import re
import sys
from pathlib import Path

BASE = Path(r'D:\solset-ir\source')
BACKEND = BASE / 'backend'
FRONTEND = BASE / 'frontend'

print("=" * 60)
print("PATCH 002 — RBAC Guard")
print("=" * 60)

# ============================================================
# STEP 1: Backend — extend UserSerializer
# ============================================================
print("\n[1/3] Backend: Extend UserSerializer with role_permissions")

ser_path = BACKEND / 'core' / 'serializers.py'
if not ser_path.exists():
    print(f"  ERROR: {ser_path} not found")
    sys.exit(1)

content = ser_path.read_text(encoding='utf-8')

if 'role_permissions' in content and 'role_code' in content:
    print("  Already extended - skip")
else:
    marker = 'class UserSerializer'
    if marker not in content:
        print(f"  ⚠ UserSerializer not found. MANUAL PATCH NEEDED.")
        print(f"  In {ser_path}, add to UserSerializer:")
        print("""
    role_code = serializers.SerializerMethodField()
    role_name = serializers.SerializerMethodField()
    role_permissions = serializers.SerializerMethodField()

    def get_role_code(self, obj):
        return obj.role.code if obj.role else None

    def get_role_name(self, obj):
        return obj.role.name if obj.role else None

    def get_role_permissions(self, obj):
        if not obj.role:
            return {}
        r = obj.role
        return {
            'can_view_all_projects': bool(getattr(r, 'can_view_all_projects', False)),
            'can_create_project': bool(getattr(r, 'can_create_project', False)),
            'can_edit_project': bool(getattr(r, 'can_edit_project', False)),
            'can_delete_project': bool(getattr(r, 'can_delete_project', False)),
            'can_communicate_with_client': bool(getattr(r, 'can_communicate_with_client', False)),
            'can_invite_client': bool(getattr(r, 'can_invite_client', False)),
            'can_manage_users': bool(getattr(r, 'can_manage_users', False)),
            'can_manage_roles': bool(getattr(r, 'can_manage_roles', False)),
            'can_view_audit_log': bool(getattr(r, 'can_view_audit_log', False)),
            'can_view_all_money': bool(getattr(r, 'can_view_all_money', False)),
        }
""")
        print("  And add to Meta.fields: 'role_code', 'role_name', 'role_permissions'")
    else:
        class_match = re.search(r'class UserSerializer\([^)]+\):\n', content)
        if not class_match:
            print("  ⚠ Could not find class def line")
        else:
            field_decls = '''    role_code = serializers.SerializerMethodField()
    role_name = serializers.SerializerMethodField()
    role_permissions = serializers.SerializerMethodField()

    def get_role_code(self, obj):
        return obj.role.code if obj.role else None

    def get_role_name(self, obj):
        return obj.role.name if obj.role else None

    def get_role_permissions(self, obj):
        if not obj.role:
            return {}
        r = obj.role
        return {
            'can_view_all_projects': bool(getattr(r, 'can_view_all_projects', False)),
            'can_create_project': bool(getattr(r, 'can_create_project', False)),
            'can_edit_project': bool(getattr(r, 'can_edit_project', False)),
            'can_delete_project': bool(getattr(r, 'can_delete_project', False)),
            'can_communicate_with_client': bool(getattr(r, 'can_communicate_with_client', False)),
            'can_invite_client': bool(getattr(r, 'can_invite_client', False)),
            'can_manage_users': bool(getattr(r, 'can_manage_users', False)),
            'can_manage_roles': bool(getattr(r, 'can_manage_roles', False)),
            'can_view_audit_log': bool(getattr(r, 'can_view_audit_log', False)),
            'can_view_all_money': bool(getattr(r, 'can_view_all_money', False)),
        }

'''
            insert_pos = class_match.end()
            content = content[:insert_pos] + field_decls + content[insert_pos:]

            after_class = content[insert_pos:]
            fields_pattern = re.compile(r'fields\s*=\s*([\(\[])([^\)\]]+)([\)\]])')
            fields_match = fields_pattern.search(after_class)

            if fields_match:
                open_b, body, close_b = fields_match.groups()
                body_stripped = body.rstrip().rstrip(',')

                if '\n' in body_stripped:
                    indent = '            '
                    for line in body_stripped.split('\n'):
                        if line.strip() and len(line) - len(line.lstrip()) > 4:
                            indent = ' ' * (len(line) - len(line.lstrip()))
                            break
                    new_body = f"{body_stripped},\n{indent}'role_code', 'role_name', 'role_permissions',\n        "
                else:
                    new_body = f"{body_stripped}, 'role_code', 'role_name', 'role_permissions'"

                new_fields = f"fields = {open_b}{new_body}{close_b}"
                absolute_start = insert_pos + fields_match.start()
                absolute_end = insert_pos + fields_match.end()
                content = content[:absolute_start] + new_fields + content[absolute_end:]

                ser_path.write_text(content, encoding='utf-8')
                print("  ✓ UserSerializer extended with role_code, role_name, role_permissions")
            else:
                print("  ⚠ Could not find Meta.fields tuple - MANUAL FIX NEEDED")

# ============================================================
# STEP 2: Create RoleGuard.jsx
# ============================================================
print("\n[2/3] Frontend: Create RoleGuard.jsx")

rg_path = FRONTEND / 'src' / 'components' / 'RoleGuard.jsx'

rg_content = '''import { Navigate } from "react-router-dom"
import { useAuth } from "../context/AuthContext"

/**
 * RoleGuard — محافظ دسترسی
 * 
 * Usage:
 *   <RoleGuard permission="can_manage_users"><Team /></RoleGuard>
 *   <RoleGuard superuserOnly><Settings /></RoleGuard>
 */
export default function RoleGuard({ children, permission, superuserOnly = false }) {
  const { user, loading } = useAuth()

  if (loading) {
    return (
      <div dir="rtl" className="p-8 text-center text-slate-500 dark:text-slate-400">
        در حال بررسی دسترسی...
      </div>
    )
  }

  if (!user) return <Navigate to="/login" replace />

  // Superuser always has access
  if (user.is_superuser) return children

  // superuserOnly strict check
  if (superuserOnly) return <AccessDenied />

  // Permission-based check
  if (permission) {
    const perms = user.role_permissions || {}
    if (perms[permission] === true) return children
  }

  return <AccessDenied />
}

function AccessDenied() {
  return (
    <div dir="rtl" className="min-h-screen bg-slate-100 dark:bg-slate-900 flex items-center justify-center p-8">
      <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-8 max-w-md text-center">
        <div className="text-5xl mb-4">🔒</div>
        <h1 className="text-xl font-bold text-red-600 dark:text-red-400 mb-2">
          دسترسی محدود
        </h1>
        <p className="text-slate-600 dark:text-slate-400 text-sm mb-6">
          شما به این صفحه دسترسی ندارید. برای دسترسی با مدیر سیستم تماس بگیرید.
        </p>
        <a
          href="/dashboard"
          className="inline-block bg-blue-600 hover:bg-blue-700 text-white text-sm px-4 py-2 rounded-lg"
        >
          بازگشت به داشبورد
        </a>
      </div>
    </div>
  )
}
'''

if rg_path.exists():
    print(f"  Already exists - skip")
else:
    rg_path.write_text(rg_content, encoding='utf-8')
    print(f"  ✓ Created {rg_path.name}")

# ============================================================
# STEP 3: Update App.jsx
# ============================================================
print("\n[3/3] Frontend: Update App.jsx")

app_path = FRONTEND / 'src' / 'App.jsx'
if not app_path.exists():
    print(f"  ERROR: {app_path} not found")
    sys.exit(1)

app = app_path.read_text(encoding='utf-8')

if 'import RoleGuard' not in app:
    lines = app.split('\n')
    last_import = max(i for i, l in enumerate(lines) if l.strip().startswith('import '))
    lines.insert(last_import + 1, "import RoleGuard from './components/RoleGuard'")
    app = '\n'.join(lines)
    print("  ✓ Added RoleGuard import")
else:
    print("  RoleGuard import already present")

replacements = [
    (
        '<Route path="/team" element={<Protected><Team /></Protected>} />',
        '<Route path="/team" element={<Protected><RoleGuard permission="can_manage_users"><Team /></RoleGuard></Protected>} />'
    ),
    (
        '<Route path="/roles" element={<Protected><RolesSettings /></Protected>} />',
        '<Route path="/roles" element={<Protected><RoleGuard permission="can_manage_roles"><RolesSettings /></RoleGuard></Protected>} />'
    ),
    (
        '<Route path="/audit-logs" element={<Protected><AuditLogs /></Protected>} />',
        '<Route path="/audit-logs" element={<Protected><RoleGuard permission="can_view_audit_log"><AuditLogs /></RoleGuard></Protected>} />'
    ),
    (
        '<Route path="/clients" element={<Protected><ClientsPage /></Protected>} />',
        '<Route path="/clients" element={<Protected><RoleGuard permission="can_manage_users"><ClientsPage /></RoleGuard></Protected>} />'
    ),
]

applied = 0
for old, new in replacements:
    if new in app:
        print(f"  Already wrapped: {old.split('path=')[1][:40]}")
    elif old in app:
        app = app.replace(old, new, 1)
        applied += 1
        print(f"  ✓ Wrapped: {old.split('path=')[1][:40]}")
    else:
        print(f"  ⚠ Pattern not found: {old[:70]}")

if applied > 0:
    app_path.write_text(app, encoding='utf-8')
    print(f"  ✓ Saved App.jsx ({applied} routes wrapped)")

# ============================================================
# Verify
# ============================================================
print("\n" + "=" * 60)
print("VERIFY:")
print("  cd D:\\solset-ir\\source\\backend")
print("  python manage.py check")
print("  python manage.py test apps.crm.tests core.test_invitations")
print()
print("  Restart frontend (if running):")
print("  cd D:\\solset-ir\\source\\frontend")
print("  npm run dev")
print()
print("  TEST:")
print("  - Login as superuser → /team, /roles, /audit-logs all work")
print("  - Login as regular user without permissions → 'دسترسی محدود' page")
print("  - Check /me/ response now includes role_code, role_permissions")
print("=" * 60)