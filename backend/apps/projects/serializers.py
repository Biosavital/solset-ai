from decimal import Decimal

from rest_framework import serializers
from apps.projects.models import (
    Project, Milestone, Payment, Document,
    Ticket, TicketMessage, MeetingRequest,
    ProcurementItem, ProgressSnapshot,
    Program, Package, Site,
    DeliveryRecord, InstallationUnit,
)
from apps.workflow.models import WorkflowLog
from apps.crm.models import Lead


class MilestoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Milestone
        fields = (
            "id", "name", "description", "due_date", "completed_at",
            "progress", "weight",
        )


class ProcurementItemSerializer(serializers.ModelSerializer):
    """Internal — includes vendor and PO number."""
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = ProcurementItem
        fields = (
            "id", "name", "description", "wbs_code",
            "vendor", "po_number", "po_date",
            "expected_delivery", "actual_delivery",
            "status", "status_label", "is_long_lead",
            "created_at", "updated_at",
        )


class PortalProcurementItemSerializer(serializers.ModelSerializer):
    """Portal — hides vendor and PO number."""
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = ProcurementItem
        fields = (
            "id", "name", "description", "wbs_code",
            "po_date", "expected_delivery", "actual_delivery",
            "status", "status_label",
        )


class ProgressSnapshotSerializer(serializers.ModelSerializer):
    created_by_email = serializers.CharField(
        source="created_by.email", read_only=True, default="",
    )
    overall_progress = serializers.IntegerField(read_only=True)

    class Meta:
        model = ProgressSnapshot
        fields = (
            "id", "period",
            "e_progress", "p_progress", "c_progress", "f_progress",
            "overall_progress", "narrative", "file",
            "created_by_email", "created_at", "updated_at",
        )


class PortalProgressSnapshotSerializer(serializers.ModelSerializer):
    overall_progress = serializers.IntegerField(read_only=True)

    class Meta:
        model = ProgressSnapshot
        fields = (
            "id", "period",
            "e_progress", "p_progress", "c_progress", "f_progress",
            "overall_progress", "narrative", "file", "created_at",
        )


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = (
            "id", "doc_number", "name", "description",
            "discipline", "type", "submit_class", "revision",
            "status", "visibility",
            "planned_date", "actual_date",
            "uploaded_at",
        )


class PaymentSerializer(serializers.ModelSerializer):
    milestone_name = serializers.CharField(source="milestone.name", read_only=True, default="")

    class Meta:
        model = Payment
        fields = (
            "id", "amount", "currency", "due_date", "paid_at",
            "invoice_no", "status", "milestone", "milestone_name",
        )


class WorkflowLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.CharField(source="actor.email", read_only=True, default="")

    class Meta:
        model = WorkflowLog
        fields = (
            "id", "action", "from_state", "to_state",
            "actor_email", "reason", "created_at",
        )

class TicketMessageSerializer(serializers.ModelSerializer):
    author_email = serializers.SerializerMethodField()
    author_type = serializers.SerializerMethodField()

    class Meta:
        model = TicketMessage
        fields = ("id", "author_email", "author_type", "body", "created_at")

    def get_author_email(self, obj):
        if obj.author:
            return obj.author.email
        if obj.author_client:
            return obj.author_client.email
        return ""

    def get_author_type(self, obj):
        if obj.author:
            return "user"
        if obj.author_client:
            return "client"
        return "unknown"


class TicketSerializer(serializers.ModelSerializer):
    project_code = serializers.CharField(source="project.code", read_only=True)
    created_by_email = serializers.SerializerMethodField()
    created_by_type = serializers.SerializerMethodField()
    messages = TicketMessageSerializer(many=True, read_only=True)

    class Meta:
        model = Ticket
        fields = (
            "id", "project_code", "source", "subject", "body",
            "status", "priority",
            "created_by_email", "created_by_type", "created_at", "updated_at",
            "messages",
        )

    def get_created_by_email(self, obj):
        if obj.created_by:
            return obj.created_by.email
        if obj.created_by_client:
            return obj.created_by_client.email
        return ""

    def get_created_by_type(self, obj):
        if obj.created_by:
            return "user"
        if obj.created_by_client:
            return "client"
        return "unknown"


class MeetingRequestSerializer(serializers.ModelSerializer):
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
        )

    def get_requested_by_email(self, obj):
        if obj.requested_by:
            return obj.requested_by.email
        if obj.requested_by_client:
            return obj.requested_by_client.email
        return ""

    def get_requested_by_type(self, obj):
        if obj.requested_by:
            return "user"
        if obj.requested_by_client:
            return "client"
        return "unknown"

    def get_responded_by_email(self, obj):
        return obj.responded_by.email if obj.responded_by else ""


class ProjectSerializer(serializers.ModelSerializer):
    """Compact — for list endpoints."""
    client_name = serializers.CharField(source="client.company_name", read_only=True, default="")

    class Meta:
        model = Project
        fields = (
            "id", "code", "name", "client_name",
            "status", "section", "currency",
            "e_progress", "p_progress", "c_progress", "f_progress",
            "start_date", "end_date", "budget",
            "created_at", "updated_at",
        )


class ProjectDetailSerializer(ProjectSerializer):
    """Full — for retrieve."""
    milestones_count = serializers.SerializerMethodField()
    documents_count = serializers.SerializerMethodField()
    documents_client_count = serializers.SerializerMethodField()
    payments_count = serializers.SerializerMethodField()
    tickets_count = serializers.SerializerMethodField()
    meeting_requests_count = serializers.SerializerMethodField()
    procurement_count = serializers.SerializerMethodField()
    reports_count = serializers.SerializerMethodField()
    overall_progress = serializers.SerializerMethodField()
    weighted_progress = serializers.FloatField(read_only=True, allow_null=True)
    contract_number = serializers.SerializerMethodField()
    contract_status = serializers.SerializerMethodField()

    class Meta(ProjectSerializer.Meta):
        fields = ProjectSerializer.Meta.fields + (
            "description", "delay_cause",
            "client", "lead", "contract", "contract_number", "contract_status",
            "created_by",
            "milestones_count", "documents_count", "documents_client_count",
            "payments_count", "tickets_count", "meeting_requests_count",
            "procurement_count", "reports_count",
            "overall_progress", "weighted_progress",
        )

    def get_contract_number(self, obj):
        return obj.contract.contract_number if obj.contract_id else None

    def get_contract_status(self, obj):
        return obj.contract.status if obj.contract_id else None

    def get_milestones_count(self, obj):
        return obj.milestones.count()

    def get_documents_count(self, obj):
        return obj.documents.count()

    def get_documents_client_count(self, obj):
        return obj.documents.filter(visibility="client").count()

    def get_payments_count(self, obj):
        return obj.payments.count()

    def get_tickets_count(self, obj):
        return obj.tickets.count()

    def get_meeting_requests_count(self, obj):
        return obj.meeting_requests.count()

    def get_procurement_count(self, obj):
        return obj.procurement_items.filter(is_long_lead=True).count()

    def get_reports_count(self, obj):
        return obj.progress_snapshots.count()

    def get_overall_progress(self, obj):
        return obj.overall_progress


class PortalProjectSerializer(serializers.ModelSerializer):
    """نسخه امن برای پورتال کارفرما — بدون بودجه و اطلاعات داخلی."""
    client_name = serializers.CharField(source="client.company_name", read_only=True, default="")

    class Meta:
        model = Project
        fields = (
            "id", "code", "name", "client_name",
            "status", "section",
            "e_progress", "p_progress", "c_progress", "f_progress",
            "start_date", "end_date",
            "created_at", "updated_at",
            # ❌ budget حذف
            # ❌ lead حذف
            # ❌ created_by حذف
            # ❌ delay_cause حذف
        )


class PortalProjectDetailSerializer(PortalProjectSerializer):
    """جزئیات امن برای پورتال."""
    milestones_count = serializers.SerializerMethodField()
    documents_count = serializers.SerializerMethodField()
    documents_client_count = serializers.SerializerMethodField()
    payments_count = serializers.SerializerMethodField()
    tickets_count = serializers.SerializerMethodField()
    meeting_requests_count = serializers.SerializerMethodField()
    procurement_count = serializers.SerializerMethodField()
    reports_count = serializers.SerializerMethodField()
    delivery_count = serializers.SerializerMethodField()
    overall_progress = serializers.SerializerMethodField()
    weighted_progress = serializers.FloatField(read_only=True, allow_null=True)

    class Meta(PortalProjectSerializer.Meta):
        fields = PortalProjectSerializer.Meta.fields + (
            "description",
            "milestones_count", "documents_count", "documents_client_count",
            "payments_count", "tickets_count", "meeting_requests_count",
            "procurement_count", "reports_count", "delivery_count",
            "overall_progress", "weighted_progress",
            # ❌ delay_cause حذف
        )

    def get_milestones_count(self, obj):
        return obj.milestones.count()

    def get_documents_count(self, obj):
        return obj.documents.filter(
            visibility="client", status="published",
        ).count()

    def get_documents_client_count(self, obj):
        return obj.documents.filter(
            visibility="client", status="published",
        ).count()

    def get_payments_count(self, obj):
        return obj.payments.count()

    def get_tickets_count(self, obj):
        return obj.tickets.count()

    def get_meeting_requests_count(self, obj):
        return obj.meeting_requests.count()

    def get_procurement_count(self, obj):
        return obj.procurement_items.filter(is_long_lead=True).count()

    def get_reports_count(self, obj):
        return obj.progress_snapshots.count()

    def get_delivery_count(self, obj):
        return obj.deliveries.count()

    def get_overall_progress(self, obj):
        return obj.overall_progress


class TransitionInputSerializer(serializers.Serializer):
    action = serializers.CharField(max_length=32)
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class MeetingTransitionInputSerializer(TransitionInputSerializer):
    response_note = serializers.CharField(required=False, allow_blank=True, default="")


# ===== DEV-05: Program / Package / Site serializers =====

MAX_SITE_UNIT_COUNT = 1_000_000
MAX_SITE_TOTAL_CAPACITY_KW = Decimal("10000000.00")


def _request_user(serializer):
    request = serializer.context.get("request")
    return getattr(request, "user", None)


def _is_superuser(user):
    return bool(getattr(user, "is_superuser", False))


def _user_tenant(user):
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    return getattr(user, "tenant", None)


def _program_stats(obj):
    cached = getattr(obj, "_dev05_stats", None)
    if cached is not None:
        return cached
    sites = list(obj.sites.all())
    total_units = sum(site.unit_count for site in sites)
    total_capacity = sum(
        (site.total_capacity_kw or Decimal("0") for site in sites), Decimal("0")
    )
    province_distribution = {}
    scale_breakdown = {band: 0 for band, _label in Site.SCALE_BANDS}
    for site in sites:
        province_distribution[site.province] = (
            province_distribution.get(site.province, 0) + site.unit_count
        )
        scale_breakdown[site.scale_band] = scale_breakdown.get(site.scale_band, 0) + 1
    stats = {
        "sites_count": len(sites),
        "total_units": total_units,
        "total_capacity_kw": f"{total_capacity.quantize(Decimal('0.01'))}",
        "province_distribution": province_distribution,
        "scale_breakdown": scale_breakdown,
    }
    obj._dev05_stats = stats
    return stats


class PackageBriefSerializer(serializers.ModelSerializer):
    sites_count = serializers.SerializerMethodField()
    total_capacity_kw = serializers.SerializerMethodField()

    class Meta:
        model = Package
        fields = (
            "id", "name", "province", "description",
            "sites_count", "total_capacity_kw",
        )
        read_only_fields = fields

    def get_sites_count(self, obj):
        return obj.sites.count()

    def get_total_capacity_kw(self, obj):
        total = sum(
            (site.total_capacity_kw or Decimal("0") for site in obj.sites.all()),
            Decimal("0"),
        )
        return f"{total.quantize(Decimal('0.01'))}"


class ProgramSerializer(serializers.ModelSerializer):
    project_code = serializers.CharField(source="project.code", read_only=True)
    project_name = serializers.CharField(source="project.name", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    lead = serializers.SerializerMethodField()
    lead_title = serializers.SerializerMethodField()
    sites_count = serializers.SerializerMethodField()
    total_units = serializers.SerializerMethodField()
    total_capacity_kw = serializers.SerializerMethodField()
    province_distribution = serializers.SerializerMethodField()
    scale_breakdown = serializers.SerializerMethodField()
    packages_count = serializers.SerializerMethodField()
    packages = PackageBriefSerializer(many=True, read_only=True)
    created_by = serializers.PrimaryKeyRelatedField(read_only=True)
    code = serializers.CharField(
        max_length=32, required=False, allow_blank=True, default="",
    )

    class Meta:
        model = Program
        fields = (
            "id", "code", "name", "description", "status", "status_display",
            "project", "project_code", "project_name",
            "lead", "lead_title",
            "sites_count", "total_units", "total_capacity_kw",
            "province_distribution", "scale_breakdown",
            "packages_count", "packages",
            "created_by", "created_at", "updated_at",
        )
        read_only_fields = (
            "id", "created_by", "created_at", "updated_at",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = _request_user(self)
        project_field = self.fields["project"]
        if _is_superuser(user):
            project_field.queryset = Project.objects.all().order_by("id")
        elif user is not None and getattr(user, "tenant_id", None):
            project_field.queryset = Project.objects.filter(
                tenant_id=user.tenant_id
            ).order_by("id")
        else:
            project_field.queryset = Project.objects.none()

    def get_lead(self, obj):
        return obj.project.lead_id if obj.project_id else None

    def get_lead_title(self, obj):
        lead = obj.project.lead if obj.project_id else None
        return lead.title if lead else None

    def get_sites_count(self, obj):
        return _program_stats(obj)["sites_count"]

    def get_total_units(self, obj):
        return _program_stats(obj)["total_units"]

    def get_total_capacity_kw(self, obj):
        return _program_stats(obj)["total_capacity_kw"]

    def get_province_distribution(self, obj):
        return _program_stats(obj)["province_distribution"]

    def get_scale_breakdown(self, obj):
        return _program_stats(obj)["scale_breakdown"]

    def get_packages_count(self, obj):
        return obj.packages.count()

    def validate_code(self, value):
        return (value or "").strip()

    def validate(self, attrs):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        project = attrs.get("project", getattr(self.instance, "project", None))
        if project is not None and not _is_superuser(user):
            tenant = _user_tenant(user)
            if tenant is None or project.tenant_id != tenant.id:
                raise serializers.ValidationError({"project": "پروژه معتبر نیست."})
        if self.instance is not None and project is not None:
            if project.tenant_id != self.instance.tenant_id:
                raise serializers.ValidationError({
                    "project": "پروژه باید متعلق به همان فضای کاری برنامه باشد."
                })
        tenant = self.instance.tenant if self.instance is not None else (
            project.tenant if project is not None else None
        )
        code = attrs.get("code", self.instance.code if self.instance is not None else "")
        if code and tenant is not None:
            qs = Program.objects.filter(tenant=tenant, code=code)
            if self.instance is not None:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({
                    "code": "این کد برنامه قبلاً ثبت شده است."
                })
        if attrs.get("status") is None and self.instance is None:
            attrs["status"] = Program.Status.DRAFT
        if not (attrs.get("name") or (self.instance.name if self.instance else "")).strip():
            raise serializers.ValidationError({"name": "نام برنامه الزامی است."})
        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        project = validated_data["project"]
        program = Program(
            tenant=project.tenant,
            created_by=user if user and user.is_authenticated else None,
            **validated_data,
        )
        program.save()
        return program

    def update(self, instance, validated_data):
        if validated_data.get("code") == "":
            validated_data.pop("code", None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        return instance


class PackageSerializer(serializers.ModelSerializer):
    program_code = serializers.CharField(source="program.code", read_only=True)
    program_name = serializers.CharField(source="program.name", read_only=True)
    sites_count = serializers.SerializerMethodField()
    total_capacity_kw = serializers.SerializerMethodField()

    class Meta:
        model = Package
        fields = (
            "id", "program", "program_code", "program_name",
            "name", "province", "description",
            "sites_count", "total_capacity_kw",
            "created_at", "updated_at",
        )
        read_only_fields = (
            "id", "created_at", "updated_at",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = _request_user(self)
        program_field = self.fields["program"]
        if _is_superuser(user):
            program_field.queryset = Program.objects.all().order_by("id")
        elif user is not None and getattr(user, "tenant_id", None):
            program_field.queryset = Program.objects.filter(
                tenant_id=user.tenant_id
            ).order_by("id")
        else:
            program_field.queryset = Program.objects.none()

    def get_sites_count(self, obj):
        return obj.sites.count()

    def get_total_capacity_kw(self, obj):
        total = sum(
            (site.total_capacity_kw or Decimal("0") for site in obj.sites.all()),
            Decimal("0"),
        )
        return f"{total.quantize(Decimal('0.01'))}"

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("نام بسته الزامی است.")
        return value

    def validate(self, attrs):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        program = attrs.get("program", getattr(self.instance, "program", None))
        name = attrs.get("name", getattr(self.instance, "name", ""))
        if program is None:
            raise serializers.ValidationError({"program": "برنامه الزامی است."})
        if not _is_superuser(user):
            tenant = _user_tenant(user)
            if tenant is None or program.tenant_id != tenant.id:
                raise serializers.ValidationError({"program": "برنامه معتبر نیست."})
        if self.instance is not None and program.tenant_id != self.instance.program.tenant_id:
            raise serializers.ValidationError({
                "program": "برنامه باید متعلق به همان فضای کاری بسته باشد."
            })
        qs = Package.objects.filter(program=program, name=name)
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)
        if name and qs.exists():
            raise serializers.ValidationError({
                "name": "این نام بسته در این برنامه قبلاً ثبت شده است."
            })
        return attrs


class SiteSerializer(serializers.ModelSerializer):
    program = serializers.PrimaryKeyRelatedField(
        queryset=Program.objects.none(), required=False, allow_null=True,
    )
    package = serializers.PrimaryKeyRelatedField(
        queryset=Package.objects.none(), required=False, allow_null=True,
    )
    lead = serializers.PrimaryKeyRelatedField(
        queryset=Lead.objects.none(), required=False, allow_null=True,
    )
    latitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True,
        min_value=Decimal("-90"), max_value=Decimal("90"),
    )
    longitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, required=False, allow_null=True,
        min_value=Decimal("-180"), max_value=Decimal("180"),
    )
    unit_count = serializers.IntegerField(
        min_value=1, max_value=MAX_SITE_UNIT_COUNT, required=False,
    )
    capacity_per_unit_kw = serializers.DecimalField(
        max_digits=12, decimal_places=2,
        min_value=Decimal("0.01"), max_value=MAX_SITE_TOTAL_CAPACITY_KW,
    )
    name = serializers.CharField(
        max_length=200, required=False, allow_blank=True, default="",
    )
    address = serializers.CharField(
        max_length=300, required=False, allow_blank=True, default="",
    )
    installation_type = serializers.ChoiceField(
        choices=Site.InstallationType.choices,
        required=False, allow_blank=True, default="",
    )
    status = serializers.ChoiceField(
        choices=Site.Status.choices,
        required=False, default=Site.Status.PLANNED,
    )
    code = serializers.CharField(read_only=True)
    total_capacity_kw = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True,
    )
    scale_band = serializers.CharField(read_only=True)
    program_code = serializers.SerializerMethodField()
    program_name = serializers.SerializerMethodField()
    package_name = serializers.SerializerMethodField()
    project_code = serializers.SerializerMethodField()
    lead_title = serializers.SerializerMethodField()
    source_inquiry_site = serializers.IntegerField(read_only=True)
    source_inquiry_reference = serializers.SerializerMethodField()
    created_by = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Site
        fields = (
            "id", "code", "name", "province", "city", "address",
            "latitude", "longitude",
            "unit_count", "capacity_per_unit_kw", "total_capacity_kw",
            "scale_band", "installation_type", "status",
            "program", "program_code", "program_name",
            "package", "package_name",
            "lead", "lead_title",
            "project_code",
            "source_inquiry_site", "source_inquiry_reference",
            "created_by", "created_at", "updated_at",
        )
        read_only_fields = (
            "id", "code", "total_capacity_kw", "scale_band",
            "source_inquiry_site", "created_by", "created_at", "updated_at",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = _request_user(self)
        if _is_superuser(user):
            self.fields["program"].queryset = Program.objects.all().order_by("id")
            self.fields["package"].queryset = Package.objects.all().order_by("id")
            self.fields["lead"].queryset = Lead.objects.all().order_by("id")
        elif user is not None and getattr(user, "tenant_id", None):
            tid = user.tenant_id
            self.fields["program"].queryset = Program.objects.filter(
                tenant_id=tid
            ).order_by("id")
            self.fields["package"].queryset = Package.objects.filter(
                program__tenant_id=tid
            ).order_by("id")
            self.fields["lead"].queryset = Lead.objects.filter(
                tenant_id=tid
            ).order_by("id")
        else:
            self.fields["program"].queryset = Program.objects.none()
            self.fields["package"].queryset = Package.objects.none()
            self.fields["lead"].queryset = Lead.objects.none()

    def get_program_code(self, obj):
        return obj.program.code if obj.program_id else None

    def get_program_name(self, obj):
        return obj.program.name if obj.program_id else None

    def get_package_name(self, obj):
        return obj.package.name if obj.package_id else None

    def get_project_code(self, obj):
        if obj.program_id and obj.program.project_id:
            return obj.program.project.code
        return None

    def get_lead_title(self, obj):
        return obj.lead.title if obj.lead_id else None

    def get_source_inquiry_reference(self, obj):
        if obj.source_inquiry_site_id:
            return obj.source_inquiry_site.inquiry.reference
        return None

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

    def validate(self, attrs):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        instance = self.instance

        program = attrs.get("program", instance.program if instance else None)
        package = attrs.get("package", instance.package if instance else None)
        lead = attrs.get("lead", instance.lead if instance else None)
        unit_count = attrs.get(
            "unit_count", instance.unit_count if instance else 1,
        )
        capacity = attrs.get(
            "capacity_per_unit_kw",
            instance.capacity_per_unit_kw if instance else None,
        )

        errors = {}
        if program is None and lead is None:
            errors["program"] = "سایت باید به یک برنامه یا سرنخ متصل باشد."
        elif package is not None:
            if program is None:
                errors["package"] = "بسته باید به یک برنامه متصل باشد."
            elif package.program_id != program.id:
                errors["package"] = "بسته باید متعلق به همان برنامه سایت باشد."

        lat = attrs.get("latitude", instance.latitude if instance else None)
        lng = attrs.get("longitude", instance.longitude if instance else None)
        if (lat is None) != (lng is None):
            errors["latitude"] = "عرض و طول جغرافیایی باید با هم ثبت شوند."

        if capacity is not None and unit_count:
            if Decimal(capacity) * int(unit_count) > MAX_SITE_TOTAL_CAPACITY_KW:
                errors["capacity_per_unit_kw"] = "ظرفیت کل سایت بیش از حد مجاز است."

        if program is not None and lead is not None:
            if program.tenant_id != lead.tenant_id:
                errors["lead"] = "سرنخ و برنامه باید متعلق به یک فضای کاری باشند."

        if instance is not None:
            tenant_id = instance.tenant_id
            if program is not None and program.tenant_id != tenant_id:
                errors["program"] = "برنامه باید متعلق به همان فضای کاری سایت باشد."
            if lead is not None and lead.tenant_id != tenant_id:
                errors["lead"] = "سرنخ باید متعلق به همان فضای کاری باشد."
        elif not _is_superuser(user):
            tenant = _user_tenant(user)
            if tenant is None:
                errors["program"] = "فضای کاری کاربر مشخص نیست."
            else:
                if program is not None and program.tenant_id != tenant.id:
                    errors["program"] = "برنامه معتبر نیست."
                if lead is not None and lead.tenant_id != tenant.id:
                    errors["lead"] = "سرنخ معتبر نیست."

        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        program = validated_data.get("program")
        lead = validated_data.get("lead")
        if program is not None:
            tenant = program.tenant
        else:
            tenant = lead.tenant if lead is not None else None
        if tenant is None:
            raise serializers.ValidationError({
                "program": "فضای کاری سایت قابل تعیین نیست."
            })
        validated_data["name"] = (validated_data.get("name") or "").strip()
        validated_data["address"] = (validated_data.get("address") or "").strip()
        return Site.objects.create(
            tenant=tenant,
            created_by=user if user and user.is_authenticated else None,
            **validated_data,
        )

    def update(self, instance, validated_data):
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        return instance


class SiteMapSerializer(serializers.ModelSerializer):
    """Lightweight site payload for the Leaflet map."""

    latitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, read_only=True,
    )
    longitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, read_only=True,
    )
    total_capacity_kw = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True,
    )
    scale_band = serializers.CharField(read_only=True)
    program_id = serializers.IntegerField(read_only=True)
    package_id = serializers.IntegerField(read_only=True)
    program_name = serializers.SerializerMethodField()
    package_name = serializers.SerializerMethodField()
    project_code = serializers.SerializerMethodField()
    lead_title = serializers.SerializerMethodField()

    class Meta:
        model = Site
        fields = (
            "id", "code", "name", "province", "city", "address",
            "latitude", "longitude",
            "unit_count", "capacity_per_unit_kw", "total_capacity_kw",
            "scale_band", "installation_type", "status",
            "program_id", "program_name", "package_id", "package_name",
            "project_code", "lead_title",
        )
        read_only_fields = fields

    def get_program_name(self, obj):
        return obj.program.name if obj.program_id else None

    def get_package_name(self, obj):
        return obj.package.name if obj.package_id else None

    def get_project_code(self, obj):
        if obj.program_id and obj.program.project_id:
            return obj.program.project.code
        return None

    def get_lead_title(self, obj):
        return obj.lead.title if obj.lead_id else None


# ---------------------------------------------------------------------------
# DEV-08b — Delivery & Installation Units
# ---------------------------------------------------------------------------


class DeliveryRecordSerializer(serializers.ModelSerializer):
    """Internal delivery payload (includes identifiers and unit count)."""

    status_label = serializers.CharField(source="get_status_display", read_only=True)
    project_code = serializers.SerializerMethodField()
    site_code = serializers.SerializerMethodField()
    units_count = serializers.SerializerMethodField()

    class Meta:
        model = DeliveryRecord
        fields = (
            "id", "tenant", "project", "project_code", "site", "site_code",
            "status", "status_label",
            "started_at", "installed_at", "commissioned_at", "handed_over_at",
            "progress_pct", "notes", "units_count",
            "created_by", "updated_by", "created_at", "updated_at",
        )
        read_only_fields = fields

    def get_project_code(self, obj):
        return obj.project.code if obj.project_id else None

    def get_site_code(self, obj):
        return obj.site.code if obj.site_id else None

    def get_units_count(self, obj):
        return obj.units.count()


class InstallationUnitSerializer(serializers.ModelSerializer):
    """Internal installation unit payload (includes serial number)."""

    unit_type_label = serializers.CharField(
        source="get_unit_type_display", read_only=True,
    )
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    installed_by_email = serializers.SerializerMethodField()
    verified_by_email = serializers.SerializerMethodField()

    class Meta:
        model = InstallationUnit
        fields = (
            "id", "tenant", "delivery", "unit_type", "unit_type_label",
            "serial_number", "quantity", "status", "status_label",
            "installed_at", "installed_by", "installed_by_email",
            "verified_at", "verified_by", "verified_by_email",
            "notes", "created_at", "updated_at",
        )
        read_only_fields = fields

    def get_installed_by_email(self, obj):
        return obj.installed_by.email if obj.installed_by_id else None

    def get_verified_by_email(self, obj):
        return obj.verified_by.email if obj.verified_by_id else None


class PortalInstallationUnitSerializer(serializers.ModelSerializer):
    """Portal unit payload — hides serial_number (privacy, Q12)."""

    unit_type_label = serializers.CharField(
        source="get_unit_type_display", read_only=True,
    )
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = InstallationUnit
        fields = (
            "id", "unit_type", "unit_type_label",
            "quantity", "status", "status_label",
            "installed_at", "verified_at", "notes",
            "created_at", "updated_at",
        )
        read_only_fields = fields


class PortalDeliverySerializer(serializers.ModelSerializer):
    """Portal delivery payload — read-only, nested units without serials."""

    status_label = serializers.CharField(source="get_status_display", read_only=True)
    units = PortalInstallationUnitSerializer(many=True, read_only=True)

    class Meta:
        model = DeliveryRecord
        fields = (
            "id", "status", "status_label",
            "started_at", "installed_at", "commissioned_at", "handed_over_at",
            "progress_pct", "notes", "units",
            "created_at", "updated_at",
        )
        read_only_fields = fields


class DeliveryCreateSerializer(serializers.Serializer):
    site = serializers.IntegerField(required=False)
    site_id = serializers.IntegerField(required=False)
    notes = serializers.CharField(required=False, allow_blank=True, default="")

    def validate(self, attrs):
        site = attrs.get("site")
        site_id = attrs.get("site_id")
        if site is not None and site_id is not None and site != site_id:
            raise serializers.ValidationError({
                "site_id": "شناسه‌های site و site_id یکسان نیستند.",
            })
        resolved = site if site is not None else site_id
        if resolved is None:
            raise serializers.ValidationError({
                "site": "شناسه Site الزامی است.",
            })
        attrs["site_id"] = resolved
        attrs["notes"] = (attrs.get("notes") or "").strip()
        return attrs


class DeliveryTransitionSerializer(serializers.Serializer):
    to_status = serializers.CharField(required=False)
    status = serializers.CharField(required=False)
    note = serializers.CharField(required=False, allow_blank=True, default="")

    def validate(self, attrs):
        target = attrs.get("to_status")
        status = attrs.get("status")
        if target and status and target != status:
            raise serializers.ValidationError({
                "status": "مقادیر to_status و status یکسان نیستند.",
            })
        resolved = (target or status or "").strip()
        if not resolved:
            raise serializers.ValidationError({
                "status": "وضعیت مقصد الزامی است.",
            })
        attrs["to_status"] = resolved
        attrs["note"] = (attrs.get("note") or "").strip()
        return attrs


class InstallationUnitCreateSerializer(serializers.Serializer):
    delivery = serializers.IntegerField(required=False)
    delivery_id = serializers.IntegerField(required=False)
    unit_type = serializers.ChoiceField(choices=InstallationUnit.UnitType.choices)
    quantity = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0.01"),
        required=False, default=Decimal("1"),
    )
    serial_number = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default="",
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")

    def validate(self, attrs):
        delivery = attrs.get("delivery")
        delivery_id = attrs.get("delivery_id")
        if (
            delivery is not None
            and delivery_id is not None
            and delivery != delivery_id
        ):
            raise serializers.ValidationError({
                "delivery_id": "شناسه‌های delivery و delivery_id یکسان نیستند.",
            })
        resolved = delivery if delivery is not None else delivery_id
        if resolved is None:
            raise serializers.ValidationError({
                "delivery": "شناسه Delivery الزامی است.",
            })
        attrs["delivery_id"] = resolved
        attrs["serial_number"] = (attrs.get("serial_number") or "").strip()
        attrs["notes"] = (attrs.get("notes") or "").strip()
        return attrs