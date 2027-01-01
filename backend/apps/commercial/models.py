from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

CURRENCY_CHOICES = [
    ("IRT", "IRT"),
    ("USD", "USD"),
    ("EUR", "EUR"),
]
CURRENCY_VALUES = {choice[0] for choice in CURRENCY_CHOICES}


class Proposal(models.Model):
    """DEV-07b: commercial proposal anchored on inquiry, lead or project."""

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        SUBMITTED = "submitted", "ارسال‌شده"
        ACCEPTED = "accepted", "پذیرفته‌شده"
        REJECTED = "rejected", "ردشده"
        CANCELLED = "cancelled", "لغوشده"

    tenant = models.ForeignKey(
        "core.Tenant", on_delete=models.CASCADE,
        related_name="commercial_proposals",
    )
    inquiry = models.ForeignKey(
        "crm.PublicInquiry", null=True, blank=True,
        on_delete=models.CASCADE,
        related_name="commercial_proposals",
    )
    lead = models.ForeignKey(
        "crm.Lead", null=True, blank=True,
        on_delete=models.CASCADE,
        related_name="commercial_proposals",
    )
    project = models.ForeignKey(
        "projects.Project", null=True, blank=True,
        on_delete=models.CASCADE,
        related_name="commercial_proposals",
    )
    status = models.CharField(
        max_length=20, choices=Status.choices,
        default=Status.DRAFT, db_index=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="created_commercial_proposals",
    )
    current_version = models.ForeignKey(
        "commercial.ProposalVersion", null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    accepted_at = models.DateTimeField(null=True, blank=True)
    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="accepted_commercial_proposals",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                check=(
                    Q(inquiry__isnull=False)
                    | Q(lead__isnull=False)
                    | Q(project__isnull=False)
                ),
                name="commercial_proposal_requires_anchor",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant", "created_at"]),
            models.Index(fields=["tenant", "status"]),
        ]

    def __str__(self):
        return f"PROP-{self.pk or 'NEW'} ({self.status})"

    @staticmethod
    def _user_matches_tenant(user, tenant_id):
        if user is None:
            return True
        if getattr(user, "is_superuser", False):
            return True
        return bool(tenant_id) and user.tenant_id == tenant_id

    def clean(self):
        super().clean()
        errors = {}
        if not (self.inquiry_id or self.lead_id or self.project_id):
            errors["non_field_errors"] = (
                "پیشنهاد تجاری باید به حداقل یکی از درخواست، سرنخ یا پروژه متصل باشد."
            )
        if self.tenant_id:
            for field_name in ("inquiry", "lead", "project"):
                obj = getattr(self, field_name)
                if obj is not None and getattr(obj, "tenant_id", None) != self.tenant_id:
                    errors[field_name] = "موجودیت انتخاب‌شده باید متعلق به همان فضای کاری باشد."
            for field_name in ("created_by", "accepted_by"):
                if not self._user_matches_tenant(getattr(self, field_name), self.tenant_id):
                    errors[field_name] = "کاربر انتخاب‌شده باید متعلق به همان فضای کاری باشد."
        if errors:
            raise ValidationError(errors)


class ProposalVersion(models.Model):
    """Versioned proposal content; immutable after submit (service guard)."""

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        SUBMITTED = "submitted", "ارسال‌شده"
        ACCEPTED = "accepted", "پذیرفته‌شده"
        REJECTED = "rejected", "ردشده"

    proposal = models.ForeignKey(
        Proposal, on_delete=models.CASCADE,
        related_name="versions",
    )
    version_no = models.PositiveIntegerField()
    title = models.CharField(max_length=255)
    scope_summary = models.TextField(blank=True, default="")
    line_items = models.JSONField(default=list, blank=True)
    total_amount = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0.00"),
    )
    currency = models.CharField(
        max_length=3, choices=CURRENCY_CHOICES, default="IRT",
    )
    payment_terms = models.TextField(blank=True, default="")
    valid_until = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices,
        default=Status.DRAFT, db_index=True,
    )
    submitted_at = models.DateTimeField(null=True, blank=True)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="submitted_proposal_versions",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="decided_proposal_versions",
    )
    decision_note = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="created_proposal_versions",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-version_no"]
        unique_together = [("proposal", "version_no")]
        indexes = [
            models.Index(fields=["proposal", "status"]),
        ]

    def __str__(self):
        return f"Proposal {self.proposal_id} v{self.version_no} ({self.status})"


class Contract(models.Model):
    """DEV-07b: contract created from an accepted proposal version."""

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        ACTIVE = "active", "فعال"
        SIGNED = "signed", "امضاشده"
        CLOSED = "closed", "بسته‌شده"
        CANCELLED = "cancelled", "لغوشده"

    tenant = models.ForeignKey(
        "core.Tenant", on_delete=models.CASCADE,
        related_name="commercial_contracts",
    )
    proposal = models.OneToOneField(
        Proposal, on_delete=models.PROTECT, null=True, blank=True,
        related_name="contract",
    )
    contract_number = models.CharField(max_length=120, unique=True)
    status = models.CharField(
        max_length=20, choices=Status.choices,
        default=Status.DRAFT, db_index=True,
    )
    signed_at = models.DateTimeField(null=True, blank=True)
    effective_from = models.DateField(null=True, blank=True)
    effective_to = models.DateField(null=True, blank=True)
    total_amount = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0.00"),
    )
    currency = models.CharField(
        max_length=3, choices=CURRENCY_CHOICES, default="IRT",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="created_commercial_contracts",
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "status"]),
            models.Index(fields=["tenant", "created_at"]),
        ]

    def __str__(self):
        return f"{self.contract_number} ({self.status})"

    def clean(self):
        super().clean()
        errors = {}
        if self.effective_from and self.effective_to and self.effective_to < self.effective_from:
            errors["effective_to"] = "تاریخ پایان اعتبار نباید پیش از تاریخ شروع باشد."
        if errors:
            raise ValidationError(errors)


class Approval(models.Model):
    """Approval / rejection record for a proposal version or a contract."""

    class Decision(models.TextChoices):
        APPROVED = "approved", "تأییدشده"
        REJECTED = "rejected", "ردشده"

    proposal_version = models.ForeignKey(
        ProposalVersion, null=True, blank=True,
        on_delete=models.CASCADE,
        related_name="approvals",
    )
    contract = models.ForeignKey(
        Contract, null=True, blank=True,
        on_delete=models.CASCADE,
        related_name="approvals",
    )
    decision = models.CharField(max_length=20, choices=Decision.choices)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="commercial_approvals",
    )
    decided_at = models.DateTimeField(default=None, null=True, blank=True)
    note = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-decided_at", "-id"]
        constraints = [
            models.CheckConstraint(
                check=(
                    Q(proposal_version__isnull=False)
                    | Q(contract__isnull=False)
                ),
                name="commercial_approval_requires_target",
            ),
        ]
        indexes = [
            models.Index(fields=["proposal_version", "decision"]),
            models.Index(fields=["contract", "decision"]),
        ]

    def __str__(self):
        return f"Approval {self.pk} ({self.decision})"


class ContractPackage(models.Model):
    """Package line snapshot attached to a contract; FK is optional."""

    contract = models.ForeignKey(
        Contract, on_delete=models.CASCADE,
        related_name="packages",
    )
    package = models.ForeignKey(
        "projects.Package", null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="contract_packages",
    )
    name = models.CharField(max_length=200)
    quantity = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("1.00"),
    )
    unit_price = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0.00"),
    )
    total = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0.00"),
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.name} x {self.quantity}"


class ContractSite(models.Model):
    """Site snapshot attached to a contract; FK is optional."""

    contract = models.ForeignKey(
        Contract, on_delete=models.CASCADE,
        related_name="sites",
    )
    site = models.ForeignKey(
        "projects.Site", null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="contract_sites",
    )
    name = models.CharField(max_length=200)
    address = models.TextField(blank=True, default="")
    capacity_kw = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True,
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name or f"Contract site {self.pk}"
