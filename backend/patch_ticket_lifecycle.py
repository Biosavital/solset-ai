"""
Phase 3-F backend: Ticket Lifecycle
- TicketMessage.author nullable + author_client
- TicketMessageSerializer with author_type
- TicketViewSet: +messages, +set-status actions
- PortalProjectViewSet: +ticket_detail, +ticket_messages, +ticket_reopen
Run from: D:\\solset-ir\\source\\backend
    .venv\\Scripts\\python.exe patch_ticket_lifecycle.py
"""
from pathlib import Path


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
    path.write_text(src, encoding="utf-8")
    print(f"  + {label}: patched")
    return True


print("=" * 60)
print("PHASE 3-F BACKEND PATCH")
print("=" * 60)
print()

# ---- 1. models.py ----
print("[1] models.py: TicketMessage.author nullable + author_client:")
P = Path("apps/projects/models.py")
patch(
    P,
    '''class TicketMessage(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)''',
    '''class TicketMessage(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.PROTECT, related_name="ticket_messages",
    )
    author_client = models.ForeignKey(
        "core.Client", null=True, blank=True,
        on_delete=models.PROTECT, related_name="ticket_messages",
    )
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)''',
    "TicketMessage fields",
)

# ---- 2. serializers.py ----
print()
print("[2] serializers.py: TicketMessageSerializer:")
patch(
    Path("apps/projects/serializers.py"),
    '''class TicketMessageSerializer(serializers.ModelSerializer):
    author_email = serializers.CharField(source="author.email", read_only=True, default="")

    class Meta:
        model = TicketMessage
        fields = ("id", "author_email", "body", "created_at")''',
    '''class TicketMessageSerializer(serializers.ModelSerializer):
    author_email = serializers.SerializerMethodField()
    author_type = serializers.SerializerMethodField()

    class Meta:
        model = TicketMessage
        fields = ("id", "author_email", "author_type", "body", "created_at")

    def get_author_email(self, obj):
        if obj.author:
            return obj.author.email
        if obj.author_client:
            return obj.author_client.email
        return ""

    def get_author_type(self, obj):
        if obj.author:
            return "user"
        if obj.author_client:
            return "client"
        return "unknown"''',
    "TicketMessageSerializer + author_type",
)

# ---- 3. views.py ----
print()
print("[3] views.py: TicketViewSet +messages +set-status:")

P = Path("apps/projects/views.py")
src = P.read_text(encoding="utf-8")

# add TicketMessageSerializer import
if "TicketMessageSerializer" not in src:
    src = src.replace(
        "TicketSerializer, MeetingRequestSerializer,",
        "TicketSerializer, TicketMessageSerializer, MeetingRequestSerializer,",
        1,
    )
    print("  + import TicketMessageSerializer")

# add actions to TicketViewSet (find end of its get_queryset return)
OLD_VS_END = '''        source_filter = self.request.query_params.get("source")
        if source_filter:
            qs = qs.filter(source=source_filter)
        return qs


class MeetingRequestViewSet'''
NEW_VS_END = '''        source_filter = self.request.query_params.get("source")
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
        return Response(TicketSerializer(ticket).data)


class MeetingRequestViewSet'''

if NEW_VS_END in src:
    print("  = TicketViewSet actions: already")
elif OLD_VS_END in src:
    src = src.replace(OLD_VS_END, NEW_VS_END, 1)
    print("  + TicketViewSet actions: added")
else:
    print("  ! TicketViewSet end pattern NOT FOUND")

P.write_text(src, encoding="utf-8")

# ---- 4. portal_views.py ----
print()
print("[4] portal_views.py: +ticket_detail +ticket_messages +ticket_reopen:")

P = Path("apps/projects/portal_views.py")
src = P.read_text(encoding="utf-8")

# add TicketMessage to models import
if "TicketMessage" not in src.split("from apps.projects.serializers")[0]:
    src = src.replace(
        "from apps.projects.models import Project, Ticket, MeetingRequest",
        "from apps.projects.models import Project, Ticket, TicketMessage, MeetingRequest",
        1,
    )
    if "TicketMessage" not in src.split("from apps.projects.serializers")[0]:
        src = src.replace(
            "from apps.projects.models import (",
            "from apps.projects.models import (\n    TicketMessage,",
            1,
        )
    print("  + import TicketMessage")

# add TicketMessageSerializer
if "TicketMessageSerializer" not in src:
    src = src.replace(
        "TicketSerializer, MeetingRequestSerializer",
        "TicketSerializer, TicketMessageSerializer, MeetingRequestSerializer",
        1,
    )
    print("  + import TicketMessageSerializer")

# add actions before meeting-requests
OLD_MR = '    @action(detail=True, methods=["get", "post"], url_path="meeting-requests")'
NEW_MR = '''    @action(detail=True, methods=["get"], url_path=r"tickets/(?P<ticket_id>\\d+)")
    def ticket_detail(self, request, code=None, ticket_id=None):
        project = self.get_object()
        ticket = project.tickets.filter(source=Ticket.Source.CLIENT, id=ticket_id).first()
        if not ticket:
            return Response({"detail": "ticket not found"}, status=404)
        return Response(TicketSerializer(ticket).data)

    @action(detail=True, methods=["post"], url_path=r"tickets/(?P<ticket_id>\\d+)/messages")
    def ticket_messages(self, request, code=None, ticket_id=None):
        project = self.get_object()
        ticket = project.tickets.filter(source=Ticket.Source.CLIENT, id=ticket_id).first()
        if not ticket:
            return Response({"detail": "ticket not found"}, status=404)
        body = (request.data.get("body") or "").strip()
        if not body:
            return Response({"detail": "body required"}, status=400)
        msg = TicketMessage.objects.create(
            ticket=ticket,
            author_client=request._client,
            body=body,
        )
        return Response(TicketMessageSerializer(msg).data, status=201)

    @action(detail=True, methods=["post"], url_path=r"tickets/(?P<ticket_id>\\d+)/reopen")
    def ticket_reopen(self, request, code=None, ticket_id=None):
        project = self.get_object()
        ticket = project.tickets.filter(source=Ticket.Source.CLIENT, id=ticket_id).first()
        if not ticket:
            return Response({"detail": "ticket not found"}, status=404)
        if ticket.status != Ticket.Status.CLOSED:
            return Response({"detail": "only closed tickets can be reopened"}, status=400)
        ticket.status = Ticket.Status.OPEN
        ticket.save(update_fields=["status", "updated_at"])
        return Response(TicketSerializer(ticket).data)

    @action(detail=True, methods=["get", "post"], url_path="meeting-requests")'''

if "def ticket_detail(self, request" in src:
    print("  = portal ticket actions: already")
elif OLD_MR in src:
    src = src.replace(OLD_MR, NEW_MR, 1)
    print("  + portal ticket actions: added")
else:
    print("  ! meeting-requests pattern NOT FOUND")

P.write_text(src, encoding="utf-8")

print()
print("=" * 60)
print("DONE")
print("=" * 60)
print()
print("Next (backend):")
print("  .venv\\Scripts\\python.exe manage.py makemigrations projects")
print("  .venv\\Scripts\\python.exe manage.py migrate")
print("  .venv\\Scripts\\python.exe manage.py check")
print()
print("Then verify URLs:")
print("  .venv\\Scripts\\python.exe manage.py shell -c \"from django.urls import resolve; print(resolve('/api/tickets/1/messages/')); print(resolve('/api/tickets/1/set-status/')); print(resolve('/api/portal/projects/DSP/tickets/1/')); print(resolve('/api/portal/projects/DSP/tickets/1/messages/')); print(resolve('/api/portal/projects/DSP/tickets/1/reopen/'))\"")