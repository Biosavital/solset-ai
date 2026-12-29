"""
PATCH 006 — LeadViewSet permission filter
"""
from pathlib import Path

VIEWS = Path(r"D:\solset-ir\source\backend\apps\crm\views.py")

print("PATCH 006 — LeadViewSet permission filter")

content = VIEWS.read_text(encoding="utf-8")

old = '''class LeadViewSet(viewsets.ModelViewSet):
    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            qs = Lead.objects.all()
        elif user.tenant_id:
            qs = Lead.objects.filter(tenant_id=user.tenant_id)
        else:
            return Lead.objects.none()'''

new = '''class LeadViewSet(viewsets.ModelViewSet):
    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            qs = Lead.objects.all()
        elif user.tenant_id:
            role = getattr(user, "role", None)
            can_view_all_leads = bool(
                role and (role.can_create_project or role.can_edit_project)
            )
            if can_view_all_leads:
                qs = Lead.objects.filter(tenant_id=user.tenant_id)
            else:
                qs = Lead.objects.filter(tenant_id=user.tenant_id, owner=user)
        else:
            return Lead.objects.none()'''

if old in content:
    content = content.replace(old, new, 1)
    VIEWS.write_text(content, encoding="utf-8")
    print("✓ LeadViewSet.get_queryset patched")
else:
    print("✗ Pattern not found — check manually")
    print("  Read: apps\\crm\\views.py")