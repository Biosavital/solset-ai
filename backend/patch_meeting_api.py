"""
Phase 3-E backend: MeetingRequestViewSet + serializer updates.
Run from: D:\\solset-ir\\source\\backend
    .venv\\Scripts\\python.exe patch_meeting_api.py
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
print("PHASE 3-E BACKEND PATCH")
print("=" * 60)
print()

print("[1] serializers.py — MeetingRequestSerializer + project_code:")
P = Path("apps/projects/serializers.py")
patch(
    P,
    '''class MeetingRequestSerializer(serializers.ModelSerializer):
    requested_by_email = serializers.SerializerMethodField()
    requested_by_type = serializers.SerializerMethodField()
    responded_by_email = serializers.SerializerMethodField()

    class Meta:
        model = MeetingRequest
        fields = (
            "id", "proposed_date", "purpose", "status",
            "requested_by_email", "requested_by_type", "response_note",
            "responded_by_email", "responded_at", "created_at",
        )''',
    '''class MeetingRequestSerializer(serializers.ModelSerializer):
    project_code = serializers.CharField(source="project.code", read_only=True)
    requested_by_email = serializers.SerializerMethodField()
    requested_by_type = serializers.SerializerMethodField()
    responded_by_email = serializers.SerializerMethodField()

    class Meta:
        model = MeetingRequest
        fields = (
            "id", "project_code", "proposed_date", "purpose", "status",
            "requested_by_email", "requested_by_type", "response_note",
            "responded_by_email", "responded_at", "created_at",
        )''',
    "MeetingRequestSerializer + project_code",
)

print()
print("[2] serializers.py — ProjectDetailSerializer + meeting_requests_count:")

patch(
    P,
    '''    tickets_count = serializers.SerializerMethodField()
    overall_progress = serializers.SerializerMethodField()''',
    '''    tickets_count = serializers.SerializerMethodField()
    meeting_requests_count = serializers.SerializerMethodField()
    overall_progress = serializers.SerializerMethodField()''',
    "field declaration",
)

patch(
    P,
    '''    def get_tickets_count(self, obj):
        return obj.tickets.count()''',
    '''    def get_tickets_count(self, obj):
        return obj.tickets.count()

    def get_meeting_requests_count(self, obj):
        return obj.meeting_requests.count()''',
    "get_meeting_requests_count method",
)

patch(
    P,
    '''            "payments_count", "tickets_count", "overall_progress",''',
    '''            "payments_count", "tickets_count", "meeting_requests_count", "overall_progress",''',
    "fields tuple",
)

print()
print("[3] views.py — MeetingRequestViewSet + timezone import:")

P = Path("apps/projects/views.py")
src = P.read_text(encoding="utf-8")

if "from django.utils import timezone" not in src:
    src = src.replace(
        "from django.utils.dateparse import parse_datetime",
        "from django.utils import timezone\nfrom django.utils.dateparse import parse_datetime",
        1,
    )
    print("  + timezone import")
else:
    print("  = timezone import already")

if "class MeetingRequestViewSet" in src:
    print("  = MeetingRequestViewSet already")
else:
    NEW_CLASS = '''

class MeetingRequestViewSet(viewsets.ReadOnlyModelViewSet):
    """List all meeting requests (internal only) + respond."""
    serializer_class = MeetingRequestSerializer
    permission_classes = [IsAuthenticated, IsInternalUser]

    def get_queryset(self):
        qs = MeetingRequest.objects.all().select_related(
            "project", "requested_by", "requested_by_client", "responded_by",
        )
        u = self.request.user
        if not u.is_superuser:
            qs = qs.filter(project__tenant_id=u.tenant_id)
        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs

    @action(detail=True, methods=["post"])
    def respond(self, request, pk=None):
        mr = self.get_object()
        if mr.status != "pending":
            return Response(
                {"detail": "only pending meeting requests can be responded"},
                status=400,
            )
        new_status = request.data.get("status")
        if new_status not in ("approved", "rejected"):
            return Response(
                {"detail": "status must be 'approved' or 'rejected'"},
                status=400,
            )
        mr.status = new_status
        mr.response_note = (request.data.get("response_note") or "").strip()
        mr.responded_by = request.user
        mr.responded_at = timezone.now()
        mr.save()
        return Response(MeetingRequestSerializer(mr).data)
'''
    src = src.rstrip() + NEW_CLASS
    P.write_text(src, encoding="utf-8")
    print("  + MeetingRequestViewSet: added")

print()
print("[4] urls.py — register meeting-requests route:")

P = Path("apps/projects/urls.py")
patch(
    P,
    "from apps.projects.views import ProjectViewSet, TicketViewSet",
    "from apps.projects.views import ProjectViewSet, TicketViewSet, MeetingRequestViewSet",
    "import MeetingRequestViewSet",
)
patch(
    P,
    'router.register("tickets", TicketViewSet, basename="ticket")',
    'router.register("tickets", TicketViewSet, basename="ticket")\nrouter.register("meeting-requests", MeetingRequestViewSet, basename="meeting-request")',
    "route registration",
)

print()
print("=" * 60)
print("DONE")
print("=" * 60)
print()
print("Test:")
print('  .venv\\Scripts\\python.exe manage.py check')
print('  .venv\\Scripts\\python.exe manage.py shell -c "from django.urls import resolve; print(resolve(\'/api/meeting-requests/\'))"')