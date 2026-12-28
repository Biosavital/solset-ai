from pathlib import Path
import ast

VIEWS = Path(r"D:\solset-ir\source\backend\apps\projects\views.py")
content = VIEWS.read_text(encoding="utf-8")

# Find TicketViewSet and its get_queryset's tenant filter line
old = '''        if not u.is_superuser:
            qs = qs.filter(project__tenant_id=u.tenant_id)
        status_filter = self.request.query_params.get("status")'''

new = '''        if not u.is_superuser:
            qs = qs.filter(project__tenant_id=u.tenant_id)
            role = getattr(u, "role", None)
            if not (role and role.can_communicate_with_client):
                qs = qs.filter(source=Ticket.Source.INTERNAL)
        status_filter = self.request.query_params.get("status")'''

if new in content:
    print("SKIP: already applied")
elif old in content:
    content = content.replace(old, new, 1)
    try:
        ast.parse(content)
    except SyntaxError as e:
        print(f"SYNTAX ERROR: {e}")
        raise SystemExit(1)
    VIEWS.write_text(content, encoding="utf-8")
    print("OK: TicketViewSet.get_queryset patched")
else:
    print("MISS: pattern not found")
    print("  Check TicketViewSet.get_queryset manually")
    raise SystemExit(1)