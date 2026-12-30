from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.crm.models import Lead, Activity, ProjectLog, PublicInquiry
from apps.crm.permissions import InquiryAccessPermission
from apps.crm.serializers import (
    LeadSerializer,
    LeadCreateSerializer,
    ActivitySerializer,
    ProjectLogSerializer,
    PublicInquiryAckSerializer,
    PublicInquiryCreateSerializer,
    PublicInquiryDetailSerializer,
    PublicInquiryListSerializer,
    PublicInquiryUpdateSerializer,
    InquiryConvertSerializer,
)
from apps.crm.throttles import PublicInquiryThrottle
from apps.projects.services.sites import materialize_inquiry_sites
from core.audit import log_audit
from core.models import Tenant
from core.plans import enforce_lead_limit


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


# ===== Public Inquiry intake (DEV-04) =====


class PublicInquiryCreateView(APIView):
    """Unauthenticated public inquiry submission (rate-limited)."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [PublicInquiryThrottle]

    def post(self, request):
        tenant_code = (getattr(settings, "PUBLIC_INQUIRY_TENANT_CODE", "") or "").strip()
        if not tenant_code:
            return Response(
                {"detail": "سرویس ثبت درخواست عمومی پیکربندی نشده است."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        tenant = Tenant.objects.filter(code__iexact=tenant_code).first()
        if tenant is None:
            return Response(
                {"detail": "فضای کاری تنظیم‌شده برای ثبت درخواست عمومی یافت نشد."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        serializer = PublicInquiryCreateSerializer(
            data=request.data,
            context={
                "tenant": tenant,
                "consent_version": settings.PUBLIC_INQUIRY_CONSENT_VERSION,
                "privacy_url": settings.PUBLIC_INQUIRY_PRIVACY_URL,
            },
        )
        serializer.is_valid(raise_exception=True)
        inquiry = serializer.save()
        log_audit(
            request=request,
            action="create",
            model_name="PublicInquiry",
            object_id=inquiry.id,
            object_code=inquiry.reference,
            classification="confidential",
            tenant=tenant,
            changes={
                "status": inquiry.status,
                "source": inquiry.source,
                "intake_mode": inquiry.intake_mode,
            },
        )
        return Response(
            PublicInquiryAckSerializer(inquiry).data,
            status=status.HTTP_201_CREATED,
        )


def _build_inquiry_lead_notes(inquiry):
    lines = [
        f"درخواست عمومی: {inquiry.reference}",
        f"ایمیل: {inquiry.email}",
        f"شرکت: {inquiry.company or '-'}",
        f"حالت ورودی: {inquiry.intake_mode}",
        f"ظرفیت هر واحد (kW): {inquiry.capacity_per_unit_kw if inquiry.capacity_per_unit_kw is not None else '-'}",
        f"تعداد واحد: {inquiry.unit_count}",
        f"ظرفیت کل (kW): {inquiry.total_capacity_kw}",
        f"تعداد سایت: {inquiry.site_count}",
        f"استان: {inquiry.province or '-'}",
        f"شهر: {inquiry.city or '-'}",
        f"نوع نصب: {inquiry.installation_type}",
        f"نوع قرارداد: {inquiry.contract_type}",
        f"تأمین مالی: {inquiry.financing_type}",
        f"توضیحات: {inquiry.description or '-'}",
    ]
    if inquiry.province_distribution:
        distribution = ", ".join(
            f"{province}: {units}"
            for province, units in inquiry.province_distribution.items()
        )
        lines.append(f"پراکندگی استانی: {distribution}")
    if inquiry.consent_version:
        lines.append(f"نسخه رضایت‌نامه: {inquiry.consent_version}")
    sites = list(inquiry.sites.all())
    if sites:
        lines.append("سایت‌ها:")
        for site in sites:
            label = site.name or f"سایت {site.id}"
            lines.append(
                f"- {label}: {site.province}/{site.city}، "
                f"{site.unit_count} واحد × {site.capacity_per_unit_kw} kW"
            )
    return "\n".join(lines)


class PublicInquiryViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = [IsAuthenticated, InquiryAccessPermission]
    http_method_names = ["get", "patch", "post", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        qs = PublicInquiry.objects.select_related(
            "tenant", "assigned_to", "converted_lead", "converted_by",
        )
        if user.is_superuser:
            pass
        elif user.tenant_id:
            qs = qs.filter(tenant_id=user.tenant_id)
        else:
            return PublicInquiry.objects.none()

        status_filter = self.request.query_params.get("status")
        if status_filter and status_filter != "all":
            qs = qs.filter(status=status_filter)
        source_filter = self.request.query_params.get("source")
        if source_filter and source_filter != "all":
            qs = qs.filter(source=source_filter)
        province_filter = self.request.query_params.get("province")
        if province_filter:
            qs = qs.filter(province__icontains=province_filter)
        assigned = self.request.query_params.get("assigned_to")
        if assigned == "me":
            qs = qs.filter(assigned_to=self.request.user)
        elif assigned == "unassigned":
            qs = qs.filter(assigned_to__isnull=True)
        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(
                Q(reference__icontains=search)
                | Q(title__icontains=search)
                | Q(full_name__icontains=search)
                | Q(company__icontains=search)
                | Q(email__icontains=search)
                | Q(phone__icontains=search)
            )
        ordering = self.request.query_params.get("ordering", "-created_at")
        allowed_ordering = {
            "created_at", "-created_at",
            "updated_at", "-updated_at",
            "status", "-status",
        }
        if ordering in allowed_ordering:
            qs = qs.order_by(ordering)
        return qs

    def get_serializer_class(self):
        if self.action == "list":
            return PublicInquiryListSerializer
        if self.action == "retrieve":
            return PublicInquiryDetailSerializer
        if self.action in ("update", "partial_update"):
            return PublicInquiryUpdateSerializer
        return PublicInquiryDetailSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if getattr(self, "action", None) in ("update", "partial_update"):
            obj = self.get_object()
            context["tenant"] = obj.tenant
        return context

    def perform_update(self, serializer):
        inquiry = serializer.save()
        log_audit(
            request=self.request,
            action="update",
            model_name="PublicInquiry",
            object_id=inquiry.id,
            object_code=inquiry.reference,
            classification="confidential",
            tenant=inquiry.tenant,
            changes={
                "status": inquiry.status,
                "assigned_to": inquiry.assigned_to_id,
                "admin_notes_changed": "admin_notes" in serializer.validated_data,
            },
        )

    @action(detail=True, methods=["post"])
    def convert(self, request, pk=None):
        # get_object() applies tenant scoping (cross-tenant => 404) and
        # InquiryAccessPermission already required can_create_project.
        inquiry_obj = self.get_object()
        with transaction.atomic():
            inquiry = (
                PublicInquiry.objects.select_for_update()
                .select_related("tenant", "converted_lead")
                .get(pk=inquiry_obj.pk)
            )

            if inquiry.converted_lead_id:
                lead = inquiry.converted_lead
                return Response(
                    {
                        "created": False,
                        "inquiry": PublicInquiryDetailSerializer(inquiry).data,
                        "lead": LeadSerializer(lead).data,
                        "sites_created": 0,
                    },
                    status=status.HTTP_200_OK,
                )
            if inquiry.status == PublicInquiry.Status.CONVERTED:
                return Response(
                    {"detail": "این درخواست قبلاً تبدیل شده اما سرنخ مرتبط حذف شده است."},
                    status=status.HTTP_409_CONFLICT,
                )
            if inquiry.status in (
                PublicInquiry.Status.REJECTED,
                PublicInquiry.Status.SPAM,
            ):
                return Response(
                    {"detail": "درخواست ردشده یا اسپم باید ابتدا به وضعیت بررسی‌شده برگردد."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            convert_serializer = InquiryConvertSerializer(
                data=request.data,
                context={"tenant": inquiry.tenant, "request": request},
            )
            convert_serializer.is_valid(raise_exception=True)
            owner = convert_serializer.validated_data.get("owner") or request.user

            enforce_lead_limit(inquiry.tenant)
            lead = Lead.objects.create(
                tenant=inquiry.tenant,
                title=inquiry.title,
                contact_name=inquiry.full_name,
                phone=inquiry.phone,
                source="public_inquiry",
                status="new",
                notes=_build_inquiry_lead_notes(inquiry),
                owner=owner,
            )
            inquiry.status = PublicInquiry.Status.CONVERTED
            inquiry.converted_lead = lead
            inquiry.converted_by = request.user
            inquiry.converted_at = timezone.now()
            inquiry.save(
                update_fields=[
                    "status", "converted_lead", "converted_by",
                    "converted_at", "updated_at",
                ]
            )
            log_audit(
                request=request,
                action="create",
                model_name="Lead",
                object_id=lead.id,
                object_code=lead.code,
                classification="confidential",
                tenant=inquiry.tenant,
                changes={
                    "public_inquiry_id": inquiry.id,
                    "public_inquiry_reference": inquiry.reference,
                    "inquiry_status": inquiry.status,
                },
            )
            materialized = materialize_inquiry_sites(
                inquiry, lead, actor=request.user, request=request,
            )

        inquiry = self.get_queryset().get(pk=inquiry.pk)
        return Response(
            {
                "created": True,
                "inquiry": PublicInquiryDetailSerializer(inquiry).data,
                "lead": LeadSerializer(lead).data,
                "sites_created": materialized["created"],
            },
            status=status.HTTP_201_CREATED,
        )
