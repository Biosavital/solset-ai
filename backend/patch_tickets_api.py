"""
Phase 3-D: add /api/tickets/ endpoint (list all tickets, internal only).
Run from: D:\\solset-ir\\source\\backend
    .venv\\Scripts\\python.exe patch_tickets_api.py
"""
from pathlib import Path

# ---------- views.py ----------
P = Path("apps/projects/views.py")
src = P.read_text(encoding="utf-8")

if "class TicketViewSet" in src:
    print("views.py: TicketViewSet already present")
else:
    NEW_CLASS = '''

class TicketViewSet(viewsets.ReadOnlyModelViewSet):
    """List all tickets across all projects (internal use only)."""
    serializer_class = TicketSerializer
    permission_classes = [IsAuthenticated, IsInternalUser]

    def get_queryset(self):
        qs = Ticket.objects.all().select_related(
            "project", "created_by", "created_by_client",
        )
        u = self.request.user
        if not u.is_superuser:
            qs = qs.filter(project__tenant_id=u.tenant_id)
        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        source_filter = self.request.query_params.get("source")
        if source_filter:
            qs = qs.filter(source=source_filter)
        return qs
'''
    src = src.rstrip() + NEW_CLASS
    P.write_text(src, encoding="utf-8")
    print("views.py: +TicketViewSet")

# ---------- urls.py ----------
P = Path("apps/projects/urls.py")
src = P.read_text(encoding="utf-8")

if "TicketViewSet" in src:
    print("urls.py: TicketViewSet already registered")
else:
    src = src.replace(
        "from apps.projects.views import ProjectViewSet",
        "from apps.projects.views import ProjectViewSet, TicketViewSet",
    )
    src = src.replace(
        'router.register("projects", ProjectViewSet, basename="project")',
        'router.register("projects", ProjectViewSet, basename="project")\nrouter.register("tickets", TicketViewSet, basename="ticket")',
    )
    P.write_text(src, encoding="utf-8")
    print("urls.py: +tickets route")

print()
print("=" * 55)
print("DONE")
print("=" * 55)
print()
print("Test:")
print("  .venv\\Scripts\\python.exe manage.py check")
print("  .venv\\Scripts\\python.exe manage.py shell -c \"from django.urls import resolve; print(resolve('/api/tickets/'))\"")