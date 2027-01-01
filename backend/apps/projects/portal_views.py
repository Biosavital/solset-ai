from django.utils.dateparse import parse_datetime
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.projects.models import Project, Ticket, TicketMessage, MeetingRequest, Document
from core.client_auth import IsClient
from apps.projects.serializers import (
    PortalProjectSerializer, PortalProjectDetailSerializer,
    MilestoneSerializer, DocumentSerializer,
    TicketSerializer, TicketMessageSerializer, MeetingRequestSerializer,
    PortalProcurementItemSerializer, PortalProgressSnapshotSerializer,
    PortalDeliverySerializer, PortalInstallationUnitSerializer,
)


class PortalProjectViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Client portal (PTS tenant, role=client).
    MVP: any published project visible.
    TODO Phase 3: link Client -> User, scope to that client's projects.
    """
    serializer_class = PortalProjectSerializer
    permission_classes = [IsClient]
    lookup_field = "code"

    def get_queryset(self):
        """فقط پروژه‌های منتشرشده که متعلق به Client JWT است."""
        client = getattr(self.request, '_client', None)
        if client is None:
            return Project.objects.none()
        return Project.objects.filter(
            status="published",
            client=client,
            tenant=client.tenant,
        ).select_related("client")
      
    def get_serializer_class(self):
        if self.action == "retrieve":
            return PortalProjectDetailSerializer
        return PortalProjectSerializer

    @action(detail=True, methods=["get"])
    def milestones(self, request, code=None):
        project = self.get_object()
        return Response(MilestoneSerializer(project.milestones.all(), many=True).data)

    @action(detail=True, methods=["get"])
    def wbs(self, request, code=None):
        """WBS L1 phases with weights + weighted progress."""
        project = self.get_object()
        items = project.milestones.filter(weight__gt=0).order_by("name")
        return Response({
            "items": MilestoneSerializer(items, many=True).data,
            "weighted_progress": project.weighted_progress,
        })

    @action(detail=True, methods=["get"])
    def procurement(self, request, code=None):
        """Long-lead procurement items (vendor/PO number hidden)."""
        project = self.get_object()
        qs = project.procurement_items.filter(is_long_lead=True)
        return Response(PortalProcurementItemSerializer(qs, many=True).data)

    @action(detail=True, methods=["get"])
    def reports(self, request, code=None):
        """Monthly progress snapshots."""
        project = self.get_object()
        qs = project.progress_snapshots.all()
        return Response(PortalProgressSnapshotSerializer(qs, many=True).data)

    @action(detail=True, methods=["get"])
    def documents(self, request, code=None):
        project = self.get_object()
        qs = project.documents.filter(
            visibility=Document.Visibility.CLIENT,
            status=Document.Status.PUBLISHED,
        )
        return Response(DocumentSerializer(qs, many=True).data)

    @action(detail=True, methods=["get", "post"])
    def tickets(self, request, code=None):
        project = self.get_object()
        if request.method == "GET":
            qs = project.tickets.filter(source=Ticket.Source.CLIENT)
            return Response(TicketSerializer(qs, many=True).data)
        subject = (request.data.get("subject") or "").strip()
        body = (request.data.get("body") or "").strip()
        if not subject or not body:
            return Response({"detail": "subject and body required"}, status=400)
        ticket = Ticket.objects.create(
            project=project,
            source=Ticket.Source.CLIENT,
            subject=subject,
            body=body,
            priority=request.data.get("priority", Ticket.Priority.NORMAL),
            created_by=None if getattr(request, "_client", None) else request.user,
            created_by_client=getattr(request, "_client", None),
        )
        return Response(TicketSerializer(ticket).data, status=201)

    @action(detail=True, methods=["get"], url_path=r"tickets/(?P<ticket_id>\d+)")
    def ticket_detail(self, request, code=None, ticket_id=None):
        project = self.get_object()
        ticket = project.tickets.filter(source=Ticket.Source.CLIENT, id=ticket_id).first()
        if not ticket:
            return Response({"detail": "ticket not found"}, status=404)
        return Response(TicketSerializer(ticket).data)

    @action(detail=True, methods=["post"], url_path=r"tickets/(?P<ticket_id>\d+)/messages")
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
            author_client=getattr(request, "_client", None),
            body=body,
        )
        return Response(TicketMessageSerializer(msg).data, status=201)

    @action(detail=True, methods=["post"], url_path=r"tickets/(?P<ticket_id>\d+)/reopen")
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
            requested_by=None if getattr(request, "_client", None) else request.user,
            requested_by_client=getattr(request, "_client", None),
            proposed_date=dt,
            purpose=purpose,
        )
        return Response(MeetingRequestSerializer(mr).data, status=201)

    # ----- DEV-08b: read-only portal delivery endpoints (Q4/Q5/Q12) -----

    @action(detail=True, methods=["get"])
    def deliveries(self, request, code=None):
        """Delivery records for this published project (units nested)."""
        project = self.get_object()
        qs = project.deliveries.prefetch_related("units").order_by("-created_at")
        return Response(PortalDeliverySerializer(qs, many=True).data)

    @action(
        detail=True, methods=["get"],
        url_path=r"deliveries/(?P<delivery_id>\d+)",
    )
    def delivery_detail(self, request, code=None, delivery_id=None):
        project = self.get_object()
        delivery = (
            project.deliveries.prefetch_related("units")
            .filter(pk=delivery_id).first()
        )
        if not delivery:
            return Response({"detail": "delivery not found"}, status=404)
        return Response(PortalDeliverySerializer(delivery).data)

    @action(
        detail=True, methods=["get"],
        url_path=r"deliveries/(?P<delivery_id>\d+)/units",
    )
    def delivery_units(self, request, code=None, delivery_id=None):
        project = self.get_object()
        delivery = project.deliveries.filter(pk=delivery_id).first()
        if not delivery:
            return Response({"detail": "delivery not found"}, status=404)
        units = delivery.units.all()
        return Response(PortalInstallationUnitSerializer(units, many=True).data)