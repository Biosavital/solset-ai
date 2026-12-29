from pathlib import Path
import ast

VIEWS = Path(r"D:\solset-ir\source\backend\apps\projects\views.py")
content = VIEWS.read_text(encoding="utf-8")

old = '''    @action(detail=True, methods=["get", "post"])
    def tickets(self, request, code=None):
        project = self.get_object()
        if request.method == "GET":
            return Response(TicketSerializer(project.tickets.all(), many=True).data)'''

new = '''    @action(detail=True, methods=["get", "post"])
    def tickets(self, request, code=None):
        project = self.get_object()
        if request.method == "GET":
            qs = project.tickets.all()
            u = request.user
            if not u.is_superuser:
                role = getattr(u, "role", None)
                if not (role and role.can_communicate_with_client):
                    qs = qs.filter(source=Ticket.Source.INTERNAL)
            return Response(TicketSerializer(qs, many=True).data)'''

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
    print("OK: ProjectViewSet.tickets GET patched")
else:
    print("MISS: pattern not found")
    raise SystemExit(1)