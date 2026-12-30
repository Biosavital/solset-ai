from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.projects.models import (
    Project, Ticket, MeetingRequest, TicketMessage, Document,
)
from apps.projects.permissions import IsInternalUser
from apps.projects.serializers import (
    ProjectSerializer, ProjectDetailSerializer,
    MilestoneSerializer, DocumentSerializer, PaymentSerializer,
    WorkflowLogSerializer, TicketSerializer, TicketMessageSerializer, MeetingRequestSerializer,
    ProcurementItemSerializer, ProgressSnapshotSerializer,
    TransitionInputSerializer, MeetingTransitionInputSerializer,
)
from apps.workflow.services import (
    WorkflowError, transition, available_actions, next_state_preview,
)
from apps.workflow.models import WorkflowLog


class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated, IsInternalUser]
    lookup_field = "code"

    def get_queryset(self):
        qs = Project.objects.all().select_related("client")
        u = self.request.user
        if not u.is_superuser:
            if not u.tenant_id:
                return qs.none()
            qs = qs.filter(tenant_id=u.tenant_id)
        return qs

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ProjectDetailSerializer
        return ProjectSerializer

    @action(detail=True, methods=["post"])
    def transition(self, request, code=None):
        project = self.get_object()
        ser = TransitionInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            log = transition(
                project,
                ser.validated_data["action"],
                request.user,
                reason=ser.validated_data.get("reason", ""),
            )
        except WorkflowError as e:
            return Response({"detail": str(e)}, status=400)
        return Response({
            "log": WorkflowLogSerializer(log).data,
            "project": ProjectDetailSerializer(project).data,
        })

    @action(detail=True, methods=["get"], url_path="workflow-logs")
    def workflow_logs(self, request, code=None):
        project = self.get_object()
        logs = WorkflowLog.objects.filter(
            entity_type="project",
            entity_id=str(project.pk),
        ).order_by("created_at")
        return Response(WorkflowLogSerializer(logs, many=True).data)
    
    @action(detail=True, methods=["get"], url_path="available-actions")
    def available_actions_view(self, request, code=None):
        project = self.get_object()
        return Response({
            "actions": available_actions(project, request.user),
            "preview": next_state_preview(project, request.user),
        })

    @action(detail=True, methods=["get"])
    def milestones(self, request, code=None):
        project = self.get_object()
        return Response(MilestoneSerializer(project.milestones.all(), many=True).data)

    @action(detail=True, methods=["get"])
    def procurement(self, request, code=None):
        project = self.get_object()
        return Response(
            ProcurementItemSerializer(project.procurement_items.all(), many=True).data
        )

    @action(detail=True, methods=["get"])
    def reports(self, request, code=None):
        project = self.get_object()
        return Response(
            ProgressSnapshotSerializer(project.progress_snapshots.all(), many=True).data
        )

    @action(detail=True, methods=["get"])
    def documents(self, request, code=None):
        project = self.get_object()
        return Response(DocumentSerializer(project.documents.all(), many=True).data)

    @action(detail=True, methods=["get"])
    def payments(self, request, code=None):
        project = self.get_object()
        user = request.user
        role = getattr(user, "role", None)
        # Fail-closed: only superuser or an explicit can_view_all_money flag.
        # Missing role / missing flag must never grant access.
        if not (getattr(user, "is_superuser", False) or bool(getattr(role, "can_view_all_money", False))):
            return Response({"detail": "دسترسی کافی برای مشاهده اطلاعات مالی ندارید."}, status=403)
        return Response(PaymentSerializer(project.payments.all(), many=True).data)

    @action(detail=True, methods=["get", "post"])
    def tickets(self, request, code=None):
        project = self.get_object()
        if request.method == "GET":
            qs = project.tickets.all()
            u = request.user
            if not u.is_superuser:
                role = getattr(u, "role", None)
                if not (role and role.can_communicate_with_client):
                    qs = qs.filter(source=Ticket.Source.INTERNAL)
            return Response(TicketSerializer(qs, many=True).data)
        subject = (request.data.get("subject") or "").strip()
        body = (request.data.get("body") or "").strip()
        if not subject or not body:
            return Response({"detail": "subject and body required"}, status=400)
        ticket = Ticket.objects.create(
            project=project,
            source=Ticket.Source.INTERNAL,
            subject=subject,
            body=body,
            priority=request.data.get("priority", Ticket.Priority.NORMAL),
            created_by=request.user,
        )
        return Response(TicketSerializer(ticket).data, status=201)

    @action(detail=True, methods=["get", "post"], url_path="meeting-requests")
    def meeting_requests(self, request, code=None):
        project = self.get_object()
        if request.method == "GET":
            return Response(MeetingRequestSerializer(project.meeting_requests.all(), many=True).data)
        proposed = request.data.get("proposed_date")
        purpose = (request.data.get("purpose") or "").strip()
        if not proposed or not purpose:
            return Response({"detail": "proposed_date and purpose required"}, status=400)
        dt = parse_datetime(proposed)
        if not dt:
            return Response({"detail": "invalid proposed_date (ISO 8601)"}, status=400)
        mr = MeetingRequest.objects.create(
            project=project,
            requested_by=request.user,
            proposed_date=dt,
            purpose=purpose,
        )
        return Response(MeetingRequestSerializer(mr).data, status=201)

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
            if not u.tenant_id:
                return qs.none()
            qs = qs.filter(project__tenant_id=u.tenant_id)
            role = getattr(u, "role", None)
            if not (role and role.can_communicate_with_client):
                qs = qs.filter(source=Ticket.Source.INTERNAL)
        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        source_filter = self.request.query_params.get("source")
        if source_filter:
            qs = qs.filter(source=source_filter)
        return qs
       
    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        ticket = self.get_object()
        ser = TransitionInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            log = transition(
                ticket,
                ser.validated_data["action"],
                actor=request.user,
                reason=ser.validated_data.get("reason", ""),
            )
        except WorkflowError as e:
            return Response({"detail": str(e)}, status=400)
        return Response({
            "log": WorkflowLogSerializer(log).data,
            "ticket": TicketSerializer(ticket).data,
        })

    @action(detail=True, methods=["get"], url_path="available-actions")
    def available_actions_view(self, request, pk=None):
        ticket = self.get_object()
        return Response({
            "actions": available_actions(ticket, request.user),
            "preview": next_state_preview(ticket, request.user),
        })

class MeetingRequestViewSet(viewsets.ReadOnlyModelViewSet):
    """List all meeting requests (internal only) + workflow transition."""
    serializer_class = MeetingRequestSerializer
    permission_classes = [IsAuthenticated, IsInternalUser]

    def get_queryset(self):
        qs = MeetingRequest.objects.all().select_related(
            "project", "requested_by", "requested_by_client", "responded_by",
        )
        u = self.request.user
        if not u.is_superuser:
            if not u.tenant_id:
                return qs.none()
            qs = qs.filter(project__tenant_id=u.tenant_id)
            role = getattr(u, "role", None)
            if not (role and role.can_communicate_with_client):
                qs = qs.filter(requested_by_client__isnull=True)
        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        mr = self.get_object()
        ser = MeetingTransitionInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        try:
            with transaction.atomic():
                log = transition(
                    mr,
                    data["action"],
                    actor=request.user,
                    reason=data.get("reason", ""),
                )
                if mr.status in (
                    MeetingRequest.Status.APPROVED,
                    MeetingRequest.Status.REJECTED,
                ):
                    mr.response_note = data.get("response_note", "")
                    mr.responded_by = request.user
                    mr.responded_at = timezone.now()
                    mr.save(update_fields=[
                        "response_note", "responded_by", "responded_at",
                    ])
        except WorkflowError as e:
            return Response({"detail": str(e)}, status=400)
        return Response({
            "log": WorkflowLogSerializer(log).data,
            "meeting_request": MeetingRequestSerializer(mr).data,
        })

    @action(detail=True, methods=["get"], url_path="available-actions")
    def available_actions_view(self, request, pk=None):
        mr = self.get_object()
        return Response({
            "actions": available_actions(mr, request.user),
            "preview": next_state_preview(mr, request.user),
        })


class DocumentViewSet(viewsets.ReadOnlyModelViewSet):
    """Documents across all projects in the user's tenant (internal only)."""
    serializer_class = DocumentSerializer
    permission_classes = [IsAuthenticated, IsInternalUser]

    def get_queryset(self):
        qs = Document.objects.all().select_related("project", "uploaded_by")
        u = self.request.user
        if not u.is_superuser:
            if not u.tenant_id:
                return qs.none()
            qs = qs.filter(project__tenant_id=u.tenant_id)
        return qs

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        doc = self.get_object()
        ser = TransitionInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            log = transition(
                doc,
                ser.validated_data["action"],
                actor=request.user,
                reason=ser.validated_data.get("reason", ""),
            )
        except WorkflowError as e:
            return Response({"detail": str(e)}, status=400)
        return Response({
            "log": WorkflowLogSerializer(log).data,
            "document": DocumentSerializer(doc).data,
        })

    @action(detail=True, methods=["get"], url_path="available-actions")
    def available_actions_view(self, request, pk=None):
        doc = self.get_object()
        return Response({
            "actions": available_actions(doc, request.user),
            "preview": next_state_preview(doc, request.user),
        })
