import os

from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.crm.models import Lead, PublicInquiry
from apps.engineering.models import (
    EngineeringAssessment,
    EngineeringAttachment,
    EngineeringReportVersion,
)
from apps.engineering.permissions import (
    can_approve_report,
    can_publish_report,
    can_write,
    same_tenant,
)
from apps.projects.models import Project, Site

User = get_user_model()

MAX_UPLOAD_SIZE = 10 * 1024 * 1024
REPORT_EXTENSIONS = {"pdf", "docx"}
ATTACHMENT_EXTENSIONS = {"pdf", "doc", "docx", "xlsx", "xls", "png", "jpg", "jpeg"}
CHECKLIST_STATUSES = {"ok", "missing", "unknown", "not_applicable"}


def _request_user(serializer):
    request = serializer.context.get("request")
    return getattr(request, "user", None)


def _user_display(user):
    if user is None:
        return None
    return user.full_name or user.email


def _tenant_users(serializer):
    user = _request_user(serializer)
    qs = User.objects.filter(is_active=True).select_related("role")
    if user is None:
        return qs.none()
    if user.is_superuser:
        if getattr(user, "tenant_id", None):
            return qs.filter(tenant_id=user.tenant_id)
        return qs
    tenant_id = getattr(user, "tenant_id", None)
    if not tenant_id:
        return qs.none()
    return qs.filter(tenant_id=tenant_id)


def _tenant_queryset(serializer, queryset, tenant_field="tenant_id"):
    user = _request_user(serializer)
    if user is None:
        return queryset.none()
    if user.is_superuser:
        return queryset
    tenant_id = getattr(user, "tenant_id", None)
    if not tenant_id:
        return queryset.none()
    return queryset.filter(**{tenant_field: tenant_id})


def validate_upload(file_obj, allowed_extensions):
    if file_obj is None:
        return file_obj
    name = getattr(file_obj, "name", "") or ""
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in allowed_extensions:
        allowed = "، ".join(sorted(allowed_extensions))
        raise serializers.ValidationError(
            f"فرمت فایل مجاز نیست. فرمت‌های مجاز: {allowed}"
        )
    size = getattr(file_obj, "size", None)
    if size is not None and size > MAX_UPLOAD_SIZE:
        raise serializers.ValidationError("حجم فایل نباید بیش از ۱۰ مگابایت باشد.")
    return file_obj


class EngineeringAssessmentSerializer(serializers.ModelSerializer):
    inquiry = serializers.PrimaryKeyRelatedField(
        queryset=PublicInquiry.objects.none(), required=False, allow_null=True,
    )
    lead = serializers.PrimaryKeyRelatedField(
        queryset=Lead.objects.none(), required=False, allow_null=True,
    )
    project = serializers.PrimaryKeyRelatedField(
        queryset=Project.objects.none(), required=False, allow_null=True,
    )
    site = serializers.PrimaryKeyRelatedField(
        queryset=Site.objects.none(), required=False, allow_null=True,
    )
    responsible_engineer = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.none(), required=False, allow_null=True,
    )
    assigned_approver = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.none(), required=False, allow_null=True,
    )
    tenant = serializers.PrimaryKeyRelatedField(read_only=True)
    escalated_to = serializers.PrimaryKeyRelatedField(read_only=True)
    escalated_by = serializers.PrimaryKeyRelatedField(read_only=True)
    created_by = serializers.PrimaryKeyRelatedField(read_only=True)

    inquiry_label = serializers.SerializerMethodField()
    lead_label = serializers.SerializerMethodField()
    project_label = serializers.SerializerMethodField()
    site_label = serializers.SerializerMethodField()
    responsible_engineer_name = serializers.SerializerMethodField()
    assigned_approver_name = serializers.SerializerMethodField()
    escalated_to_name = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()

    latest_report_status = serializers.SerializerMethodField()
    latest_report_version = serializers.SerializerMethodField()
    published_report_version = serializers.SerializerMethodField()
    reports_count = serializers.SerializerMethodField()
    attachments_count = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()
    can_escalate = serializers.SerializerMethodField()

    class Meta:
        model = EngineeringAssessment
        fields = (
            "id", "tenant", "title", "scope_summary", "capacity_kw_snapshot",
            "inquiry", "inquiry_label",
            "lead", "lead_label",
            "project", "project_label",
            "site", "site_label",
            "checklist", "inputs", "assumptions",
            "responsible_engineer", "responsible_engineer_name",
            "assigned_approver", "assigned_approver_name",
            "escalated_to", "escalated_to_name", "escalation_reason",
            "escalated_by", "escalated_at",
            "created_by", "created_by_name", "created_at", "updated_at",
            "latest_report_status", "latest_report_version",
            "published_report_version", "reports_count", "attachments_count",
            "can_edit", "can_escalate",
        )
        read_only_fields = (
            "id", "tenant", "escalated_to", "escalation_reason",
            "escalated_by", "escalated_at",
            "created_by", "created_at", "updated_at",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["inquiry"].queryset = _tenant_queryset(
            self, PublicInquiry.objects.all(),
        )
        self.fields["lead"].queryset = _tenant_queryset(self, Lead.objects.all())
        self.fields["project"].queryset = _tenant_queryset(
            self, Project.objects.all(),
        )
        self.fields["site"].queryset = _tenant_queryset(self, Site.objects.all())
        for field_name in ("responsible_engineer", "assigned_approver"):
            self.fields[field_name].queryset = _tenant_users(self)

    # --- validation -------------------------------------------------
    def validate_checklist(self, value):
        if value in (None, ""):
            return {}
        if not isinstance(value, dict):
            raise serializers.ValidationError(
                "چک‌لیست باید به صورت شیء JSON ثبت شود."
            )
        if len(value) > 100:
            raise serializers.ValidationError("تعداد آیتم‌های چک‌لیست بیش از حد مجاز است.")
        for key, item in value.items():
            if not isinstance(key, str) or not key.strip():
                raise serializers.ValidationError("عنوان هر آیتم چک‌لیست الزامی است.")
            if not isinstance(item, dict):
                raise serializers.ValidationError(
                    "هر آیتم چک‌لیست باید شامل وضعیت و یادداشت باشد."
                )
            status = item.get("status")
            if status not in CHECKLIST_STATUSES:
                raise serializers.ValidationError(
                    "وضعیت آیتم چک‌لیست نامعتبر است."
                )
            note = item.get("note", "")
            if note is not None and not isinstance(note, str):
                raise serializers.ValidationError(
                    "یادداشت آیتم چک‌لیست باید متن باشد."
                )
        return value

    def validate_inputs(self, value):
        if value in (None, ""):
            return {}
        if not isinstance(value, dict):
            raise serializers.ValidationError(
                "ورودی‌های فنی باید به صورت شیء JSON ثبت شوند."
            )
        return value

    def validate(self, attrs):
        def current(field_name):
            if field_name in attrs:
                return attrs[field_name]
            if self.instance is not None:
                return getattr(self.instance, field_name)
            return None

        anchors = {name: current(name) for name in ("inquiry", "lead", "project")}
        if not any(anchors.values()):
            raise serializers.ValidationError({
                "anchor": "ارزیابی مهندسی باید به حداقل یکی از درخواست، سرنخ یا پروژه متصل باشد.",
            })

        site = current("site")
        tenant_ids = {obj.tenant_id for obj in anchors.values() if obj is not None}
        if site is not None:
            tenant_ids.add(site.tenant_id)
        if len(tenant_ids) > 1:
            raise serializers.ValidationError({
                "anchor": "همه موجودیت‌های متصل باید متعلق به یک فضای کاری باشند.",
            })
        resolved_tenant_id = next(iter(tenant_ids)) if tenant_ids else None

        user = _request_user(self)
        if user is not None and not user.is_superuser:
            if getattr(user, "tenant_id", None) != resolved_tenant_id:
                raise serializers.ValidationError({
                    "anchor": "موجودیت انتخاب‌شده متعلق به فضای کاری شما نیست.",
                })

        for field_name in ("responsible_engineer", "assigned_approver"):
            target = current(field_name)
            if target is None:
                continue
            if getattr(target, "is_superuser", False):
                continue
            if target.tenant_id != resolved_tenant_id:
                raise serializers.ValidationError({
                    field_name: "کاربر انتخاب‌شده باید متعلق به همان فضای کاری باشد.",
                })

        responsible = current("responsible_engineer")
        approver = current("assigned_approver")
        if self.instance is None and responsible is None:
            raise serializers.ValidationError({
                "responsible_engineer": "ثبت مهندس مسئول الزامی است.",
            })
        if (
            responsible is not None
            and approver is not None
            and responsible.pk == approver.pk
        ):
            raise serializers.ValidationError({
                "assigned_approver": "تأییدکننده باید با مهندس مسئول متفاوت باشد.",
            })
        return attrs

    def create(self, validated_data):
        user = _request_user(self)
        tenant = getattr(user, "tenant", None) if user is not None else None
        if tenant is None:
            anchor = (
                validated_data.get("inquiry")
                or validated_data.get("lead")
                or validated_data.get("project")
            )
            tenant = anchor.tenant
        validated_data["tenant"] = tenant
        if user is not None and getattr(user, "is_authenticated", False):
            validated_data["created_by"] = user
        return EngineeringAssessment.objects.create(**validated_data)

    # --- computed output --------------------------------------------
    def get_inquiry_label(self, obj):
        if not obj.inquiry:
            return None
        return f"{obj.inquiry.reference} — {obj.inquiry.title}"

    def get_lead_label(self, obj):
        if not obj.lead:
            return None
        code = getattr(obj.lead, "code", "") or ""
        return f"{code} — {obj.lead.title}".strip(" —")

    def get_project_label(self, obj):
        if not obj.project:
            return None
        return f"{obj.project.code} — {obj.project.name}"

    def get_site_label(self, obj):
        if not obj.site:
            return None
        return f"{obj.site.code} — {obj.site.name or obj.site.province}"

    def get_responsible_engineer_name(self, obj):
        return _user_display(obj.responsible_engineer)

    def get_assigned_approver_name(self, obj):
        return _user_display(obj.assigned_approver)

    def get_escalated_to_name(self, obj):
        return _user_display(obj.escalated_to)

    def get_created_by_name(self, obj):
        return _user_display(obj.created_by)

    def get_latest_report_status(self, obj):
        latest = obj.report_versions.order_by("-version").first()
        return latest.status if latest else None

    def get_latest_report_version(self, obj):
        latest = obj.report_versions.order_by("-version").first()
        return latest.version if latest else None

    def get_published_report_version(self, obj):
        return (
            obj.report_versions.filter(
                status=EngineeringReportVersion.Status.PUBLISHED,
            )
            .order_by("-version")
            .values_list("version", flat=True)
            .first()
        )

    def get_reports_count(self, obj):
        return obj.report_versions.count()

    def get_attachments_count(self, obj):
        return obj.attachments.count()

    def get_can_edit(self, obj):
        user = _request_user(self)
        return bool(
            can_write(user) and same_tenant(user, obj.tenant_id)
        )

    def get_can_escalate(self, obj):
        return self.get_can_edit(obj)


class EscalationInputSerializer(serializers.Serializer):
    escalated_to = serializers.PrimaryKeyRelatedField(queryset=User.objects.none())
    reason = serializers.CharField(allow_blank=False, trim_whitespace=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["escalated_to"].queryset = _tenant_users(self)


class EngineeringReportCreateSerializer(serializers.Serializer):
    summary = serializers.CharField(required=False, allow_blank=True, default="")
    change_note = serializers.CharField(required=False, allow_blank=True, default="")
    file = serializers.FileField(required=False, allow_null=True)

    def validate_file(self, value):
        return validate_upload(value, REPORT_EXTENSIONS)


class EngineeringReportVersionSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(
        source="get_status_display", read_only=True,
    )
    file_name = serializers.SerializerMethodField()
    has_file = serializers.SerializerMethodField()
    download_url = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()
    submitted_by_name = serializers.SerializerMethodField()
    approved_by_name = serializers.SerializerMethodField()
    rejected_by_name = serializers.SerializerMethodField()
    published_by_name = serializers.SerializerMethodField()
    available_actions = serializers.SerializerMethodField()

    class Meta:
        model = EngineeringReportVersion
        fields = (
            "id", "assessment", "version", "status", "status_display",
            "summary", "file_name", "has_file", "download_url",
            "assumptions_snapshot", "inputs_snapshot", "checklist_snapshot",
            "change_note",
            "created_by", "created_by_name", "created_at", "updated_at",
            "submitted_by", "submitted_by_name", "submitted_at",
            "approved_by", "approved_by_name", "approved_at",
            "rejected_by", "rejected_by_name", "rejected_at",
            "decision_note",
            "published_by", "published_by_name", "published_at",
            "available_actions",
        )
        read_only_fields = fields

    def get_file_name(self, obj):
        if not obj.file:
            return obj.original_filename or None
        return obj.original_filename or os.path.basename(obj.file.name)

    def get_has_file(self, obj):
        return bool(obj.file)

    def get_download_url(self, obj):
        if not obj.file:
            return None
        return f"/api/engineering/report-versions/{obj.pk}/download/"

    def get_created_by_name(self, obj):
        return _user_display(obj.created_by)

    def get_submitted_by_name(self, obj):
        return _user_display(obj.submitted_by)

    def get_approved_by_name(self, obj):
        return _user_display(obj.approved_by)

    def get_rejected_by_name(self, obj):
        return _user_display(obj.rejected_by)

    def get_published_by_name(self, obj):
        return _user_display(obj.published_by)

    def get_available_actions(self, obj):
        user = _request_user(self)
        if not user or not getattr(user, "is_authenticated", False):
            return []
        assessment = obj.assessment
        if not same_tenant(user, assessment.tenant_id):
            return []
        actions = []
        if (
            obj.status == EngineeringReportVersion.Status.DRAFT
            and can_write(user)
        ):
            actions.append("submit")
        if obj.status == EngineeringReportVersion.Status.PENDING_APPROVAL:
            if can_approve_report(user, assessment):
                actions.extend(["approve", "reject"])
        if (
            obj.status == EngineeringReportVersion.Status.APPROVED
            and can_publish_report(user)
        ):
            actions.append("publish")
        return actions


class EngineeringAttachmentSerializer(serializers.ModelSerializer):
    assessment = serializers.PrimaryKeyRelatedField(
        queryset=EngineeringAssessment.objects.none(),
    )
    file = serializers.FileField(write_only=True)
    kind_display = serializers.CharField(
        source="get_kind_display", read_only=True,
    )
    file_name = serializers.SerializerMethodField()
    file_size = serializers.SerializerMethodField()
    download_url = serializers.SerializerMethodField()
    uploaded_by_name = serializers.SerializerMethodField()

    class Meta:
        model = EngineeringAttachment
        fields = (
            "id", "assessment", "kind", "kind_display",
            "file", "file_name", "file_size", "download_url",
            "description", "uploaded_by", "uploaded_by_name", "uploaded_at",
        )
        read_only_fields = ("id", "uploaded_by", "uploaded_at")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assessment"].queryset = _tenant_queryset(
            self, EngineeringAssessment.objects.all(),
        )

    def validate_file(self, value):
        return validate_upload(value, ATTACHMENT_EXTENSIONS)

    def get_file_name(self, obj):
        if obj.original_filename:
            return obj.original_filename
        if obj.file:
            return os.path.basename(obj.file.name)
        return None

    def get_file_size(self, obj):
        if not obj.file:
            return None
        try:
            return obj.file.size
        except OSError:
            return None

    def get_download_url(self, obj):
        if not obj.file:
            return None
        return f"/api/engineering/attachments/{obj.pk}/download/"

    def get_uploaded_by_name(self, obj):
        return _user_display(obj.uploaded_by)
