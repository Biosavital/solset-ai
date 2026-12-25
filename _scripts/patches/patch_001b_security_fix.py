"""
PATCH 001b — Portal Security Fixes (Complete)
==============================================
Run from: D:\solset-ir\source\backend
    .venv\Scripts\python.exe ..\_scripts\patches\patch_001b_security_fix.py

Fixes:
1. Replace ProjectSerializer imports with Portal* versions
2. Fix serializer_class attribute
3. Fix get_serializer_class method
4. Fix get_queryset to filter by client
"""
import ast
import sys
from pathlib import Path

print("=" * 60)
print("PATCH 001b — Portal Security Fixes (Complete)")
print("=" * 60)

portal_views = Path("apps/projects/portal_views.py")
if not portal_views.exists():
    print(f"ERROR: {portal_views} not found. Run from backend/")
    sys.exit(1)

src = portal_views.read_text(encoding="utf-8")
original = src
changes = []

# --- 1. Fix imports ---
import_start_marker = "from apps.projects.serializers import ("
if import_start_marker not in src:
    print("ERROR: import block not found in portal_views.py")
    sys.exit(1)

import_start = src.index(import_start_marker)
import_end = src.index(")", import_start) + 1
current_import = src[import_start:import_end]

new_import = """from apps.projects.serializers import (
    PortalProjectSerializer, PortalProjectDetailSerializer,
    MilestoneSerializer, DocumentSerializer,
    TicketSerializer, TicketMessageSerializer, MeetingRequestSerializer,
)"""

if current_import == new_import:
    changes.append("imports: already correct")
else:
    src = src[:import_start] + new_import + src[import_end:]
    changes.append("imports: updated to Portal*")

# --- 2. Fix serializer_class attribute ---
old_attr = "    serializer_class = ProjectSerializer\n"
new_attr = "    serializer_class = PortalProjectSerializer\n"

if old_attr in src:
    src = src.replace(old_attr, new_attr, 1)
    changes.append("serializer_class: Project -> PortalProject")
elif new_attr in src:
    changes.append("serializer_class: already PortalProject")
else:
    changes.append("WARNING: serializer_class attribute not found")

# --- 3. Fix get_serializer_class ---
old_gsc = '''    def get_serializer_class(self):
        if self.action == "retrieve":
            return ProjectDetailSerializer
        return ProjectSerializer'''

new_gsc = '''    def get_serializer_class(self):
        if self.action == "retrieve":
            return PortalProjectDetailSerializer
        return PortalProjectSerializer'''

if old_gsc in src:
    src = src.replace(old_gsc, new_gsc, 1)
    changes.append("get_serializer_class: updated")
elif new_gsc in src:
    changes.append("get_serializer_class: already updated")
else:
    changes.append("WARNING: get_serializer_class pattern not found")

# --- 4. Fix get_queryset ---
old_gq = '''    def get_queryset(self):
        return Project.objects.filter(status="published").select_related("client")'''

new_gq = '''    def get_queryset(self):
        """فقط پروژه‌های کارفرمای فعلی."""
        # ClientJWTAuthentication روی request._client می‌گذارد
        client = getattr(self.request, '_client', None)
        # اگر request.user خودش Client است
        if client is None:
            user = self.request.user
            if user is not None and hasattr(user, 'company_name'):
                client = user
        if client is None:
            return Project.objects.none()
        return Project.objects.filter(
            status="published",
            client=client,
        ).select_related("client")'''

if old_gq in src:
    src = src.replace(old_gq, new_gq, 1)
    changes.append("get_queryset: filtered by client")
elif "client=client" in src:
    changes.append("get_queryset: already filtered")
else:
    changes.append("WARNING: get_queryset pattern not found")

# --- Save ---
if src != original:
    try:
        ast.parse(src)
    except SyntaxError as e:
        print(f"\n✗ SYNTAX ERROR — NOT SAVING\n  {e}")
        sys.exit(1)
    portal_views.write_text(src, encoding="utf-8")
    print("\n[Changes applied]:")
    for c in changes:
        print(f"  ✓ {c}")
else:
    print("\n[No changes needed]:")
    for c in changes:
        print(f"  - {c}")

# --- Verify ---
print("\n[Verification]")
print(f"  Portal imports present: {'PortalProjectSerializer' in src}")
print(f"  Old Project import gone: {'ProjectSerializer,' not in src[:1500]}")
print(f"  serializer_class = Portal: {'serializer_class = PortalProjectSerializer' in src}")
print(f"  get_serializer_class returns Portal: {'return PortalProjectSerializer' in src}")
print(f"  get_queryset filters client: {'client=client' in src}")
print(f"  Syntax: OK")

print("\n" + "=" * 60)
print("DONE. Now verify:")
print("  cd D:\\solset-ir\\source\\backend")
print("  python manage.py check")
print("  python manage.py test apps.crm.tests core.test_invitations")
print("=" * 60)