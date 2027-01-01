from decimal import Decimal

from rest_framework import serializers

from apps.commercial.models import (
    CURRENCY_CHOICES,
    Approval,
    Contract,
    ContractPackage,
    ContractSite,
    Proposal,
    ProposalVersion,
)
from apps.commercial.permissions import (
    can_manage_commercial,
    same_tenant,
)
from apps.commercial.services import (
    CONTRACT_TRANSITIONS,
    add_contract_package,
    add_contract_site,
    create_contract,
    create_proposal,
    update_contract_package,
    update_contract_site,
)
from apps.crm.models import Lead, PublicInquiry
from apps.projects.models import Package, Project, Site

CURRENCY_SYMBOLS = {"IRT": "ریال", "USD": "دلار", "EUR": "یورو"}


def _request_user(serializer):
    request = serializer.context.get("request")
    return getattr(request, "user", None)


def _user_display(user):
    if user is None:
        return None
    return user.full_name or user.email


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


def _package_queryset(serializer):
    user = _request_user(serializer)
    qs = Package.objects.select_related("program__project")
    if user is None:
        return qs.none()
    if user.is_superuser:
        return qs
    tenant_id = getattr(user, "tenant_id", None)
    if not tenant_id:
        return qs.none()
    return qs.filter(program__project__tenant_id=tenant_id)


def _validate_line_items(value):
    if value in (None, ""):
        return []
    if not isinstance(value, list):
        raise serializers.ValidationError(
            "اقلام پیشنهاد باید به صورت فهرست JSON ثبت شوند."
        )
    for item in value:
        if not isinstance(item, dict):
            raise serializers.ValidationError(
                "هر قلم پیشنهاد باید به صورت شیء JSON باشد."
            )
    return value


class ApprovalSerializer(serializers.ModelSerializer):
    decision_display = serializers.CharField(
        source="get_decision_display", read_only=True,
    )
    decided_by_name = serializers.SerializerMethodField()
    proposal_version_label = serializers.SerializerMethodField()
    contract_number = serializers.SerializerMethodField()

    class Meta:
        model = Approval
        fields = (
            "id", "proposal_version", "proposal_version_label",
            "contract", "contract_number",
            "decision", "decision_display",
            "decided_by", "decided_by_name", "decided_at",
            "note", "created_at",
        )
        read_only_fields = fields

    def get_decided_by_name(self, obj):
        return _user_display(obj.decided_by)

    def get_proposal_version_label(self, obj):
        version = obj.proposal_version
        if version is None:
            return None
        return f"PROP-{version.proposal_id}-v{version.version_no}"

    def get_contract_number(self, obj):
        return obj.contract.contract_number if obj.contract else None


class ProposalVersionSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(
        source="get_status_display", read_only=True,
    )
    created_by_name = serializers.SerializerMethodField()
    submitted_by_name = serializers.SerializerMethodField()
    decided_by_name = serializers.SerializerMethodField()
    currency_display = serializers.SerializerMethodField()
    approvals = ApprovalSerializer(many=True, read_only=True)
    available_actions = serializers.SerializerMethodField()

    class Meta:
        model = ProposalVersion
        fields = (
            "id", "proposal", "version_no", "title", "scope_summary",
            "line_items", "total_amount", "currency", "currency_display",
            "payment_terms", "valid_until",
            "status", "status_display",
            "submitted_by", "submitted_by_name", "submitted_at",
            "decided_by", "decided_by_name", "decided_at", "decision_note",
            "created_by", "created_by_name", "created_at", "updated_at",
            "approvals", "available_actions",
        )
        read_only_fields = fields

    def get_created_by_name(self, obj):
        return _user_display(obj.created_by)

    def get_submitted_by_name(self, obj):
        return _user_display(obj.submitted_by)

    def get_decided_by_name(self, obj):
        return _user_display(obj.decided_by)

    def get_currency_display(self, obj):
        return CURRENCY_SYMBOLS.get(obj.currency, obj.currency)

    def get_available_actions(self, obj):
        user = _request_user(self)
        if not user or not getattr(user, "is_authenticated", False):
            return []
        proposal = obj.proposal
        if not same_tenant(user, proposal.tenant_id):
            return []
        actions = []
        if obj.status == ProposalVersion.Status.DRAFT and can_manage_commercial(user):
            actions.append("submit")
        if obj.status == ProposalVersion.Status.SUBMITTED and can_manage_commercial(user):
            if proposal.created_by_id != getattr(user, "id", None):
                actions.extend(["approve", "reject"])
        return actions


class ProposalVersionInputSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255, trim_whitespace=True)
    scope_summary = serializers.CharField(required=False, allow_blank=True, default="")
    line_items = serializers.JSONField(required=False, default=list)
    total_amount = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=Decimal("0.00"),
    )
    currency = serializers.ChoiceField(
        choices=CURRENCY_CHOICES, required=False, default="IRT",
    )
    payment_terms = serializers.CharField(required=False, allow_blank=True, default="")
    valid_until = serializers.DateField(required=False, allow_null=True, default=None)

    def validate_line_items(self, value):
        return _validate_line_items(value)

    def validate_total_amount(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("مبلغ نباید منفی باشد.")
        return value


class ProposalDecisionInputSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["approved", "rejected"])
    note = serializers.CharField(required=False, allow_blank=True, default="")


class ProposalSerializer(serializers.ModelSerializer):
    inquiry = serializers.PrimaryKeyRelatedField(
        queryset=PublicInquiry.objects.none(), required=False, allow_null=True,
    )
    lead = serializers.PrimaryKeyRelatedField(
        queryset=Lead.objects.none(), required=False, allow_null=True,
    )
    project = serializers.PrimaryKeyRelatedField(
        queryset=Project.objects.none(), required=False, allow_null=True,
    )
    anchor_type = serializers.CharField(write_only=True, required=False)
    # Project primary keys are UUIDs while inquiry/lead keys are integers, so
    # accept the anchor id as a string and let the service resolve the PK.
    anchor_id = serializers.CharField(write_only=True, required=False)
    title = serializers.CharField(write_only=True, required=False, max_length=255)
    scope_summary = serializers.CharField(
        write_only=True, required=False, allow_blank=True, default="",
    )
    line_items = serializers.JSONField(
        write_only=True, required=False, default=list,
    )
    total_amount = serializers.DecimalField(
        write_only=True, max_digits=18, decimal_places=2,
        required=False, default=Decimal("0.00"),
    )
    currency = serializers.ChoiceField(
        write_only=True, choices=CURRENCY_CHOICES, required=False, default="IRT",
    )
    payment_terms = serializers.CharField(
        write_only=True, required=False, allow_blank=True, default="",
    )
    valid_until = serializers.DateField(
        write_only=True, required=False, allow_null=True, default=None,
    )

    tenant = serializers.PrimaryKeyRelatedField(read_only=True)
    created_by = serializers.PrimaryKeyRelatedField(read_only=True)
    current_version = serializers.PrimaryKeyRelatedField(read_only=True)
    accepted_by = serializers.PrimaryKeyRelatedField(read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    created_by_name = serializers.SerializerMethodField()
    accepted_by_name = serializers.SerializerMethodField()
    inquiry_label = serializers.SerializerMethodField()
    lead_label = serializers.SerializerMethodField()
    project_label = serializers.SerializerMethodField()
    versions_count = serializers.SerializerMethodField()
    latest_version_status = serializers.SerializerMethodField()
    current_version_detail = ProposalVersionSerializer(
        source="current_version", read_only=True,
    )
    versions = ProposalVersionSerializer(many=True, read_only=True)
    can_edit = serializers.SerializerMethodField()

    class Meta:
        model = Proposal
        fields = (
            "id", "tenant",
            "inquiry", "inquiry_label",
            "lead", "lead_label",
            "project", "project_label",
            "status", "status_display",
            "created_by", "created_by_name", "created_at", "updated_at",
            "current_version", "current_version_detail", "versions",
            "versions_count", "latest_version_status",
            "accepted_at", "accepted_by", "accepted_by_name",
            "can_edit",
            "anchor_type", "anchor_id", "title", "scope_summary",
            "line_items", "total_amount", "currency", "payment_terms",
            "valid_until",
        )
        read_only_fields = (
            "id", "tenant", "status", "created_by", "created_at", "updated_at",
            "current_version", "accepted_at", "accepted_by",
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

    def validate_line_items(self, value):
        return _validate_line_items(value)

    def validate_total_amount(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("مبلغ نباید منفی باشد.")
        return value

    def _resolve_anchor_type_id(self, validated_data):
        anchor_type = validated_data.get("anchor_type")
        anchor_id = validated_data.get("anchor_id")
        if anchor_type or anchor_id:
            anchor_type = (anchor_type or "").strip().lower()
            if anchor_type not in ("inquiry", "lead", "project"):
                raise serializers.ValidationError({
                    "anchor_type": "نوع لنگر باید یکی از inquiry، lead یا project باشد.",
                })
            if not anchor_id:
                raise serializers.ValidationError({
                    "anchor_id": "شناسه لنگر الزامی است.",
                })
            return anchor_type, anchor_id
        for key in ("inquiry", "lead", "project"):
            obj = validated_data.get(key)
            if obj is not None:
                return key, obj.pk
        if self.instance is not None:
            for key in ("inquiry", "lead", "project"):
                obj = getattr(self.instance, key, None)
                if obj is not None:
                    return key, obj.pk
        raise serializers.ValidationError({
            "anchor": "پیشنهاد تجاری باید به حداقل یکی از درخواست، سرنخ یا پروژه متصل باشد.",
        })

    def validate(self, attrs):
        if self.instance is None:
            if not (attrs.get("title") or "").strip():
                raise serializers.ValidationError({
                    "title": "عنوان نسخه پیشنهاد الزامی است.",
                })
            self._resolve_anchor_type_id(attrs)
            return attrs
        # Update: validate at least one anchor remains.
        anchor_present = any(
            attrs.get(key, getattr(self.instance, key, None)) is not None
            for key in ("inquiry", "lead", "project")
        )
        if not anchor_present:
            raise serializers.ValidationError({
                "anchor": "پیشنهاد تجاری باید به حداقل یکی از درخواست، سرنخ یا پروژه متصل باشد.",
            })
        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        anchor_type, anchor_id = self._resolve_anchor_type_id(validated_data)
        fields = {
            "title": validated_data.get("title", ""),
            "scope_summary": validated_data.get("scope_summary", ""),
            "line_items": validated_data.get("line_items", []),
            "total_amount": validated_data.get("total_amount", Decimal("0.00")),
            "currency": validated_data.get("currency", "IRT"),
            "payment_terms": validated_data.get("payment_terms", ""),
            "valid_until": validated_data.get("valid_until"),
        }
        return create_proposal(
            anchor_type=anchor_type,
            anchor_id=anchor_id,
            user=user,
            request=request,
            **fields,
        )

    def update(self, instance, validated_data):
        allowed_statuses = (Proposal.Status.DRAFT, Proposal.Status.REJECTED)
        if instance.status not in allowed_statuses:
            raise serializers.ValidationError({
                "status": "ویرایش پیشنهاد فقط در وضعیت پیش‌نویس یا ردشده مجاز است.",
            })
        for key in ("inquiry", "lead", "project"):
            if key in validated_data:
                setattr(instance, key, validated_data[key])
        instance.full_clean()
        instance.save(update_fields=[
            "inquiry", "lead", "project", "updated_at",
        ])
        return instance

    def get_created_by_name(self, obj):
        return _user_display(obj.created_by)

    def get_accepted_by_name(self, obj):
        return _user_display(obj.accepted_by)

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

    def get_versions_count(self, obj):
        return obj.versions.count()

    def get_latest_version_status(self, obj):
        if obj.current_version_id and obj.current_version:
            return obj.current_version.status
        latest = obj.versions.order_by("-version_no").first()
        return latest.status if latest else None

    def get_can_edit(self, obj):
        user = _request_user(self)
        if not user or not getattr(user, "is_authenticated", False):
            return False
        if obj.status not in (Proposal.Status.DRAFT, Proposal.Status.REJECTED):
            return False
        return bool(can_manage_commercial(user) and same_tenant(user, obj.tenant_id))


class ContractPackageSerializer(serializers.ModelSerializer):
    contract = serializers.PrimaryKeyRelatedField(read_only=True)
    package = serializers.PrimaryKeyRelatedField(
        queryset=Package.objects.none(), required=False, allow_null=True,
    )
    package_label = serializers.SerializerMethodField()

    class Meta:
        model = ContractPackage
        fields = (
            "id", "contract", "package", "package_label",
            "name", "quantity", "unit_price", "total", "notes",
            "created_at", "updated_at",
        )
        read_only_fields = (
            "id", "contract", "package_label", "created_at", "updated_at",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["package"].queryset = _package_queryset(self)

    def get_package_label(self, obj):
        if not obj.package:
            return None
        return f"{obj.package.name} ({obj.package.program.code})"

    def validate(self, attrs):
        attrs = super().validate(attrs)
        qty = attrs.get("quantity", getattr(self.instance, "quantity", Decimal("1")))
        price = attrs.get(
            "unit_price", getattr(self.instance, "unit_price", Decimal("0")),
        )
        if qty is not None and qty < 0:
            raise serializers.ValidationError({"quantity": "مقدار نباید منفی باشد."})
        if price is not None and price < 0:
            raise serializers.ValidationError({"unit_price": "قیمت نباید منفی باشد."})
        if "total" not in attrs and self.instance is None:
            attrs["total"] = ((qty or Decimal("0")) * (price or Decimal("0"))).quantize(
                Decimal("0.01")
            )
        total = attrs.get("total", getattr(self.instance, "total", None))
        if total is not None and total < 0:
            raise serializers.ValidationError({"total": "مبلغ کل نباید منفی باشد."})
        if self.instance is None and "name" not in attrs:
            package = attrs.get("package")
            if package is not None:
                attrs["name"] = package.name
        return attrs


class ContractSiteSerializer(serializers.ModelSerializer):
    contract = serializers.PrimaryKeyRelatedField(read_only=True)
    site = serializers.PrimaryKeyRelatedField(
        queryset=Site.objects.none(), required=False, allow_null=True,
    )
    site_label = serializers.SerializerMethodField()

    class Meta:
        model = ContractSite
        fields = (
            "id", "contract", "site", "site_label",
            "name", "address", "capacity_kw", "notes",
            "created_at", "updated_at",
        )
        read_only_fields = (
            "id", "contract", "site_label", "created_at", "updated_at",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["site"].queryset = _tenant_queryset(self, Site.objects.all())

    def get_site_label(self, obj):
        if not obj.site:
            return None
        return f"{obj.site.code} — {obj.site.name or obj.site.province}"

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if self.instance is None and "name" not in attrs:
            site = attrs.get("site")
            if site is not None:
                attrs["name"] = site.name or site.code
        capacity = attrs.get(
            "capacity_kw", getattr(self.instance, "capacity_kw", None),
        )
        if capacity is not None and capacity < 0:
            raise serializers.ValidationError({"capacity_kw": "ظرفیت نباید منفی باشد."})
        return attrs


class ContractSerializer(serializers.ModelSerializer):
    proposal = serializers.PrimaryKeyRelatedField(
        queryset=Proposal.objects.none(), required=False, allow_null=True,
    )
    currency = serializers.ChoiceField(
        choices=CURRENCY_CHOICES, required=False,
    )
    tenant = serializers.PrimaryKeyRelatedField(read_only=True)
    contract_number = serializers.CharField(read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    created_by = serializers.PrimaryKeyRelatedField(read_only=True)
    created_by_name = serializers.SerializerMethodField()
    proposal_label = serializers.SerializerMethodField()
    packages = ContractPackageSerializer(many=True, read_only=True)
    sites = ContractSiteSerializer(many=True, read_only=True)
    available_transitions = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()

    class Meta:
        model = Contract
        fields = (
            "id", "tenant", "proposal", "proposal_label",
            "contract_number", "status", "status_display",
            "signed_at", "effective_from", "effective_to",
            "total_amount", "currency",
            "created_by", "created_by_name", "created_at", "updated_at",
            "notes", "packages", "sites",
            "available_transitions", "can_edit",
        )
        read_only_fields = (
            "id", "tenant", "contract_number", "status", "signed_at",
            "created_by", "created_at", "updated_at",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["proposal"].queryset = _tenant_queryset(
            self, Proposal.objects.all(),
        )

    def validate(self, attrs):
        if self.instance is None:
            if attrs.get("proposal") is None:
                raise serializers.ValidationError({
                    "proposal": "انتخاب پیشنهاد برای ایجاد قرارداد الزامی است.",
                })
        effective_from = attrs.get(
            "effective_from", getattr(self.instance, "effective_from", None),
        )
        effective_to = attrs.get(
            "effective_to", getattr(self.instance, "effective_to", None),
        )
        if effective_from and effective_to and effective_to < effective_from:
            raise serializers.ValidationError({
                "effective_to": "تاریخ پایان اعتبار نباید پیش از تاریخ شروع باشد.",
            })
        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        proposal = validated_data.get("proposal")
        return create_contract(
            proposal,
            user=user,
            total_amount=validated_data.get("total_amount"),
            currency=validated_data.get("currency"),
            effective_from=validated_data.get("effective_from"),
            effective_to=validated_data.get("effective_to"),
            notes=validated_data.get("notes", ""),
            request=request,
        )

    def update(self, instance, validated_data):
        if instance.status not in (Contract.Status.DRAFT, Contract.Status.ACTIVE):
            raise serializers.ValidationError({
                "status": "ویرایش قرارداد فقط در وضعیت پیش‌نویس یا فعال مجاز است.",
            })
        if (
            "proposal" in validated_data
            and validated_data["proposal"] is not None
            and validated_data["proposal"].pk != instance.proposal_id
        ):
            raise serializers.ValidationError({
                "proposal": "تغییر پیشنهاد متصل به قرارداد مجاز نیست.",
            })
        for key in (
            "effective_from", "effective_to", "total_amount", "currency", "notes",
        ):
            if key in validated_data:
                setattr(instance, key, validated_data[key])
        instance.full_clean()
        instance.save(update_fields=[
            "effective_from", "effective_to", "total_amount", "currency",
            "notes", "updated_at",
        ])
        return instance

    def get_created_by_name(self, obj):
        return _user_display(obj.created_by)

    def get_proposal_label(self, obj):
        if not obj.proposal:
            return None
        return f"PROP-{obj.proposal_id}"

    def get_available_transitions(self, obj):
        user = _request_user(self)
        if not user or not getattr(user, "is_authenticated", False):
            return []
        if not (can_manage_commercial(user) and same_tenant(user, obj.tenant_id)):
            return []
        return sorted(CONTRACT_TRANSITIONS.get(obj.status, set()))

    def get_can_edit(self, obj):
        user = _request_user(self)
        if not user or not getattr(user, "is_authenticated", False):
            return False
        return bool(
            can_manage_commercial(user)
            and same_tenant(user, obj.tenant_id)
            and obj.status in (Contract.Status.DRAFT, Contract.Status.ACTIVE)
        )


class ContractTransitionInputSerializer(serializers.Serializer):
    to_status = serializers.CharField(max_length=20)
    note = serializers.CharField(required=False, allow_blank=True, default="")


class ContractPackageInputSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    package = serializers.PrimaryKeyRelatedField(
        queryset=Package.objects.none(), required=False, allow_null=True,
    )
    quantity = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, default=Decimal("1.00"),
    )
    unit_price = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=Decimal("0.00"),
    )
    total = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, allow_null=True,
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["package"].queryset = _package_queryset(self)


class ContractSiteInputSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    site = serializers.PrimaryKeyRelatedField(
        queryset=Site.objects.none(), required=False, allow_null=True,
    )
    address = serializers.CharField(required=False, allow_blank=True, default="")
    capacity_kw = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, allow_null=True,
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["site"].queryset = _tenant_queryset(self, Site.objects.all())


class PackageUpdateInputSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, required=False)
    package = serializers.PrimaryKeyRelatedField(
        queryset=Package.objects.none(), required=False, allow_null=True,
    )
    quantity = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False,
    )
    unit_price = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False,
    )
    total = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, allow_null=True,
    )
    notes = serializers.CharField(required=False, allow_blank=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["package"].queryset = _package_queryset(self)


class SiteUpdateInputSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, required=False)
    site = serializers.PrimaryKeyRelatedField(
        queryset=Site.objects.none(), required=False, allow_null=True,
    )
    address = serializers.CharField(required=False, allow_blank=True)
    capacity_kw = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, allow_null=True,
    )
    notes = serializers.CharField(required=False, allow_blank=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["site"].queryset = _tenant_queryset(self, Site.objects.all())
