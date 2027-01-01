from decimal import Decimal
import re

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from apps.crm.models import (
    Lead, Activity, ProjectLog, PublicInquiry, InquirySite,
    QualificationRuleSet, QualificationAssessment,
)
from apps.crm.services.qualification import (
    create_ruleset_version,
    is_overdue as _is_overdue,
    sla_state as _sla_state,
    validate_config as validate_ruleset_config,
)
from core.models import User

MAX_INQUIRY_SITES = 100
MAX_UNIT_COUNT = 1_000_000
MAX_SITE_COUNT = 100_000
MAX_TOTAL_CAPACITY_KW = Decimal("10000000.00")
CAPACITY_TOLERANCE = Decimal("0.01")
DIGIT_TRANSLATION = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)


class LeadSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(
        source='tenant.name', read_only=True, allow_null=True
    )
    client_name = serializers.CharField(
        source='client.full_name', read_only=True, allow_null=True
    )
    reference_code = serializers.CharField(read_only=True)

    class Meta:
        model = Lead
        fields = [
            'id', 'code', 'reference_code', 'title', 'contact_name', 'phone',
            'source', 'status', 'notes', 'owner',
            'tenant', 'tenant_name',
            'client', 'client_name',
            'contract_number', 'progress_percent',
            'start_date', 'end_date',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'code', 'reference_code', 'owner', 'tenant',
            'created_at', 'updated_at',
        ]


class LeadConvertSerializer(serializers.Serializer):
    """BR-08-01: optional inputs for Lead→Project conversion.

    Both ``contract``/``contract_id`` and ``client``/``client_id`` aliases
    are accepted; ids are validated against tenant scope in the service.
    """

    name = serializers.CharField(
        max_length=255, required=False, allow_blank=True, allow_null=True,
    )
    contract = serializers.IntegerField(
        required=False, allow_null=True, min_value=1,
    )
    contract_id = serializers.IntegerField(
        required=False, allow_null=True, min_value=1,
    )
    client = serializers.IntegerField(
        required=False, allow_null=True, min_value=1,
    )
    client_id = serializers.IntegerField(
        required=False, allow_null=True, min_value=1,
    )

    def validate(self, attrs):
        for canonical, alias in (
            ("contract_id", "contract"),
            ("client_id", "client"),
        ):
            canonical_value = attrs.get(canonical)
            alias_value = attrs.get(alias)
            if (
                canonical_value is not None
                and alias_value is not None
                and canonical_value != alias_value
            ):
                raise serializers.ValidationError({
                    canonical: "شناسه ارسالی با نام جایگزین آن یکسان نیست.",
                })
            if canonical_value is None and alias_value is not None:
                attrs[canonical] = alias_value
            attrs.pop(alias, None)
        return attrs


class LeadCreateSerializer(serializers.ModelSerializer):
    """ثبت سرنخ: فقط فیلدهای ثبت سرنخ؛ قرارداد/درصد پیشرفت/تاریخ شروع و پایان در ایجاد پذیرفته نمی‌شوند."""
    class Meta:
        model = Lead
        fields = [
            'id', 'code', 'title', 'contact_name', 'phone',
            'source', 'status', 'notes',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'code', 'created_at', 'updated_at']


class ActivitySerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    activity_type_display = serializers.CharField(
        source='get_activity_type_display', read_only=True
    )
    lead_title = serializers.CharField(source='lead.title', read_only=True)

    class Meta:
        model = Activity
        fields = [
            'id', 'lead', 'lead_title',
            'activity_type', 'activity_type_display',
            'description', 'due_date', 'is_done',
            'is_visible_to_client',
            'created_by', 'created_by_name', 'created_at',
        ]
        read_only_fields = ['id', 'lead', 'created_by', 'created_at']

    def get_created_by_name(self, obj):
        if obj.created_by:
            return obj.created_by.full_name or obj.created_by.email
        return 'نامشخص'


class ProjectLogSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    log_type_display = serializers.CharField(
        source='get_log_type_display', read_only=True
    )

    class Meta:
        model = ProjectLog
        fields = [
            'id', 'lead', 'log_type', 'log_type_display',
            'title', 'description', 'log_date', 'file_url',
            'is_visible_to_client',
            'created_by', 'created_by_name',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'lead', 'created_by', 'created_at', 'updated_at']

    def get_created_by_name(self, obj):
        if obj.created_by:
            return obj.created_by.full_name or obj.created_by.email
        return 'نامشخص'


# ===== Portal serializers =====


class PortalLeadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lead
        fields = [
            'id', 'code', 'title',
            'contract_number', 'progress_percent',
            'start_date', 'end_date',
            'status', 'created_at', 'updated_at',
        ]
        read_only_fields = fields


class PortalActivitySerializer(serializers.ModelSerializer):
    activity_type_display = serializers.CharField(
        source='get_activity_type_display', read_only=True
    )

    class Meta:
        model = Activity
        fields = [
            'id', 'activity_type', 'activity_type_display',
            'description', 'due_date', 'is_done', 'created_at',
        ]
        read_only_fields = fields


class PortalProjectLogSerializer(serializers.ModelSerializer):
    log_type_display = serializers.CharField(
        source='get_log_type_display', read_only=True
    )

    class Meta:
        model = ProjectLog
        fields = [
            'id', 'log_type', 'log_type_display',
            'title', 'description', 'log_date', 'file_url',
            'created_at',
        ]
        read_only_fields = fields


# ===== Public Inquiry intake (DEV-04) =====


class InquirySiteInputSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    province = serializers.CharField(max_length=100)
    city = serializers.CharField(max_length=100)
    address = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")
    latitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True,
        min_value=Decimal("-90"), max_value=Decimal("90"),
    )
    longitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True,
        min_value=Decimal("-180"), max_value=Decimal("180"),
    )
    unit_count = serializers.IntegerField(
        min_value=1, max_value=MAX_UNIT_COUNT, default=1,
    )
    capacity_per_unit_kw = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        min_value=Decimal("0.01"), max_value=MAX_TOTAL_CAPACITY_KW,
    )
    installation_type = serializers.ChoiceField(
        choices=PublicInquiry.InstallationType.choices,
        required=False, allow_blank=True, default="",
    )

    def validate_province(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("استان الزامی است.")
        return value

    def validate_city(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("شهر الزامی است.")
        return value


class PublicInquiryCreateSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=200)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=20)
    company = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")

    title = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    intake_mode = serializers.ChoiceField(
        choices=PublicInquiry.IntakeMode.choices,
        required=False, default=PublicInquiry.IntakeMode.AGGREGATE,
    )

    capacity_per_unit_kw = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True,
        min_value=Decimal("0.01"), max_value=MAX_TOTAL_CAPACITY_KW,
    )
    unit_count = serializers.IntegerField(
        min_value=1, max_value=MAX_UNIT_COUNT, required=False,
    )
    total_capacity_kw = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, allow_null=True,
        min_value=Decimal("0.01"), max_value=MAX_TOTAL_CAPACITY_KW,
    )
    site_count = serializers.IntegerField(
        min_value=1, max_value=MAX_SITE_COUNT, required=False,
    )
    province = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    city = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    province_distribution = serializers.JSONField(required=False)

    sites = InquirySiteInputSerializer(many=True, required=False)

    installation_type = serializers.ChoiceField(
        choices=PublicInquiry.InstallationType.choices,
    )
    contract_type = serializers.ChoiceField(
        choices=PublicInquiry.ContractType.choices,
    )
    financing_type = serializers.ChoiceField(
        choices=PublicInquiry.FinancingType.choices,
    )

    consent_given = serializers.BooleanField()

    def validate_full_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("نام کامل الزامی است.")
        return value

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("عنوان درخواست الزامی است.")
        return value

    def validate_phone(self, value):
        value = value.translate(DIGIT_TRANSLATION).strip()
        if not re.fullmatch(r"\+?[0-9][0-9()\-\s]{6,18}", value):
            raise serializers.ValidationError("شماره تماس معتبر نیست.")
        return value

    def validate_consent_given(self, value):
        if not value:
            raise serializers.ValidationError("رضایت برای ثبت درخواست الزامی است.")
        return value

    def validate_province_distribution(self, value):
        if value in (None, ""):
            return {}
        if not isinstance(value, dict):
            raise serializers.ValidationError("پراکندگی استانی باید یک شیء استان به تعداد واحد باشد.")
        cleaned = {}
        for raw_province, raw_units in value.items():
            if not isinstance(raw_province, str) or not raw_province.strip():
                raise serializers.ValidationError("نام استان در پراکندگی معتبر نیست.")
            if type(raw_units) is not int or raw_units < 1:
                raise serializers.ValidationError(
                    "تعداد واحد هر استان باید عدد صحیح مثبت باشد."
                )
            province = raw_province.strip()
            if len(province) > 100:
                raise serializers.ValidationError("نام استان بیش از حد طولانی است.")
            cleaned[province] = cleaned.get(province, 0) + raw_units
        return cleaned

    def validate(self, attrs):
        mode = attrs.get("intake_mode", PublicInquiry.IntakeMode.AGGREGATE)
        sites = attrs.get("sites") or []
        errors = {}

        if mode == PublicInquiry.IntakeMode.DETAILED:
            if not sites:
                errors["sites"] = "برای ورودی تفصیلی حداقل یک سایت لازم است."
            elif len(sites) > MAX_INQUIRY_SITES:
                errors["sites"] = f"حداکثر {MAX_INQUIRY_SITES} سایت مجاز است."
            else:
                total_units = sum(site["unit_count"] for site in sites)
                total_capacity = sum(
                    (site["capacity_per_unit_kw"] * site["unit_count"] for site in sites),
                    Decimal("0"),
                )
                if total_units > MAX_UNIT_COUNT:
                    errors["sites"] = "مجموع تعداد واحد بیش از حد مجاز است."
                if total_capacity > MAX_TOTAL_CAPACITY_KW:
                    errors["sites"] = "مجموع ظرفیت بیش از حد مجاز است."

                if not errors:
                    distribution = {}
                    for site in sites:
                        distribution[site["province"]] = (
                            distribution.get(site["province"], 0) + site["unit_count"]
                        )
                    provinces = list(distribution)
                    cities = {site["city"] for site in sites}
                    attrs["unit_count"] = total_units
                    attrs["total_capacity_kw"] = total_capacity.quantize(Decimal("0.01"))
                    attrs["site_count"] = len(sites)
                    attrs["province_distribution"] = distribution
                    attrs["capacity_per_unit_kw"] = None
                    attrs["province"] = provinces[0] if len(provinces) == 1 else ""
                    attrs["city"] = next(iter(cities)) if len(provinces) == 1 and len(cities) == 1 else ""

        else:
            if sites:
                errors["sites"] = "در حالت تجمیعی ارسال سایت‌های تفصیلی مجاز نیست."
            required = {
                "capacity_per_unit_kw": "ظرفیت هر واحد الزامی است.",
                "unit_count": "تعداد واحد الزامی است.",
                "total_capacity_kw": "ظرفیت کل الزامی است.",
                "site_count": "تعداد سایت الزامی است.",
            }
            for field, message in required.items():
                if attrs.get(field) is None:
                    errors[field] = message

            if not errors:
                expected_total = (
                    attrs["capacity_per_unit_kw"] * attrs["unit_count"]
                ).quantize(Decimal("0.01"))
                if abs(expected_total - attrs["total_capacity_kw"]) > CAPACITY_TOLERANCE:
                    errors["total_capacity_kw"] = (
                        "ظرفیت کل باید برابر حاصل‌ضرب ظرفیت هر واحد در تعداد واحد باشد."
                    )

                distribution = attrs.get("province_distribution") or {}
                province = (attrs.get("province") or "").strip()
                attrs["province"] = province
                attrs["city"] = (attrs.get("city") or "").strip()
                if distribution:
                    if sum(distribution.values()) != attrs["unit_count"]:
                        errors["province_distribution"] = (
                            "مجموع تعداد واحد استان‌ها باید برابر تعداد کل واحد باشد."
                        )
                    if attrs["site_count"] < len(distribution):
                        errors["site_count"] = (
                            "تعداد سایت نمی‌تواند کمتر از تعداد استان‌های دارای واحد باشد."
                        )
                elif not province:
                    errors["province"] = "استان یا پراکندگی استانی الزامی است."

        if errors:
            raise serializers.ValidationError(errors)

        attrs["full_name"] = attrs["full_name"].strip()
        attrs["title"] = attrs["title"].strip()
        attrs["company"] = (attrs.get("company") or "").strip()
        attrs["description"] = (attrs.get("description") or "").strip()
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        sites = validated_data.pop("sites", [])
        validated_data.pop("consent_given", None)
        tenant = self.context["tenant"]
        consent_version = self.context.get(
            "consent_version", settings.PUBLIC_INQUIRY_CONSENT_VERSION
        )
        policy_url = self.context.get(
            "privacy_url", settings.PUBLIC_INQUIRY_PRIVACY_URL
        )
        inquiry = PublicInquiry.objects.create(
            tenant=tenant,
            status=PublicInquiry.Status.NEW,
            source=PublicInquiry.Source.PUBLIC_FORM,
            consent_given=True,
            consent_version=consent_version,
            consent_at=timezone.now(),
            consent_policy_url=policy_url,
            **validated_data,
        )
        for site_data in sites:
            site_installation = (
                site_data.get("installation_type") or inquiry.installation_type
            )
            InquirySite.objects.create(
                inquiry=inquiry,
                name=site_data.get("name", "").strip(),
                province=site_data["province"],
                city=site_data["city"],
                address=site_data.get("address", "").strip(),
                latitude=site_data.get("latitude"),
                longitude=site_data.get("longitude"),
                unit_count=site_data["unit_count"],
                capacity_per_unit_kw=site_data["capacity_per_unit_kw"],
                installation_type=site_installation,
            )
        return inquiry


class PublicInquiryAckSerializer(serializers.ModelSerializer):
    class Meta:
        model = PublicInquiry
        fields = ["id", "reference", "status"]
        read_only_fields = fields


class InquirySiteSerializer(serializers.ModelSerializer):
    total_capacity_kw = serializers.DecimalField(
        max_digits=16, decimal_places=2, read_only=True,
    )

    class Meta:
        model = InquirySite
        fields = [
            "id", "name", "province", "city", "address",
            "latitude", "longitude", "unit_count",
            "capacity_per_unit_kw", "total_capacity_kw",
            "installation_type", "created_at",
        ]
        read_only_fields = fields


class PublicInquiryListSerializer(serializers.ModelSerializer):
    assigned_to_name = serializers.SerializerMethodField()
    assessed_by_name = serializers.SerializerMethodField()
    converted_lead_code = serializers.CharField(
        source="converted_lead.code", read_only=True, allow_null=True,
    )
    is_overdue = serializers.SerializerMethodField()
    sla_state = serializers.SerializerMethodField()

    class Meta:
        model = PublicInquiry
        fields = [
            "id", "reference", "title", "full_name", "company",
            "email", "phone", "status", "source", "intake_mode",
            "total_capacity_kw", "unit_count", "site_count",
            "province", "installation_type", "contract_type", "financing_type",
            "assigned_to", "assigned_to_name",
            "converted_lead", "converted_lead_code",
            # DEV-06 cached qualification snapshot + SLA
            "qualification_status", "priority_score", "priority_tier",
            "complexity_score", "complexity_tier", "track", "ruleset_version",
            "assessed_at", "assessed_by", "assessed_by_name",
            "assigned_at", "sla_due_at", "is_overdue", "sla_state",
            "created_at", "updated_at",
        ]
        read_only_fields = fields

    def get_assigned_to_name(self, obj):
        if not obj.assigned_to:
            return None
        return obj.assigned_to.full_name or obj.assigned_to.email

    def get_assessed_by_name(self, obj):
        if not obj.assessed_by:
            return None
        return obj.assessed_by.full_name or obj.assessed_by.email

    def get_is_overdue(self, obj):
        return _is_overdue(obj)

    def get_sla_state(self, obj):
        return _sla_state(obj)


class PublicInquiryDetailSerializer(PublicInquiryListSerializer):
    sites = InquirySiteSerializer(many=True, read_only=True)
    converted_by_name = serializers.SerializerMethodField()
    latest_assessment = serializers.SerializerMethodField()
    assessments = serializers.SerializerMethodField()

    class Meta(PublicInquiryListSerializer.Meta):
        fields = PublicInquiryListSerializer.Meta.fields + [
            "description", "capacity_per_unit_kw", "city",
            "province_distribution", "sites",
            "consent_given", "consent_version", "consent_at", "consent_policy_url",
            "admin_notes", "converted_by", "converted_by_name", "converted_at",
            # DEV-06 awaiting-info + assessment history
            "awaiting_info_at", "info_request_note", "info_requested_fields",
            "latest_assessment", "assessments",
        ]
        read_only_fields = fields

    def get_converted_by_name(self, obj):
        if not obj.converted_by:
            return None
        return obj.converted_by.full_name or obj.converted_by.email

    def get_latest_assessment(self, obj):
        latest = obj.assessments.first()
        if latest is None:
            return None
        return QualificationAssessmentSerializer(latest).data

    def get_assessments(self, obj):
        qs = obj.assessments.all()[:20]
        return QualificationAssessmentSerializer(qs, many=True).data


class PublicInquiryUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PublicInquiry
        fields = ["status", "assigned_to", "admin_notes"]
        extra_kwargs = {
            "status": {"required": False},
            "assigned_to": {"required": False, "allow_null": True},
            "admin_notes": {"required": False, "allow_blank": True},
        }

    def validate_status(self, value):
        if value in (PublicInquiry.Status.NEW, PublicInquiry.Status.CONVERTED):
            raise serializers.ValidationError(
                "این وضعیت فقط از طریق ثبت یا تبدیل قابل تعیین است."
            )
        if self.instance and (
            self.instance.status == PublicInquiry.Status.CONVERTED
            or self.instance.converted_lead_id
        ):
            raise serializers.ValidationError("درخواست تبدیل‌شده قابل تغییر وضعیت نیست.")
        return value

    def validate_assigned_to(self, value):
        if value is None:
            return value
        tenant = self.context["tenant"]
        if value.tenant_id != tenant.id:
            raise serializers.ValidationError("کاربر مسئول باید متعلق به همان فضای کاری باشد.")
        return value


class InquiryConvertSerializer(serializers.Serializer):
    owner = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.none(), required=False, allow_null=True,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        tenant = self.context.get("tenant")
        owner_field = self.fields["owner"]
        if tenant is not None:
            owner_field.queryset = tenant.users.filter(is_active=True).order_by("id")
        else:
            owner_field.queryset = User.objects.none()


# ===== Qualification rules, assessments, SLA & funnel (DEV-06) =====


class QualificationRuleSetSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    ruleset_version = serializers.IntegerField(source="version", read_only=True)

    class Meta:
        model = QualificationRuleSet
        fields = [
            "id", "version", "ruleset_version", "name", "config",
            "is_active", "created_by", "created_by_name", "created_at",
        ]
        read_only_fields = fields

    def get_created_by_name(self, obj):
        if not obj.created_by:
            return None
        return obj.created_by.full_name or obj.created_by.email


class QualificationRuleSetCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    config = serializers.JSONField()

    def validate_config(self, value):
        try:
            validate_ruleset_config(value)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc))
        return value

    def create(self, validated_data):
        request = self.context.get("request")
        actor = getattr(request, "user", None)
        return create_ruleset_version(
            validated_data["config"],
            actor=actor,
            name=validated_data.get("name", ""),
        )


class QualificationAssessmentSerializer(serializers.ModelSerializer):
    inquiry_reference = serializers.CharField(source="inquiry.reference", read_only=True)
    assessed_by_name = serializers.SerializerMethodField()
    is_manual_override = serializers.SerializerMethodField()
    eligibility_display = serializers.CharField(
        source="get_eligibility_status_display", read_only=True
    )

    class Meta:
        model = QualificationAssessment
        fields = [
            "id", "inquiry", "inquiry_reference",
            "ruleset", "ruleset_version",
            "eligibility_status", "eligibility_display", "eligible",
            "gates", "missing_fields",
            "priority_score", "priority_tier", "priority_breakdown",
            "complexity_score", "complexity_tier", "complexity_breakdown",
            "track", "track_auto", "track_reason", "is_manual_override",
            "requires_human_review", "notes",
            "assessed_by", "assessed_by_name", "created_at",
        ]
        read_only_fields = fields

    def get_assessed_by_name(self, obj):
        if not obj.assessed_by:
            return None
        return obj.assessed_by.full_name or obj.assessed_by.email

    def get_is_manual_override(self, obj):
        return obj.track_reason == "manual_override" and obj.track != obj.track_auto


class QualificationAssessSerializer(serializers.Serializer):
    notes = serializers.CharField(required=False, allow_blank=True, default="", max_length=2000)
    track_override = serializers.ChoiceField(
        choices=["fast", "detailed"],
        required=False, allow_blank=True, allow_null=True,
    )
    assign_to = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.none(), required=False, allow_null=True,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        tenant = self.context.get("tenant")
        field = self.fields["assign_to"]
        if tenant is not None:
            field.queryset = tenant.users.filter(is_active=True).order_by("id")
        else:
            field.queryset = User.objects.none()


class InquiryRequestInfoSerializer(serializers.Serializer):
    note = serializers.CharField(max_length=2000)
    fields = serializers.ListField(
        child=serializers.CharField(max_length=100), required=False, default=list,
    )

    def validate_note(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("متن درخواست اطلاعات الزامی است.")
        return value


class BulkAssessSerializer(serializers.Serializer):
    ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        max_length=100,
    )

    def validate_ids(self, value):
        seen = []
        for item in value:
            if item not in seen:
                seen.append(item)
        if not seen:
            raise serializers.ValidationError("فهرست شناسه‌ها خالی است.")
        return seen