from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.crm.models import Lead, Activity
from apps.crm.serializers import LeadSerializer, ActivitySerializer


class LeadViewSet(viewsets.ModelViewSet):
    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Lead.objects.all()
        if user.tenant_id:
            return Lead.objects.filter(tenant_id=user.tenant_id)
        return Lead.objects.none()

    def perform_create(self, serializer):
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