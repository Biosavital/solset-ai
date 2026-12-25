"""
Patch 001: Security fixes (Portal)
- Portal serializers used (hide budget/currency)
- get_queryset filter by client (not just status)
- Remove duplicate serializer methods (if any)
- Add /join route to App.jsx

Run from:
    cd D:\solset-ir\source\backend
    .venv\Scripts\python.exe ..\_scripts\patches\patch_001_security.py
"""
import os
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SOURCE_ROOT = SCRIPT_DIR.parent.parent
BACKEND = SOURCE_ROOT / "backend"
FRONTEND = SOURCE_ROOT / "frontend"

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
sys.path.insert(0, str(BACKEND))


def patch(path, old, new, label):
    if not path.exists():
        print(f"  ! MISSING: {path}")
        return False
    src = path.read_text(encoding="utf-8")
    if new in src:
        print(f"  = {label}: already")
        return True
    if old not in src:
        print(f"  ! {label}: pattern not found")
        return False
    src = src.replace(old, new, 1)
    try:
        compile(src, str(path), "exec")
    except SyntaxError as e:
        print(f"  ! {label}: syntax error — aborting")
        print(f"    {e}")
        return False
    path.write_text(src, encoding="utf-8")
    print(f"  + {label}: patched")
    return True


print("=" * 60)
print("PATCH 001 — Security Fixes (Portal)")
print("=" * 60)
print()

# ============ 0. Diagnose User.client ============
print("[0] Diagnose current state")
print()
try:
    import django
    django.setup()
    from django.contrib.auth import get_user_model
    from core.models import Client
    from apps.projects.models import Project

    User = get_user_model()
    user_fields = [f.name for f in User._meta.get_fields()]
    print(f"  User fields: {sorted(user_fields)}")
    has_client = "client" in user_fields
    print(f"  User.client exists: {has_client}")
    print(f"  Users count: {User.objects.count()}")
    print(f"  Clients count: {Client.objects.count()}")
    for c in Client.objects.all()[:5]:
        print(f"    Client id={c.id}  email={c.email}  company={c.company_name}  tenant={c.tenant.code if c.tenant_id else None}")
    p = Project.objects.filter(code="DSP").first()
    if p:
        print(f"  Project DSP: client_id={p.client_id}  client={p.client.company_name if p.client else None}  status={p.status}")
    print()
    if not has_client:
        print("  → User.client does NOT exist")
        print("  → Strategy: use request._client (ClientJWTAuthentication sets it)")
        print("  → Project.client is FK to core.Client — filter(client=request._client) works")
    print()
except Exception as e:
    print(f"  ERROR setting up Django: {e}")
    print("  Continuing with pattern-based patches (no live diagnosis)")
    print()

# ============ 1. portal_views.py — fix serializers + get_queryset ============
print("[1] portal_views.py")

P = BACKEND / "apps" / "projects" / "portal_views.py"
src = P.read_text(encoding="utf-8")

# 1a. Import Portal serializers if not already
if "PortalProjectSerializer" not in src:
    # Try to find the import block
    m = re.search(r"(from apps\.projects\.serializers import \(?[\s\S]*?\)?\n)", src)
    if m:
        import_line = m.group(1)
        if "\n" in import_line.rstrip() and ")" in import_line:
            # multi-line import
            new_import = import_line.rstrip().rstrip(")") + "    PortalProjectSerializer, PortalProjectDetailSerializer,\n)\n"
        else:
            new_import = import_line.rstrip() + "\nfrom apps.projects.serializers import PortalProjectSerializer, PortalProjectDetailSerializer\n"
        src = src.replace(import_line, new_import, 1)
        print("  + Portal serializer imports: added")
    else:
        print("  ! import block not found — skipping serializer imports")
else:
    print("  = Portal serializer imports: already")

# 1b. Fix get_serializer_class
OLD_GSC_A = '''    def get_serializer_class(self):
        if self.action == "retrieve":
            return ProjectDetailSerializer
        return ProjectSerializer'''

NEW_GSC_A = '''    def get_serializer_class(self):
        if self.action == "retrieve":
            return PortalProjectDetailSerializer
        return PortalProjectSerializer'''

OLD_GSC_B = '''    def get_serializer_class(self):
        if self.action == "retrieve":
            return PortalProjectDetailSerializer
        return PortalProjectSerializer'''

if NEW_GSC_B in src:
    print("  = get_serializer_class: already Portal")
elif OLD_GSC_A in src:
    src = src.replace(OLD_GSC_A, NEW_GSC_B, 1)
    print("  + get_serializer_class: switched to Portal")
else:
    print("  ! get_serializer_class pattern not found")

# 1c. Fix get_queryset
OLD_QS_A = '''    def get_queryset(self):
        return Project.objects.filter(status="published").select_related("client")'''

NEW_QS_A = '''    def get_queryset(self):
        client = getattr(self.request, "_client", None)
        if not client:
            return Project.objects.none()
        return Project.objects.filter(client=client, status="published").select_related("client")'''

if NEW_QS_A in src:
    print("  = get_queryset: already client-filtered")
elif OLD_QS_A in src:
    src = src.replace(OLD_QS_A, NEW_QS_A, 1)
    print("  + get_queryset: filter by client added")
else:
    print("  ! get_queryset pattern not found")

# Verify syntax
try:
    compile(src, str(P), "exec")
except SyntaxError as e:
    print(f"  ! portal_views.py syntax error: {e}")
    raise SystemExit(1)

P.write_text(src, encoding="utf-8")
print("  → portal_views.py saved")

# ============ 2. serializers.py — remove duplicate methods (if any) ============
print()
print("[2] serializers.py — check for duplicate methods")

P = BACKEND / "apps" / "projects" / "serializers.py"
src = P.read_text(encoding="utf-8")

# Look for duplicates in PortalProjectDetailSerializer specifically
m = re.search(
    r"class PortalProjectDetailSerializer\b[^:]*:[\s\S]*?(?=\nclass |\n\n[A-Z][A-Za-z_]+ =|\Z)",
    src,
)
if m:
    block = m.group(0)
    # Count method definitions in this class
    method_names = re.findall(r"def (get_\w+)\(", block)
    from collections import Counter
    counts = Counter(method_names)
    dups = {k: v for k, v in counts.items() if v > 1}
    if dups:
        print(f"  ! Found {len(dups)} duplicate methods: {list(dups.keys())}")
        # Attempt auto-fix: keep first occurrence of each method, remove later ones
        # This is risky — let's just report and let user know to clean up manually
        print("  → Auto-cleanup skipped for safety — need manual review")
        print("  → Options:")
        print("    1. Show me the block (copy/paste from file) → I'll write precise fix")
        print("    2. Manually remove duplicates")
    else:
        print(f"  = No duplicate methods in PortalProjectDetailSerializer ({len(method_names)} methods)")
else:
    print("  ! PortalProjectDetailSerializer not found in serializers.py")
    print("    → Run patch_phase3g_backend.py first to add Portal serializers")

# Also check ProjectDetailSerializer
m2 = re.search(
    r"class ProjectDetailSerializer\b[^:]*:[\s\S]*?(?=\nclass |\n\n[A-Z][A-Za-z_]+ =|\Z)",
    src,
)
if m2:
    block = m2.group(0)
    method_names = re.findall(r"def (get_\w+)\(", block)
    from collections import Counter
    counts = Counter(method_names)
    dups = {k: v for k, v in counts.items() if v > 1}
    if dups:
        print(f"  ! ProjectDetailSerializer: {len(dups)} duplicate methods: {list(dups.keys())}")
    else:
        print(f"  = ProjectDetailSerializer: no duplicates ({len(method_names)} methods)")

# ============ 3. App.jsx — add /join route ============
print()
print("[3] frontend App.jsx — add /join route")

P = FRONTEND / "src" / "App.jsx"
src = P.read_text(encoding="utf-8")

# 3a. Import Join
if "from './pages/Join'" in src or 'from "./pages/Join"' in src:
    print("  = Join import: already")
else:
    # Find a good anchor (last page import)
    m = re.search(r"(import [A-Z][A-Za-z]+ from '\./pages/[A-Za-z]+'\n)", src)
    if m:
        # Look for the last import line before routes
        all_imports = list(re.finditer(r"import [A-Za-z][A-Za-z0-9]* from '\./pages/[A-Za-z]+'\n", src))
        if all_imports:
            last_import = all_imports[-1]
            src = src[:last_import.end()] + "import Join from './pages/Join'\n" + src[last_import.end():]
            print("  + Join import: added")
        else:
            print("  ! no page imports found")
    else:
        print("  ! no import block found")

# 3b. Add route
if 'path="/join"' in src:
    print("  = /join route: already")
else:
    # Find a good anchor — put /join before the catch-all
    if '<Route path="*"' in src:
        src = src.replace(
            '<Route path="*" element={<Navigate to="/" replace />} />',
            '<Route path="/join" element={<Join />} />\n          <Route path="*" element={<Navigate to="/" replace />} />',
            1,
        )
        print("  + /join route: added (before catch-all)")
    else:
        print("  ! catch-all route pattern not found")

try:
    compile(src, str(P), "exec")
except SyntaxError as e:
    print(f"  ! App.jsx syntax error: {e}")
    raise SystemExit(1)

P.write_text(src, encoding="utf-8")
print("  → App.jsx saved")

# ============ 4. Verify ============
print()
print("=" * 60)
print("VERIFICATION")
print("=" * 60)
print()

# 4a. Django check
print("[4a] Django check")
import subprocess
result = subprocess.run(
    [sys.executable, "manage.py", "check"],
    cwd=str(BACKEND),
    capture_output=True,
    text=True,
)
if result.returncode == 0:
    print("  ✓ manage.py check passed")
    if result.stdout.strip():
        print(f"  {result.stdout.strip()}")
else:
    print(f"  ! manage.py check FAILED:")
    print(f"  {result.stdout}")
    print(f"  {result.stderr}")

# 4b. Manual verification of key changes
print()
print("[4b] Manual verification")
pv = (BACKEND / "apps" / "projects" / "portal_views.py").read_text(encoding="utf-8")
print(f"  portal_views uses PortalProjectSerializer:      {'PortalProjectSerializer' in pv}")
print(f"  portal_views uses PortalProjectDetailSerializer: {'PortalProjectDetailSerializer' in pv}")
print(f"  portal_views filters by request._client:        {'request._client' in pv or '_client' in pv}")
print(f"  portal_views still filters by published:         {'published' in pv}")

app = (FRONTEND / "src" / "App.jsx").read_text(encoding="utf-8")
print(f"  App.jsx imports Join:                            {'Join' in app}")
print(f"  App.jsx has /join route:                         {chr(34)}/join{chr(34)} in app or '/join' in app")

print()
print("=" * 60)
print("DONE")
print("=" * 60)
print()
print("Next steps (manual test):")
print("  1. backend: run tests")
print("     cd D:\\solset-ir\\source\\backend")
print("     .venv\\Scripts\\python.exe manage.py test apps.projects.tests -v 1")
print()
print("  2. frontend: hard refresh browser")
print("     - Internal /projects/DSP should still show budget (admin)")
print("     - Portal /portal/projects/DSP should NOT show budget")
print("     - Portal /portal/projects should only show PetroTechSan projects")
print("     - /join?code=xxx should work")
print()
print("  3. If tests fail, send me the error")