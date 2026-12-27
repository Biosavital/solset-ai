"""
SOLSET-IR — Comprehensive Status Report
=========================================
Run:
    cd D:\\solset-ir\\source\\backend
    .venv\\Scripts\\activate
    python ..\\_scripts\\generate_status_report.py

Output:
    D:\\solset-ir\\source\\STATUS-REPORT.txt
"""
import os
import sys
import subprocess
import json
from datetime import datetime
from pathlib import Path

# ---------- Setup Django ----------
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# Find backend dir
ROOT = Path(r"D:\solset-ir\source")
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
REPORT_FILE = ROOT / "STATUS-REPORT.txt"

# Add backend to path so we can import Django settings
sys.path.insert(0, str(BACKEND))
os.chdir(BACKEND)

try:
    import django
    django.setup()
except Exception as e:
    print(f"ERROR: Cannot setup Django: {e}")
    print(f"Make sure you run from backend/ with venv active")
    sys.exit(1)

from django.apps import apps
from django.urls import get_resolver
from django.conf import settings

# ---------- Build report ----------
lines = []
def add(s=""):
    lines.append(str(s))

def header(title):
    add()
    add("=" * 70)
    add(f"  {title}")
    add("=" * 70)

def sub(title):
    add()
    add(f"--- {title} ---")

def run(cmd, cwd=None):
    """Run shell command and return output."""
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                          encoding='utf-8', errors='replace',
                          cwd=cwd or str(ROOT))
        out = (r.stdout or "") + (r.stderr or "")
        return out.strip()
    except Exception as e:
        return f"ERROR: {e}"

# ============================================================
header("SOLSET-IR — STATUS REPORT")
add(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
add(f"Root:      {ROOT}")
add(f"Python:    {sys.version.split()[0]}")

# ============================================================
header("GIT")
sub("Branch")
add(run("git branch --show-current"))

sub("Last 20 commits")
add(run("git log --oneline -20"))

sub("Uncommitted changes")
add(run("git status --short"))

sub("Ahead of origin")
add(run("git rev-list --count origin/main..HEAD"))

sub("All branches")
add(run("git branch -a"))

# ============================================================
header("ENVIRONMENT")

sub("Django version")
add(django.get_version())

sub("Key packages")
add(run(f'"{sys.executable}" -m pip list | findstr /I "django djangorestframework spectacular jwt cors whitenoise decouple gunicorn psycopg redis celery pillow openpyxl pandas"'))

sub("Settings module")
add(os.environ.get("DJANGO_SETTINGS_MODULE", "-"))

sub("DEBUG")
add(str(getattr(settings, "DEBUG", "-")))

sub("Databases")
for name, db in settings.DATABASES.items():
    engine = db.get("ENGINE", "?")
    dbname = db.get("NAME", "?")
    add(f"  {name}: {engine}")
    add(f"    name: {dbname}")

# ============================================================
header("MIGRATIONS")

sub("Pending (not applied)")
try:
    from django.db.migrations.executor import MigrationExecutor
    from django.db import connection
    executor = MigrationExecutor(connection)
    targets = executor.loader.graph.leaf_nodes()
    plan = executor.migration_plan(targets)
    if plan:
        for migration, backwards in plan:
            add(f"  {'BACKWARDS' if backwards else 'PENDING'}: {migration.app_label}.{migration.name}")
    else:
        add("  (none — all applied)")
except Exception as e:
    add(f"  ERROR: {e}")

sub("Migration files by app")
for mig_dir in BACKEND.rglob("migrations"):
    if ".venv" in str(mig_dir) or "__pycache__" in str(mig_dir):
        continue
    app_name = mig_dir.parent.name
    files = sorted([f.name for f in mig_dir.glob("*.py") if f.name != "__init__.py"])
    if files:
        add(f"  {app_name} ({len(files)}):")
        for f in files:
            add(f"    - {f}")

# ============================================================
header("APPS & MODELS")

for app_config in apps.get_app_configs():
    models = list(app_config.get_models())
    if models:
        add(f"  {app_config.label}:")
        for m in models:
            try:
                count = m.objects.count()
                add(f"    - {m.__name__:30s} ({count} records)")
            except Exception as e:
                add(f"    - {m.__name__:30s} (count error: {e.__class__.__name__})")

# ============================================================
header("URLS")

sub("Top-level URL patterns")
try:
    resolver = get_resolver()
    for p in resolver.url_patterns:
        add(f"  {p}")
except Exception as e:
    add(f"  ERROR: {e}")

# ============================================================
header("USERS")

from core.models import User
add(f"  Total: {User.objects.count()}")
for u in User.objects.all().order_by("id")[:50]:
    role_code = u.role.code if u.role else "-"
    role_name = u.role.name if u.role else "-"
    add(f"  [{u.id:3d}] {u.email:40s} | super={str(u.is_superuser):5s} | role={role_code} ({role_name}) | tenant={u.tenant_id}")

# ============================================================
header("CLIENTS")

from core.models import Client
add(f"  Total: {Client.objects.count()}")
for c in Client.objects.all().order_by("id")[:30]:
    add(f"  [{c.id}] {c.company_name} | email={getattr(c, 'email', '-')} | tenant={c.tenant_id}")

# ============================================================
header("ROLES & PERMISSIONS")

from core.models import Role
add(f"  Total: {Role.objects.count()}")
perm_fields = [f.name for f in Role._meta.get_fields() if f.name.startswith("can_")]
for r in Role.objects.all().order_by("id"):
    granted = [p for p in perm_fields if getattr(r, p, False)]
    add(f"  [{r.id}] {r.name:30s} | {len(granted)}/{len(perm_fields)} perms")
    if granted:
        add(f"        granted: {', '.join(granted)}")

# ============================================================
header("PROJECTS")

try:
    from apps.projects.models import Project
    add(f"  Total: {Project.objects.count()}")
    for p in Project.objects.all()[:20]:
        add(f"  [{p.code}] {p.name[:50]:50s} | status={p.status} | client={p.client.company_name[:20] if p.client else '-'}")
except Exception as e:
    add(f"  ERROR: {e}")

# ============================================================
header("LEADS")

try:
    from apps.crm.models import Lead
    add(f"  Total: {Lead.objects.count()}")
    for l in Lead.objects.all()[:10]:
        add(f"  [{getattr(l, 'code', l.id)}] {l.title[:40]:40s} | status={l.status}")
except Exception as e:
    add(f"  ERROR: {e}")

# ============================================================
header("TICKETS")

try:
    from apps.projects.models import Ticket
    add(f"  Total: {Ticket.objects.count()}")
    for t in Ticket.objects.all()[:15]:
        add(f"  [{t.id}] source={t.source:8s} | status={t.status:12s} | {t.subject[:50]}")
except Exception as e:
    add(f"  ERROR: {e}")

# ============================================================
header("FRONTEND — STRUCTURE")

if FRONTEND.exists():
    sub("Pages")
    pages_dir = FRONTEND / "src" / "pages"
    if pages_dir.exists():
        for f in sorted(pages_dir.rglob("*")):
            if f.is_file() and f.suffix in (".jsx", ".js", ".tsx", ".ts"):
                rel = f.relative_to(pages_dir)
                kb = round(f.stat().st_size / 1024, 1)
                add(f"  {rel} ({kb} KB)")

    sub("Components")
    comp_dir = FRONTEND / "src" / "components"
    if comp_dir.exists():
        for f in sorted(comp_dir.rglob("*")):
            if f.is_file() and f.suffix in (".jsx", ".js", ".tsx", ".ts"):
                rel = f.relative_to(comp_dir)
                kb = round(f.stat().st_size / 1024, 1)
                add(f"  {rel} ({kb} KB)")

    sub("Hooks")
    hooks_dir = FRONTEND / "src" / "hooks"
    if hooks_dir.exists():
        for f in sorted(hooks_dir.glob("*")):
            if f.is_file():
                kb = round(f.stat().st_size / 1024, 1)
                add(f"  {f.name} ({kb} KB)")

    sub("Context")
    ctx_dir = FRONTEND / "src" / "context"
    if ctx_dir.exists():
        for f in sorted(ctx_dir.glob("*")):
            if f.is_file():
                kb = round(f.stat().st_size / 1024, 1)
                add(f"  {f.name} ({kb} KB)")

    sub("API clients")
    api_dir = FRONTEND / "src" / "api"
    if api_dir.exists():
        for f in sorted(api_dir.glob("*")):
            if f.is_file():
                kb = round(f.stat().st_size / 1024, 1)
                add(f"  {f.name} ({kb} KB)")

    # App.jsx routes
    sub("App.jsx routes")
    app_file = FRONTEND / "src" / "App.jsx"
    if app_file.exists():
        import re
        content = app_file.read_text(encoding="utf-8", errors="replace")
        routes = re.findall(r'path="([^"]+)"', content)
        for r in routes:
            add(f"  {r}")

        sub("App.jsx imports")
        imports = re.findall(r"import\s+(\w+)\s+from\s+['\"]([^'\"]+)['\"]", content)
        for name, path in imports:
            add(f"  {name} <- {path}")

# ============================================================
header("PROGRESS.JS")

pg_file = ROOT / "progress.js"
if pg_file.exists():
    import re
    content = pg_file.read_text(encoding="utf-8", errors="replace")
    for key in ("updated", "phase"):
        m = re.search(rf'{key}:\s*"([^"]*)"', content)
        if m:
            add(f"  {key}: {m.group(1)}")
    m = re.search(r'overallPercent:\s*(\d+)', content)
    if m:
        add(f"  overallPercent: {m.group(1)}%")

    sub("Modules")
    modules = re.findall(r'name:\s*"([^"]+)"[\s\S]*?percent:\s*(\d+)[\s\S]*?status:\s*"([^"]+)"', content)
    for name, pct, status in modules:
        add(f"  [{pct:>3s}%] {name} — {status}")

# ============================================================
header("RECENT MODIFICATIONS (LAST 24h)")

from datetime import timedelta
cutoff = datetime.now() - timedelta(hours=24)

sub("Backend (24h)")
be_recent = []
for f in BACKEND.rglob("*.py"):
    if ".venv" in str(f) or "__pycache__" in str(f):
        continue
    try:
        mtime = datetime.fromtimestamp(f.stat().st_mtime)
        if mtime > cutoff:
            be_recent.append((mtime, f))
    except OSError:
        pass
be_recent.sort(reverse=True)
for mtime, f in be_recent[:25]:
    rel = f.relative_to(BACKEND)
    add(f"  {mtime.strftime('%m-%d %H:%M')} | {rel} | {round(f.stat().st_size/1024, 1)} KB")
if not be_recent:
    add("  (none)")

sub("Frontend (24h)")
fe_recent = []
for ext in ("*.jsx", "*.js", "*.ts", "*.tsx", "*.css"):
    for f in (FRONTEND / "src").rglob(ext):
        try:
            mtime = datetime.fromtimestamp(f.stat().st_mtime)
            if mtime > cutoff:
                fe_recent.append((mtime, f))
        except OSError:
            pass
fe_recent.sort(reverse=True)
for mtime, f in fe_recent[:25]:
    rel = f.relative_to(FRONTEND)
    add(f"  {mtime.strftime('%m-%d %H:%M')} | {rel} | {round(f.stat().st_size/1024, 1)} KB")
if not fe_recent:
    add("  (none)")

# ============================================================
header("TODOs IN CODE")

import re
def find_todos(pattern_glob, base):
    out = []
    for f in base.rglob(pattern_glob):
        if ".venv" in str(f) or "__pycache__" in str(f) or "node_modules" in str(f):
            continue
        try:
            for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if "TODO" in line or "FIXME" in line or "HACK" in line:
                    rel = f.relative_to(base)
                    out.append(f"  {rel}:{i} — {line.strip()[:100]}")
        except OSError:
            pass
    return out

sub("Backend TODOs")
be_todos = find_todos("*.py", BACKEND)
add("\n".join(be_todos[:30]) if be_todos else "  (none)")

sub("Frontend TODOs")
fe_todos = find_todos("*.jsx", FRONTEND / "src") + find_todos("*.js", FRONTEND / "src")
add("\n".join(fe_todos[:30]) if fe_todos else "  (none)")

# ============================================================
header("FILE COUNTS")

add(f"  Backend .py (excl. migrations, excl. venv): {sum(1 for f in BACKEND.rglob('*.py') if '.venv' not in str(f) and '__pycache__' not in str(f) and 'migrations' not in str(f))}")
add(f"  Migration files: {sum(1 for f in BACKEND.rglob('*.py') if '.venv' not in str(f) and 'migrations' in str(f) and f.name != '__init__.py')}")
add(f"  Frontend .jsx/.js: {sum(1 for f in (FRONTEND / 'src').rglob('*') if f.suffix in ('.jsx', '.js') and f.is_file())}")
add(f"  Docs .md: {sum(1 for f in (ROOT / 'docs').rglob('*.md')) if (ROOT / 'docs').exists() else 0}")
add(f"  Templates .md: {sum(1 for f in (ROOT / 'templates').rglob('*.md')) if (ROOT / 'templates').exists() else 0}")

# ============================================================
# Write file
# ============================================================
REPORT_FILE.write_text("\n".join(lines), encoding="utf-8")

print()
print("=" * 70)
print(f"  REPORT SAVED: {REPORT_FILE}")
print("=" * 70)
print()
print(f"  Lines: {len(lines)}")
print(f"  Size:  {round(REPORT_FILE.stat().st_size / 1024, 1)} KB")
print()
print("  Next step: open the file and paste to chat, or attach it.")
print()