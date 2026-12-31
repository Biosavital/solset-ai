import os

from django.contrib.auth import get_user_model
from django.db.models import Q
from django.http import FileResponse
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.engineering.models import (
    EngineeringAssessment,
    EngineeringAttachment,
    EngineeringReportVersion,
)
from apps.engineering.permissions import EngineeringAccessPermission
from apps.engineering.serializers import (
    EngineeringAssessmentSerializer,
    EngineeringAttachmentSerializer,
    EngineeringReportCreateSerializer,
    EngineeringReportVersionSerializer,
    EscalationInputSerializer,
)
from apps.engineering.services import (
    EngineeringError,
    EngineeringPermissionError,
    approve_report,
    create_report_version,
    escalate_assessment,
    publish_report,
    reject_report,
    submit_report,
)
from core.audit import log_audit

User = get_user_model()


def _name(user):
    if user is None:
        return ""
    return user.full_name or user.email or ""


class EngineeringAssessmentViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = EngineeringAssessmentSerializer
    permission_classes = [IsAuthenticated, EngineeringAccessPermission]

    def get_queryset(self):
        qs = EngineeringAssessment.objects.select_related(
            "tenant", "inquiry", "lead", "project", "site",
            "responsible_engineer", "assigned_approver",
            "escalated_to", "created_by",
        )
        user = self.request.user
        if not user.is_superuser:
            if not user.tenant_id:
                return qs.none()
            qs = qs.filter(tenant_id=user.tenant_id)
        for param in ("inquiry", "lead", "project", "site"):
            value = self.request.query_params.get(param)
            if value:
                try:
                    qs = qs.filter(**{param: int(value)})
                except (TypeError, ValueError):
                    return qs.none()
        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(
                Q(title__icontains=search) | Q(scope_summary__icontains=search)
            )
        return qs

    def perform_create(self, serializer):
        obj = serializer.save()
        log_audit(
            request=self.request,
            action="create",
            model_name="EngineeringAssessment",
            object_id=obj.id,
            object_code=f"ENG-{obj.id}",
            classification="internal",
            changes={
                "title": obj.title,
                "anchors": {
                    "inquiry": str(obj.inquiry_id) if obj.inquiry_id else None,
                    "lead": str(obj.lead_id) if obj.lead_id else None,
                    "project": str(obj.project_id) if obj.project_id else None,
                    "site": str(obj.site_id) if obj.site_id else None,
                },
                "responsible_engineer": obj.responsible_engineer_id,
                "assigned_approver": obj.assigned_approver_id,
            },
            tenant=obj.tenant,
        )

    def perform_update(self, serializer):
        old_resp = serializer.instance.responsible_engineer_id
        old_appr = serializer.instance.assigned_approver_id
        obj = serializer.save()
        log_audit(
            request=self.request,
            action="update",
            model_name="EngineeringAssessment",
            object_id=obj.id,
            object_code=f"ENG-{obj.id}",
            classification="internal",
            changes={
                "title": obj.title,
                "responsible_engineer": [old_resp, obj.responsible_engineer_id],
                "assigned_approver": [old_appr, obj.assigned_approver_id],
            },
            tenant=obj.tenant,
        )

    @action(detail=True, methods=["post"])
    def escalate(self, request, pk=None):
        assessment = self.get_object()
        serializer = EscalationInputSerializer(
            data=request.data, context=self.get_serializer_context(),
        )
        serializer.is_valid(raise_exception=True)
        try:
            obj = escalate_assessment(
                assessment,
                actor=request.user,
                escalated_to=serializer.validated_data["escalated_to"],
                reason=serializer.validated_data["reason"],
                request=request,
            )
        except EngineeringPermissionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except EngineeringError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            EngineeringAssessmentSerializer(
                obj, context=self.get_serializer_context(),
            ).data
        )

    @action(detail=True, methods=["get", "post"], url_path="reports")
    def reports(self, request, pk=None):
        assessment = self.get_object()
        context = self.get_serializer_context()
        if request.method == "GET":
            qs = assessment.report_versions.select_related(
                "created_by", "submitted_by", "approved_by",
                "rejected_by", "published_by", "assessment__tenant",
            ).order_by("-version")
            return Response(
                EngineeringReportVersionSerializer(
                    qs, many=True, context=context,
                ).data
            )

        serializer = EngineeringReportCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            report = create_report_version(
                assessment,
                actor=request.user,
                data=serializer.validated_data,
                request=request,
            )
        except EngineeringPermissionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except EngineeringError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            EngineeringReportVersionSerializer(report, context=context).data,
            status=status.HTTP_201_CREATED,
        )


class EngineeringReportVersionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = EngineeringReportVersionSerializer
    permission_classes = [IsAuthenticated, EngineeringAccessPermission]

    def get_queryset(self):
        qs = EngineeringReportVersion.objects.select_related(
            "assessment__tenant",
            "assessment__responsible_engineer",
            "assessment__assigned_approver",
            "created_by", "submitted_by", "approved_by",
            "rejected_by", "published_by",
        )
        user = self.request.user
        if not user.is_superuser:
            if not user.tenant_id:
                return qs.none()
            qs = qs.filter(assessment__tenant_id=user.tenant_id)
        return qs

    def _decision_response(self, request, fn, with_comment=False):
        report = self.get_object()
        comment = ""
        if with_comment:
            raw = request.data.get("comment", "")
            if raw is None:
                raw = ""
            if not isinstance(raw, str):
                return Response(
                    {"detail": "متن نظر باید رشته باشد."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            comment = raw
        try:
            if with_comment:
                report = fn(report, request.user, comment, request=request)
            else:
                report = fn(report, request.user, request=request)
        except EngineeringPermissionError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        except EngineeringError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(report).data)

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        return self._decision_response(request, submit_report)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self._decision_response(request, approve_report, with_comment=True)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        return self._decision_response(request, reject_report, with_comment=True)

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        return self._decision_response(request, publish_report)

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        report = self.get_object()
        if not report.file:
            return Response(
                {"detail": "فایلی برای این گزارش ثبت نشده است."},
                status=status.HTTP_404_NOT_FOUND,
            )
        try:
            fh = report.file.open("rb")
        except (FileNotFoundError, OSError):
            return Response(
                {"detail": "فایل گزارش در دسترس نیست."},
                status=status.HTTP_404_NOT_FOUND,
            )
        filename = (
            report.original_filename
            or os.path.basename(report.file.name)
            or f"engineering-report-{report.pk}"
        )
        log_audit(
            request=request,
            action="view",
            model_name="EngineeringReportVersion",
            object_id=report.id,
            object_code=f"ENG-RPT-{report.assessment_id}-v{report.version}",
            classification="internal",
            changes={"download": filename},
            tenant=report.assessment.tenant,
        )
        return FileResponse(fh, as_attachment=True, filename=filename)


class EngineeringAttachmentViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = EngineeringAttachmentSerializer
    permission_classes = [IsAuthenticated, EngineeringAccessPermission]

    def get_queryset(self):
        qs = EngineeringAttachment.objects.select_related(
            "assessment__tenant", "uploaded_by",
        )
        user = self.request.user
        if not user.is_superuser:
            if not user.tenant_id:
                return qs.none()
            qs = qs.filter(assessment__tenant_id=user.tenant_id)
        assessment = self.request.query_params.get("assessment")
        if assessment:
            try:
                qs = qs.filter(assessment_id=int(assessment))
            except (TypeError, ValueError):
                return qs.none()
        return qs

    def perform_create(self, serializer):
        upload = serializer.validated_data.get("file")
        filename = os.path.basename(getattr(upload, "name", "") or "")[:255]
        obj = serializer.save(
            uploaded_by=self.request.user,
            original_filename=filename,
        )
        log_audit(
            request=self.request,
            action="create",
            model_name="EngineeringAttachment",
            object_id=obj.id,
            object_code=f"ENG-ATT-{obj.id}",
            classification="internal",
            changes={
                "assessment": obj.assessment_id,
                "kind": obj.kind,
                "file": obj.original_filename,
                "description": obj.description,
            },
            tenant=obj.assessment.tenant,
        )

    def perform_destroy(self, instance):
        obj_id = instance.id
        assessment_id = instance.assessment_id
        filename = instance.original_filename
        tenant = instance.assessment.tenant
        storage_file = instance.file
        instance.delete()
        if storage_file:
            try:
                storage_file.delete(save=False)
            except OSError:
                pass
        log_audit(
            request=self.request,
            action="delete",
            model_name="EngineeringAttachment",
            object_id=obj_id,
            object_code=f"ENG-ATT-{obj_id}",
            classification="internal",
            changes={"assessment": assessment_id, "file": filename},
            tenant=tenant,
        )

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        attachment = self.get_object()
        if not attachment.file:
            return Response(
                {"detail": "فایلی برای این پیوست ثبت نشده است."},
                status=status.HTTP_404_NOT_FOUND,
            )
        try:
            fh = attachment.file.open("rb")
        except (FileNotFoundError, OSError):
            return Response(
                {"detail": "فایل پیوست در دسترس نیست."},
                status=status.HTTP_404_NOT_FOUND,
            )
        filename = (
            attachment.original_filename
            or os.path.basename(attachment.file.name)
            or f"engineering-attachment-{attachment.pk}"
        )
        log_audit(
            request=request,
            action="view",
            model_name="EngineeringAttachment",
            object_id=attachment.id,
            object_code=f"ENG-ATT-{attachment.id}",
            classification="internal",
            changes={"download": filename},
            tenant=attachment.assessment.tenant,
        )
        return FileResponse(fh, as_attachment=True, filename=filename)


class EngineeringMembersView(APIView):
    permission_classes = [IsAuthenticated, EngineeringAccessPermission]

    def get(self, request):
        user = request.user
        qs = User.objects.filter(is_active=True).select_related("role").order_by("id")
        if not user.is_superuser:
            qs = qs.filter(tenant_id=user.tenant_id)
        elif getattr(user, "tenant_id", None):
            qs = qs.filter(tenant_id=user.tenant_id)
        rows = []
        for member in qs:
            role = getattr(member, "role", None)
            if getattr(role, "code", None) == "client":
                continue
            rows.append({
                "id": member.id,
                "full_name": _name(member),
                "email": member.email,
                "role_code": getattr(role, "code", None),
            })
        return Response(rows)
