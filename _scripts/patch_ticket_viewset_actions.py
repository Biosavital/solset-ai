"""
Fix: add messages + set_status actions to TicketViewSet.
Uses the unique source_filter block to avoid pattern mismatch.
Run from: D:\\solset-ir\\source\\backend
    .venv\\Scripts\\python.exe patch_ticket_viewset_actions.py
"""
from pathlib import Path

P = Path("apps/projects/views.py")
src = P.read_text(encoding="utf-8")

print("=" * 55)
print("FIX: TicketViewSet actions")
print("=" * 55)
print()

if "def set_status(self, request" in src:
    print("already patched — no change needed")
    raise SystemExit(0)

OLD = '''        source_filter = self.request.query_params.get("source")
        if source_filter:
            qs = qs.filter(source=source_filter)
        return qs'''

NEW = '''        source_filter = self.request.query_params.get("source")
        if source_filter:
            qs = qs.filter(source=source_filter)
        return qs

    @action(detail=True, methods=["post"])
    def messages(self, request, pk=None):
        ticket = self.get_object()
        body = (request.data.get("body") or "").strip()
        if not body:
            return Response({"detail": "body required"}, status=400)
        msg = TicketMessage.objects.create(
            ticket=ticket,
            author=request.user,
            body=body,
        )
        return Response(TicketMessageSerializer(msg).data, status=201)

    @action(detail=True, methods=["post"], url_path="set-status")
    def set_status(self, request, pk=None):
        ticket = self.get_object()
        new_status = request.data.get("status")
        if new_status not in dict(Ticket.Status.choices):
            return Response({"detail": "invalid status"}, status=400)
        ticket.status = new_status
        ticket.save(update_fields=["status", "updated_at"])
        return Response(TicketSerializer(ticket).data)'''

if OLD not in src:
    print("! source_filter block NOT FOUND")
    print()
    print("Debug — lines containing 'source_filter':")
    for i, ln in enumerate(src.split("\n"), 1):
        if "source_filter" in ln:
            print(f"  line {i}: {ln!r}")
    raise SystemExit(1)

if src.count(OLD) > 1:
    print(f"! source_filter block appears {src.count(OLD)} times — ambiguous")
    raise SystemExit(1)

src = src.replace(OLD, NEW, 1)
P.write_text(src, encoding="utf-8")
print("+ patched: TicketViewSet +messages +set_status")
print()
print("=" * 55)
print("DONE")
print("=" * 55)
print()
print("Next — verify all 5 URLs:")
print('  .venv\\Scripts\\python.exe manage.py check')
print('  .venv\\Scripts\\python.exe manage.py shell -c "from django.urls import resolve; print(resolve(\'/api/tickets/1/messages/\')); print(resolve(\'/api/tickets/1/set-status/\')); print(resolve(\'/api/portal/projects/DSP/tickets/1/\')); print(resolve(\'/api/portal/projects/DSP/tickets/1/messages/\')); print(resolve(\'/api/portal/projects/DSP/tickets/1/reopen/\'))"')