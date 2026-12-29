from pathlib import Path
import ast

VIEWS = Path(r"D:\solset-ir\source\backend\apps\projects\views.py")
content = VIEWS.read_text(encoding="utf-8")

old = '''    def get_queryset(self):
        qs = MeetingRequest.objects.all().select_related(
            "project", "requested_by", "requested_by_client", "responded_by",
        )
        u = self.request.user
        if not u.is_superuser:
            qs = qs.filter(project__tenant_id=u.tenant_id)
        status_filter = self.request.query_params.get("status")'''

new = '''    def get_queryset(self):
        qs = MeetingRequest.objects.all().select_related(
            "project", "requested_by", "requested_by_client", "responded_by",
        )
        u = self.request.user
        if not u.is_superuser:
            qs = qs.filter(project__tenant_id=u.tenant_id)
            role = getattr(u, "role", None)
            if not (role and role.can_communicate_with_client):
                qs = qs.filter(requested_by_client__isnull=True)
        status_filter = self.request.query_params.get("status")'''

if old in content:
    content = content.replace(old, new, 1)
    try:
        ast.parse(content)
    except SyntaxError as e:
        print(f"SYNTAX ERROR: {e}")
        raise SystemExit(1)
    VIEWS.write_text(content, encoding="utf-8")
    print("OK MeetingRequestViewSet.get_queryset patched")
else:
    print("MISS pattern not found")
    print("  Check MeetingRequestViewSet.get_queryset manually")