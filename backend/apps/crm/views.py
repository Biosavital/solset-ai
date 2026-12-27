from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q

from apps.crm.models import Lead, Activity, ProjectLog
from apps.crm.serializers import (
    LeadSerializer,
    LeadCreateSerializer,
    ActivitySerializer,
    ProjectLogSerializer,
)


class LeadViewSet(viewsets.ModelViewSet):
    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action == "create":
            return LeadCreateSerializer
        return LeadSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            qs = Lead.objects.all()
        elif user.tenant_id:
            role = getattr(user, 'role', None)
            can_view_all = bool(role and (role.can_create_project or role.can_edit_project))
            if can_view_all:
                qs = Lead.objects.filter(tenant_id=user.tenant_id)
            else:
                qs = Lead.objects.filter(tenant_id=user.tenant_id, owner=user)
        else:
            return Lead.objects.none()

        status_filter = self.request.query_params.get('status')
        if status_filter and status_filter != 'all':
            qs = qs.filter(status=status_filter)

        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(
                Q(title__icontains=search) |
                Q(contact_name__icontains=search) |
                Q(phone__icontains=search) |
                Q(source__icontains=search) |
                Q(code__icontains=search)
            )

        ordering = self.request.query_params.get('ordering', '-created_at')
        allowed_fields = {
            'title', '-title',
            'contact_name', '-contact_name',
            'status', '-status',
            'created_at', '-created_at',
            'updated_at', '-updated_at',
        }
        if ordering in allowed_fields:
            qs = qs.order_by(ordering)

        return qs

    def paginate_queryset(self, queryset):
        if self.request.query_params.get('all') == 'true':
            return None
        return super().paginate_queryset(queryset)

    def perform_create(self, serializer):
        from core.plans import enforce_lead_limit
        enforce_lead_limit(self.request.user.tenant)
        serializer.save(owner=self.request.user, tenant=self.request.user.tenant)


    @action(detail=True, methods=['get', 'post'])
    def activities(self, request, pk=None):
        lead = self.get_object()
        if request.method == 'GET':
            qs = lead.activities.all()
            return Response(ActivitySerializer(qs, many=True).data)
        serializer = ActivitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(lead=lead, created_by=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get', 'post'])
    def logs(self, request, pk=None):
        lead = self.get_object()
        if request.method == 'GET':
            qs = lead.logs.all()
            return Response(ProjectLogSerializer(qs, many=True).data)
        serializer = ProjectLogSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(lead=lead, created_by=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ActivityViewSet(viewsets.ModelViewSet):
    serializer_class = ActivitySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            qs = Activity.objects.all()
        elif user.tenant_id:
            qs = Activity.objects.filter(lead__tenant_id=user.tenant_id)
        else:
            return Activity.objects.none()

        is_done = self.request.query_params.get('is_done')
        if is_done is not None:
            if is_done.lower() == 'true':
                qs = qs.filter(is_done=True)
            elif is_done.lower() == 'false':
                qs = qs.filter(is_done=False)
        return qs


class ProjectLogViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectLogSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return ProjectLog.objects.all()
        if user.tenant_id:
            return ProjectLog.objects.filter(lead__tenant_id=user.tenant_id)
        return ProjectLog.objects.none()
