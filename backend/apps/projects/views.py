import uuid
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.projects.models import (
    Project, Ticket, MeetingRequest, TicketMessage, Document,
    Program, Package, Site,
    DeliveryRecord, InstallationUnit,
)
from apps.projects.permissions import (
    DeliveryAccessPermission, IsInternalUser, SiteAccessPermission,
)
from apps.projects.serializers import (
    ProjectSerializer, ProjectDetailSerializer,
    MilestoneSerializer, DocumentSerializer, PaymentSerializer,
    WorkflowLogSerializer, TicketSerializer, TicketMessageSerializer, MeetingRequestSerializer,
    ProcurementItemSerializer, ProgressSnapshotSerializer,
    TransitionInputSerializer, MeetingTransitionInputSerializer,
    ProgramSerializer, PackageSerializer, SiteSerializer, SiteMapSerializer,
    DeliveryRecordSerializer, InstallationUnitSerializer,
    DeliveryCreateSerializer, DeliveryTransitionSerializer,
    InstallationUnitCreateSerializer,
)
from apps.projects.services.delivery import (
    add_installation_unit, create_delivery, delete_unit,
    install_unit, transition_delivery, verify_unit,
)
from apps.projects.services.sites import adopt_lead_sites
from core.audit import log_audit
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

# ===== DEV-05: Program / Package / Site API =====

SCALE_BAND_RANGES = {
    "micro": (None, Decimal("1000")),
    "small": (Decimal("1000"), Decimal("5000")),
    "medium": (Decimal("5000"), Decimal("30000")),
    "large": (Decimal("30000"), None),
}


def _tenant_scoped(model_qs, user, tenant_field="tenant_id"):
    if getattr(user, "is_superuser", False):
        return model_qs
    tenant_id = getattr(user, "tenant_id", None)
    if not tenant_id:
        return model_qs.none()
    return model_qs.filter(**{tenant_field: tenant_id})


def _decimal_param(value):
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _filter_programs(qs, params):
    project = params.get("project")
    if project:
        query = Q(project__code=project)
        try:
            query |= Q(project_id=uuid.UUID(str(project)))
        except (ValueError, TypeError):
            pass
        qs = qs.filter(query)
    status_filter = params.get("status")
    if status_filter:
        qs = qs.filter(status=status_filter)
    lead = params.get("lead")
    if lead and str(lead).isdigit():
        qs = qs.filter(project__lead_id=int(lead))
    search = (params.get("search") or "").strip()
    if search:
        qs = qs.filter(
            Q(code__icontains=search)
            | Q(name__icontains=search)
            | Q(description__icontains=search)
            | Q(project__code__icontains=search)
            | Q(project__name__icontains=search)
        )
    return qs


def _filter_sites(qs, params):
    for field in ("province", "city", "status", "installation_type"):
        value = params.get(field)
        if value:
            qs = qs.filter(**{field: value})
    for field in ("program", "package", "lead"):
        value = params.get(field)
        if value:
            if not str(value).isdigit():
                return qs.none()
            qs = qs.filter(**{f"{field}_id": int(value)})
    project = params.get("project") or params.get("project_code")
    if project:
        query = Q(program__project__code=project)
        try:
            query |= Q(program__project_id=uuid.UUID(str(project)))
        except (ValueError, TypeError):
            pass
        qs = qs.filter(query)
    scale = (params.get("scale") or params.get("scale_band") or "").strip().lower()
    if scale in SCALE_BAND_RANGES:
        low, high = SCALE_BAND_RANGES[scale]
        if low is not None:
            qs = qs.filter(total_capacity_kw__gt=low)
        if high is not None:
            qs = qs.filter(total_capacity_kw__lte=high)
    min_capacity = _decimal_param(
        params.get("min_capacity") or params.get("capacity_min")
    )
    if min_capacity is not None:
        qs = qs.filter(total_capacity_kw__gte=min_capacity)
    max_capacity = _decimal_param(
        params.get("max_capacity") or params.get("capacity_max")
    )
    if max_capacity is not None:
        qs = qs.filter(total_capacity_kw__lte=max_capacity)
    search = (params.get("search") or "").strip()
    if search:
        qs = qs.filter(
            Q(code__icontains=search)
            | Q(name__icontains=search)
            | Q(province__icontains=search)
            | Q(city__icontains=search)
            | Q(address__icontains=search)
            | Q(program__code__icontains=search)
            | Q(program__name__icontains=search)
            | Q(lead__title__icontains=search)
        )
    ordering = params.get("ordering")
    allowed_ordering = {
        "id", "-id", "name", "-name", "province", "-province",
        "total_capacity_kw", "-total_capacity_kw",
        "created_at", "-created_at", "updated_at", "-updated_at",
    }
    if ordering in allowed_ordering:
        qs = qs.order_by(ordering)
    return qs


class ProgramViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ProgramSerializer
    permission_classes = [IsAuthenticated, SiteAccessPermission]

    def get_queryset(self):
        qs = Program.objects.all().select_related(
            "tenant", "project", "project__lead", "created_by",
        ).prefetch_related("packages", "sites")
        qs = _tenant_scoped(qs, self.request.user)
        if self.action == "list":
            qs = _filter_programs(qs, self.request.query_params)
        return qs

    def perform_create(self, serializer):
        obj = serializer.save()
        log_audit(
            request=self.request,
            action="create",
            model_name="Program",
            object_id=obj.id,
            object_code=obj.code,
            classification="internal",
            tenant=obj.tenant,
            changes={
                "name": obj.name,
                "status": obj.status,
                "project_id": str(obj.project_id),
            },
        )

    def perform_update(self, serializer):
        obj = serializer.save()
        log_audit(
            request=self.request,
            action="update",
            model_name="Program",
            object_id=obj.id,
            object_code=obj.code,
            classification="internal",
            tenant=obj.tenant,
            changes={"name": obj.name, "status": obj.status},
        )

    @action(detail=True, methods=["post"], url_path="adopt-lead-sites")
    def adopt_lead_sites(self, request, pk=None):
        program = self.get_object()
        result = adopt_lead_sites(program, actor=request.user, request=request)
        fresh = Program.objects.select_related(
            "tenant", "project", "project__lead", "created_by",
        ).prefetch_related("packages", "sites").get(pk=program.pk)
        return Response({
            **result,
            "program": ProgramSerializer(
                fresh, context=self.get_serializer_context()
            ).data,
        })


class PackageViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = PackageSerializer
    permission_classes = [IsAuthenticated, SiteAccessPermission]

    def get_queryset(self):
        qs = Package.objects.all().select_related("program", "program__project")
        qs = _tenant_scoped(qs, self.request.user, "program__tenant_id")
        if self.action == "list":
            params = self.request.query_params
            program = params.get("program")
            if program:
                if not str(program).isdigit():
                    return qs.none()
                qs = qs.filter(program_id=int(program))
            province = params.get("province")
            if province:
                qs = qs.filter(province=province)
            search = (params.get("search") or "").strip()
            if search:
                qs = qs.filter(
                    Q(name__icontains=search)
                    | Q(province__icontains=search)
                    | Q(program__code__icontains=search)
                    | Q(program__name__icontains=search)
                )
        return qs

    def perform_create(self, serializer):
        obj = serializer.save()
        log_audit(
            request=self.request,
            action="create",
            model_name="Package",
            object_id=obj.id,
            object_code=obj.name,
            classification="internal",
            tenant=obj.program.tenant,
            changes={
                "program_id": obj.program_id,
                "name": obj.name,
                "province": obj.province,
            },
        )

    def perform_update(self, serializer):
        obj = serializer.save()
        log_audit(
            request=self.request,
            action="update",
            model_name="Package",
            object_id=obj.id,
            object_code=obj.name,
            classification="internal",
            tenant=obj.program.tenant,
            changes={
                "program_id": obj.program_id,
                "name": obj.name,
                "province": obj.province,
            },
        )


class SiteViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = SiteSerializer
    permission_classes = [IsAuthenticated, SiteAccessPermission]

    def _base_queryset(self):
        qs = Site.objects.all().select_related(
            "tenant", "program", "program__project", "package",
            "lead", "source_inquiry_site__inquiry", "created_by",
        )
        return _tenant_scoped(qs, self.request.user)

    def get_queryset(self):
        qs = self._base_queryset()
        if self.action == "list":
            qs = _filter_sites(qs, self.request.query_params)
            if "ordering" not in self.request.query_params:
                qs = qs.order_by("id")
        return qs

    def perform_create(self, serializer):
        obj = serializer.save()
        log_audit(
            request=self.request,
            action="create",
            model_name="Site",
            object_id=obj.id,
            object_code=obj.code,
            classification="confidential",
            tenant=obj.tenant,
            changes={
                "program_id": obj.program_id,
                "lead_id": obj.lead_id,
                "province": obj.province,
                "city": obj.city,
                "total_capacity_kw": str(obj.total_capacity_kw),
                "status": obj.status,
            },
        )

    def perform_update(self, serializer):
        obj = serializer.save()
        log_audit(
            request=self.request,
            action="update",
            model_name="Site",
            object_id=obj.id,
            object_code=obj.code,
            classification="confidential",
            tenant=obj.tenant,
            changes={
                "program_id": obj.program_id,
                "lead_id": obj.lead_id,
                "status": obj.status,
                "total_capacity_kw": str(obj.total_capacity_kw),
            },
        )

    @action(detail=False, methods=["get"], url_path="map")
    def map(self, request):
        qs = _filter_sites(self._base_queryset(), request.query_params)
        sites = list(qs.order_by("id"))
        mapped = [
            site for site in sites
            if site.latitude is not None and site.longitude is not None
        ]
        unmapped_count = len(sites) - len(mapped)
        total_capacity = sum(
            (site.total_capacity_kw or Decimal("0") for site in sites),
            Decimal("0"),
        )
        total_units = sum(site.unit_count for site in sites)
        province_totals = {}
        for site in sites:
            row = province_totals.setdefault(
                site.province, {"province": site.province, "site_count": 0,
                                "unit_count": 0, "total_capacity_kw": Decimal("0")}
            )
            row["site_count"] += 1
            row["unit_count"] += site.unit_count
            row["total_capacity_kw"] += site.total_capacity_kw or Decimal("0")
        by_province = [
            {**row, "total_capacity_kw": f"{row['total_capacity_kw'].quantize(Decimal('0.01'))}"}
            for row in sorted(
                province_totals.values(),
                key=lambda item: (-item["total_capacity_kw"], item["province"]),
            )
        ]
        by_status = {choice: 0 for choice, _label in Site.Status.choices}
        for site in sites:
            by_status[site.status] = by_status.get(site.status, 0) + 1
        return Response({
            "count": len(mapped),
            "unmapped_count": unmapped_count,
            "total_count": len(sites),
            "total_capacity_kw": f"{total_capacity.quantize(Decimal('0.01'))}",
            "total_units": total_units,
            "features": SiteMapSerializer(mapped, many=True).data,
            "by_province": by_province,
            "by_status": by_status,
        })


# ===== DEV-08b: Delivery + Installation Units API =====


class DeliveryViewSet(viewsets.ReadOnlyModelViewSet):
    """DeliveryRecord CRUD-lite: list/retrieve/create + transition + units."""

    serializer_class = DeliveryRecordSerializer
    permission_classes = [IsAuthenticated, DeliveryAccessPermission]

    def get_queryset(self):
        qs = DeliveryRecord.objects.all().select_related(
            "tenant", "project", "site", "created_by", "updated_by",
        )
        qs = _tenant_scoped(qs, self.request.user)
        if self.action == "list":
            params = self.request.query_params
            status_filter = params.get("status")
            if status_filter:
                qs = qs.filter(status=status_filter)
            site = params.get("site") or params.get("site_id")
            if site:
                if not str(site).isdigit():
                    return qs.none()
                qs = qs.filter(site_id=int(site))
            project = params.get("project") or params.get("project_code")
            if project:
                query = Q(project__code=project)
                try:
                    query |= Q(project_id=uuid.UUID(str(project)))
                except (ValueError, TypeError):
                    pass
                qs = qs.filter(query)
        return qs

    def create(self, request, *args, **kwargs):
        ser = DeliveryCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        delivery = create_delivery(
            site_id=ser.validated_data["site_id"],
            user=request.user,
            request=request,
            notes=ser.validated_data.get("notes", ""),
        )
        return Response(
            DeliveryRecordSerializer(
                delivery, context=self.get_serializer_context(),
            ).data,
            status=201,
        )

    @action(detail=True, methods=["get"])
    def units(self, request, pk=None):
        delivery = self.get_object()
        units = delivery.units.select_related(
            "installed_by", "verified_by", "tenant",
        )
        return Response(
            InstallationUnitSerializer(
                units, many=True, context=self.get_serializer_context(),
            ).data,
        )

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        delivery = self.get_object()
        ser = DeliveryTransitionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        updated = transition_delivery(
            delivery_id=delivery.pk,
            to_status=ser.validated_data["to_status"],
            user=request.user,
            note=ser.validated_data.get("note", ""),
            request=request,
        )
        return Response(
            DeliveryRecordSerializer(
                updated, context=self.get_serializer_context(),
            ).data,
        )


class InstallationUnitViewSet(viewsets.ReadOnlyModelViewSet):
    """InstallationUnit lifecycle: list/retrieve/create + install/verify/delete."""

    serializer_class = InstallationUnitSerializer
    permission_classes = [IsAuthenticated, DeliveryAccessPermission]

    def get_queryset(self):
        qs = InstallationUnit.objects.all().select_related(
            "tenant", "delivery", "delivery__project", "delivery__site",
            "installed_by", "verified_by",
        )
        qs = _tenant_scoped(qs, self.request.user)
        if self.action == "list":
            params = self.request.query_params
            delivery = params.get("delivery") or params.get("delivery_id")
            if delivery:
                if not str(delivery).isdigit():
                    return qs.none()
                qs = qs.filter(delivery_id=int(delivery))
            status_filter = params.get("status")
            if status_filter:
                qs = qs.filter(status=status_filter)
            unit_type = params.get("unit_type")
            if unit_type:
                qs = qs.filter(unit_type=unit_type)
            project = params.get("project") or params.get("project_code")
            if project:
                query = Q(delivery__project__code=project)
                try:
                    query |= Q(delivery__project_id=uuid.UUID(str(project)))
                except (ValueError, TypeError):
                    pass
                qs = qs.filter(query)
        return qs

    def create(self, request, *args, **kwargs):
        ser = InstallationUnitCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        unit = add_installation_unit(
            delivery_id=ser.validated_data["delivery_id"],
            unit_type=ser.validated_data["unit_type"],
            quantity=ser.validated_data.get("quantity", Decimal("1")),
            serial_number=ser.validated_data.get("serial_number", ""),
            notes=ser.validated_data.get("notes", ""),
            user=request.user,
            request=request,
        )
        return Response(
            InstallationUnitSerializer(
                unit, context=self.get_serializer_context(),
            ).data,
            status=201,
        )

    @action(detail=True, methods=["post"])
    def install(self, request, pk=None):
        unit = self.get_object()
        updated = install_unit(
            unit_id=unit.pk, user=request.user, request=request,
        )
        return Response(
            InstallationUnitSerializer(
                updated, context=self.get_serializer_context(),
            ).data,
        )

    @action(detail=True, methods=["post"])
    def verify(self, request, pk=None):
        unit = self.get_object()
        updated = verify_unit(
            unit_id=unit.pk, user=request.user, request=request,
        )
        return Response(
            InstallationUnitSerializer(
                updated, context=self.get_serializer_context(),
            ).data,
        )

    def destroy(self, request, *args, **kwargs):
        unit = self.get_object()
        delete_unit(unit_id=unit.pk, user=request.user, request=request)
        return Response(status=204)
