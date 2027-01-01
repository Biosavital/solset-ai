import secrets
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class ProjectQuerySet(models.QuerySet):
    def for_tenant(self, tenant):
        return self.filter(tenant=tenant)


class Project(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING_PM = "pending_pm", "Pending PM"
        PENDING_PMO = "pending_pmo", "Pending PMO"
        APPROVED = "approved", "Approved"
        PUBLISHED = "published", "Published"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    tenant = models.ForeignKey(
        "core.Tenant", on_delete=models.CASCADE, related_name="projects",
    )
    code = models.CharField(max_length=40, help_text="Unique per tenant.")
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)

    # ← core.Client (نه crm.Client)
    client = models.ForeignKey(
        "core.Client", on_delete=models.PROTECT, related_name="projects",
    )
    # ← apps.crm.Lead
    lead = models.OneToOneField(
        "crm.Lead", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="project",
    )
    # ← apps.commercial.Contract (BR-08-01)
    contract = models.OneToOneField(
        "commercial.Contract", null=True, blank=True,
        on_delete=models.PROTECT, related_name="project",
    )

    status = models.CharField(
        max_length=16, choices=Status.choices,
        default=Status.DRAFT, db_index=True,
    )

    section = models.CharField(max_length=64, blank=True)
    e_progress = models.PositiveSmallIntegerField(default=0)
    p_progress = models.PositiveSmallIntegerField(default=0)
    c_progress = models.PositiveSmallIntegerField(default=0)
    f_progress = models.PositiveSmallIntegerField(default=0)

    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    budget = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="IRR")

    delay_cause = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="created_projects",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProjectQuerySet.as_manager()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "code"], name="uniq_project_code_per_tenant",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant", "status"]),
            models.Index(fields=["tenant", "section"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} — {self.name}"

    def clean(self):
        """Invariants: client/tenant and lead/contract/tenant consistency."""
        super().clean()
        errors = {}
        if self.client_id and self.tenant_id:
            if self.client.tenant_id != self.tenant_id:
                errors['client'] = (
                    'کارفرمای پروژه باید متعلق به همان فضای کاری پروژه باشد.'
                )
        if self.lead_id and self.code != self.lead.code:
            errors['code'] = 'کد پروژه باید با کد مرجع سرنخ یکسان باشد.'
        if self.contract_id:
            contract = self.contract
            if not self.lead_id:
                errors['lead'] = (
                    'پروژه دارای قرارداد باید به سرنخ مرتبط باشد.'
                )
            if self.tenant_id:
                if contract.tenant_id != self.tenant_id:
                    errors['contract'] = (
                        'قرارداد پروژه باید متعلق به همان فضای کاری پروژه باشد.'
                    )
                if (
                    self.lead_id
                    and self.lead.tenant_id != self.tenant_id
                ):
                    errors['lead'] = (
                        'سرنخ پروژه باید متعلق به همان فضای کاری پروژه باشد.'
                    )
            if self.lead_id:
                proposal = contract.proposal
                if proposal is None:
                    errors['contract'] = (
                        'قرارداد پروژه باید به پیشنهاد مرتبط با همین سرنخ متصل باشد.'
                    )
                elif (
                    (self.tenant_id and proposal.tenant_id != self.tenant_id)
                    or proposal.lead_id != self.lead_id
                ):
                    errors['contract'] = (
                        'قرارداد پروژه باید از پیشنهاد مرتبط با همین سرنخ و فضای کاری باشد.'
                    )
        if errors:
            raise ValidationError(errors)

    @property
    def overall_progress(self) -> int:
        return (self.e_progress + self.p_progress + self.c_progress + self.f_progress) // 4

    @property
    def weighted_progress(self):
        """Weighted progress across WBS L1 milestones. None if no weights set."""
        items = list(self.milestones.filter(weight__gt=0))
        total = sum(float(m.weight) for m in items)
        if total <= 0:
            return None
        return round(sum(float(m.weight) * m.progress for m in items) / total, 1)


class Milestone(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="milestones")
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    due_date = models.DateField(null=True, blank=True)
    completed_at = models.DateField(null=True, blank=True)
    progress = models.PositiveSmallIntegerField(default=0)
    weight = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        help_text="WBS L1 weight in percent (used for weighted progress)",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["due_date", "id"]

    def __str__(self):
        return f"{self.project.code} :: {self.name}"


class Payment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        OVERDUE = "overdue", "Overdue"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="payments")
    milestone = models.ForeignKey(
        Milestone, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="payments",
    )
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=3, default="IRR")
    due_date = models.DateField(null=True, blank=True)
    paid_at = models.DateField(null=True, blank=True)
    invoice_no = models.CharField(max_length=64, blank=True)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.PENDING)

    class Meta:
        ordering = ["due_date", "id"]


class Document(models.Model):
    class Visibility(models.TextChoices):
        INTERNAL = "internal", "Internal"
        CLIENT = "client", "Client"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING_PM = "pending_pm", "Pending PM"
        PENDING_PMO = "pending_pmo", "Pending PMO"
        APPROVED = "approved", "Approved"
        PUBLISHED = "published", "Published"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="documents")
    name = models.CharField(max_length=255)
    type = models.CharField(max_length=32, blank=True)
    file = models.FileField(upload_to="projects/documents/%Y/%m/", null=True, blank=True)
    visibility = models.CharField(
        max_length=8, choices=Visibility.choices, default=Visibility.INTERNAL,
    )
    doc_number = models.CharField(max_length=64, blank=True, default="")
    description = models.TextField(blank=True, default="")
    discipline = models.CharField(max_length=8, blank=True, default="")
    submit_class = models.CharField(
        max_length=4, blank=True, default="",
        help_text="IFA / IFC / IFI",
    )
    revision = models.CharField(max_length=8, blank=True, default="")
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    planned_date = models.DateField(null=True, blank=True)
    actual_date = models.DateField(null=True, blank=True)

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="uploaded_documents",
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

class ProjectWorkflowLog(models.Model):
    """
    DEPRECATED: Use apps.workflow.models.WorkflowLog instead.
    Kept for backward compatibility only (migrations reference it).
    New code MUST use WorkflowLog. Will be removed in a future migration.
    """

    class Action(models.TextChoices):
        SUBMIT = "submit", "Submit"
        APPROVE_PM = "approve_pm", "Approve by PM"
        REJECT_PM = "reject_pm", "Reject by PM"
        APPROVE_PMO = "approve_pmo", "Approve by PMO"
        REJECT_PMO = "reject_pmo", "Reject by PMO"
        PUBLISH = "publish", "Publish"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="workflow_logs")
    action = models.CharField(max_length=16, choices=Action.choices)
    from_state = models.CharField(max_length=16)
    to_state = models.CharField(max_length=16)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["project", "created_at"]),
        ]

    def __str__(self):
        return f"{self.project.code} {self.from_state}->{self.to_state}"


class Ticket(models.Model):
    class Source(models.TextChoices):
        INTERNAL = "internal", "Internal"
        CLIENT = "client", "Client"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In Progress"
        CLOSED = "closed", "Closed"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        NORMAL = "normal", "Normal"
        HIGH = "high", "High"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="tickets")
    source = models.CharField(max_length=8, choices=Source.choices, db_index=True)
    subject = models.CharField(max_length=255)
    body = models.TextField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN)
    priority = models.CharField(max_length=8, choices=Priority.choices, default=Priority.NORMAL)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.PROTECT, related_name="created_tickets",
    )
    created_by_client = models.ForeignKey(
        "core.Client", null=True, blank=True,
        on_delete=models.PROTECT, related_name="created_tickets",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"#{self.pk} [{self.source}] {self.subject[:40]}"


class TicketMessage(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.PROTECT, related_name="ticket_messages",
    )
    author_client = models.ForeignKey(
        "core.Client", null=True, blank=True,
        on_delete=models.PROTECT, related_name="ticket_messages",
    )
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"msg on ticket #{self.ticket_id}"


class MeetingRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="meeting_requests")
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.PROTECT, related_name="requested_meetings",
    )
    requested_by_client = models.ForeignKey(
        "core.Client", null=True, blank=True,
        on_delete=models.PROTECT, related_name="requested_meetings",
    )
    proposed_date = models.DateTimeField()
    purpose = models.TextField()
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.PENDING)
    response_note = models.TextField(blank=True, default="")
    responded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="responded_meetings",
    )
    responded_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"meeting for {self.project.code}"


class ProcurementItem(models.Model):
    """Long-lead procurement item shown in the client portal."""

    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not Started"
        PO_ISSUED = "po_issued", "PO Issued"
        IN_PRODUCTION = "in_production", "In Production"
        IN_TRANSIT = "in_transit", "In Transit"
        DELIVERED = "delivered", "Delivered"
        DELAYED = "delayed", "Delayed"

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="procurement_items",
    )
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    wbs_code = models.CharField(
        max_length=16, blank=True, default="",
        help_text="WBS L1 code, e.g. DSP-3",
    )
    # Internal-only fields (not exposed to the portal)
    vendor = models.CharField(max_length=200, blank=True, default="")
    po_number = models.CharField(max_length=64, blank=True, default="")

    po_date = models.DateField(null=True, blank=True)
    expected_delivery = models.DateField(null=True, blank=True)
    actual_delivery = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.NOT_STARTED,
        db_index=True,
    )
    is_long_lead = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["expected_delivery", "id"]
        indexes = [
            models.Index(fields=["project", "is_long_lead", "status"]),
        ]

    def __str__(self):
        return f"{self.project.code} :: {self.name} [{self.status}]"


class ProgressSnapshot(models.Model):
    """Monthly progress report snapshot (E/P/C/F + narrative + optional file)."""

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="progress_snapshots",
    )
    period = models.DateField(help_text="First day of the reporting month")
    e_progress = models.PositiveSmallIntegerField(default=0)
    p_progress = models.PositiveSmallIntegerField(default=0)
    c_progress = models.PositiveSmallIntegerField(default=0)
    f_progress = models.PositiveSmallIntegerField(default=0)
    narrative = models.TextField(blank=True, default="")
    file = models.FileField(
        upload_to="projects/reports/%Y/%m/", null=True, blank=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="progress_snapshots",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-period"]
        constraints = [
            models.UniqueConstraint(
                fields=["project", "period"], name="uniq_progress_snapshot_period",
            ),
        ]

    def __str__(self):
        return f"{self.project.code} @ {self.period:%Y-%m}"

    @property
    def overall_progress(self) -> int:
        return (self.e_progress + self.p_progress + self.c_progress + self.f_progress) // 4


# ===== DEV-05: Program / Package (Province Group) / Site =====

SITE_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _generate_scoped_code(model, tenant_id, prefix):
    for _ in range(10):
        suffix = "".join(secrets.choice(SITE_CODE_ALPHABET) for _ in range(8))
        code = f"{prefix}-{suffix}"
        if not model.objects.filter(tenant_id=tenant_id, code=code).exists():
            return code
    return f"{prefix}-{uuid.uuid4().hex[:10].upper()}"


class Program(models.Model):
    """Project-level mother grouping for multi-site delivery (post-contract)."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ACTIVE = "active", "Active"
        ON_HOLD = "on_hold", "On Hold"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    tenant = models.ForeignKey(
        "core.Tenant", on_delete=models.CASCADE, related_name="programs",
    )
    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="programs",
    )
    code = models.CharField(max_length=32, blank=True, default="")
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.DRAFT,
        db_index=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="created_programs",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "code"], name="uniq_program_code_per_tenant",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant", "status"]),
        ]

    def __str__(self):
        return f"{self.code or 'PROGRAM'} — {self.name}"

    def clean(self):
        super().clean()
        if self.project_id and self.tenant_id:
            if self.project.tenant_id != self.tenant_id:
                raise ValidationError({
                    "project": "پروژه برنامه باید متعلق به همان فضای کاری باشد.",
                })

    def save(self, *args, **kwargs):
        if not self.code:
            tenant_code = "PRJ"
            if self.tenant_id:
                from core.models import Tenant
                tc = Tenant.objects.filter(pk=self.tenant_id).values_list(
                    "code", flat=True
                ).first()
                if tc:
                    tenant_code = tc
            self.code = _generate_scoped_code(type(self), self.tenant_id, f"{tenant_code}-PR")
        super().save(*args, **kwargs)


class Package(models.Model):
    """Province Group / delivery package that groups sites inside a Program."""

    program = models.ForeignKey(
        Program, on_delete=models.CASCADE, related_name="packages",
    )
    name = models.CharField(max_length=200)
    province = models.CharField(max_length=100, blank=True, default="")
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["program", "name"], name="uniq_package_name_per_program",
            ),
        ]

    def __str__(self):
        return f"{self.program.code} :: {self.name}"


class Site(models.Model):
    """Canonical physical solar site (single location with independent capacity)."""

    class InstallationType(models.TextChoices):
        GROUND = "ground", "زمینی"
        ROOF = "roof", "پشت‌بام"
        OTHER = "other", "سایر"

    class Status(models.TextChoices):
        PLANNED = "planned", "برنامه‌ریزی‌شده"
        ACTIVE = "active", "فعال"
        COMPLETED = "completed", "تکمیل‌شده"
        ON_HOLD = "on_hold", "متوقف"
        CANCELLED = "cancelled", "لغوشده"

    SCALE_BANDS = (
        ("micro", "خرد (≤1 MW)"),
        ("small", "کوچک (بیش از 1 تا 5 MW)"),
        ("medium", "متوسط (بیش از 5 تا 30 MW)"),
        ("large", "بزرگ (بیش از 30 MW)"),
    )

    tenant = models.ForeignKey(
        "core.Tenant", on_delete=models.CASCADE, related_name="sites",
    )
    program = models.ForeignKey(
        Program, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="sites",
    )
    package = models.ForeignKey(
        Package, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="sites",
    )
    # Pre-contract opportunity link (Lead-only sites are allowed by ADR-023).
    lead = models.ForeignKey(
        "crm.Lead", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="sites",
    )
    source_inquiry_site = models.OneToOneField(
        "crm.InquirySite", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="canonical_site",
    )
    code = models.CharField(max_length=32, blank=True, default="")
    name = models.CharField(max_length=200, blank=True, default="")
    province = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    address = models.CharField(max_length=300, blank=True, default="")
    latitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True,
    )
    longitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True,
    )
    unit_count = models.PositiveIntegerField(
        default=1, validators=[MinValueValidator(1)],
    )
    capacity_per_unit_kw = models.DecimalField(
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    total_capacity_kw = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00"),
    )
    installation_type = models.CharField(
        max_length=16, choices=InstallationType.choices,
        blank=True, default="",
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PLANNED,
        db_index=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="created_sites",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "code"], name="uniq_site_code_per_tenant",
            ),
            models.CheckConstraint(
                check=models.Q(lead__isnull=False) | models.Q(program__isnull=False),
                name="site_requires_lead_or_program",
            ),
            models.CheckConstraint(
                check=models.Q(latitude__isnull=True)
                | models.Q(latitude__gte=-90, latitude__lte=90),
                name="site_latitude_range",
            ),
            models.CheckConstraint(
                check=models.Q(longitude__isnull=True)
                | models.Q(longitude__gte=-180, longitude__lte=180),
                name="site_longitude_range",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant", "status"]),
            models.Index(fields=["tenant", "province"]),
            models.Index(fields=["program", "status"]),
        ]

    def __str__(self):
        return f"{self.code or 'SITE'} — {self.name or self.province}"

    @property
    def scale_band(self):
        capacity = self.total_capacity_kw or Decimal("0")
        if capacity <= Decimal("1000"):
            return "micro"
        if capacity <= Decimal("5000"):
            return "small"
        if capacity <= Decimal("30000"):
            return "medium"
        return "large"

    def clean(self):
        super().clean()
        errors = {}
        if (self.latitude is None) != (self.longitude is None):
            errors["latitude"] = "عرض و طول جغرافیایی باید با هم ثبت شوند."
        if self.latitude is not None and not (Decimal("-90") <= self.latitude <= Decimal("90")):
            errors["latitude"] = "عرض جغرافیایی باید بین -90 و 90 باشد."
        if self.longitude is not None and not (Decimal("-180") <= self.longitude <= Decimal("180")):
            errors["longitude"] = "طول جغرافیایی باید بین -180 و 180 باشد."
        if self.program_id and self.tenant_id:
            if self.program.tenant_id != self.tenant_id:
                errors["program"] = "برنامه باید متعلق به همان فضای کاری سایت باشد."
        if self.lead_id and self.tenant_id:
            if self.lead.tenant_id != self.tenant_id:
                errors["lead"] = "سرنخ باید متعلق به همان فضای کاری سایت باشد."
        if self.package_id:
            if not self.program_id:
                errors["package"] = "بسته باید به یک برنامه متصل باشد."
            elif self.package.program_id != self.program_id:
                errors["package"] = "بسته باید متعلق به همان برنامه سایت باشد."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if not self.tenant_id and self.program_id:
            self.tenant_id = self.program.tenant_id
        if not self.code:
            tenant_code = "PRJ"
            if self.tenant_id:
                from core.models import Tenant
                tc = Tenant.objects.filter(pk=self.tenant_id).values_list(
                    "code", flat=True
                ).first()
                if tc:
                    tenant_code = tc
            self.code = _generate_scoped_code(type(self), self.tenant_id, f"{tenant_code}-ST")
        if not self.name:
            self.name = f"{self.province} / {self.city}".strip(" /")
        if self.capacity_per_unit_kw is not None and self.unit_count:
            self.total_capacity_kw = (
                Decimal(self.capacity_per_unit_kw) * int(self.unit_count)
            ).quantize(Decimal("0.01"))
        super().save(*args, **kwargs)


class DeliveryRecord(models.Model):
    class Status(models.TextChoices):
        PLANNED = "planned", "برنامه‌ریزی‌شده"
        IN_PROGRESS = "in_progress", "در حال اجرا"
        INSTALLED = "installed", "نصب‌شده"
        COMMISSIONED = "commissioned", "راه‌اندازی‌شده"
        HANDED_OVER = "handed_over", "تحویل‌شده"
        ON_HOLD = "on_hold", "متوقف موقت"
        CANCELLED = "cancelled", "لغوشده"

    tenant = models.ForeignKey("core.Tenant", on_delete=models.CASCADE)
    project = models.ForeignKey(
        Project, on_delete=models.PROTECT, related_name="deliveries",
    )
    site = models.ForeignKey(
        Site, on_delete=models.PROTECT, related_name="deliveries",
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PLANNED,
    )
    started_at = models.DateTimeField(null=True, blank=True)
    installed_at = models.DateTimeField(null=True, blank=True)
    commissioned_at = models.DateTimeField(null=True, blank=True)
    handed_over_at = models.DateTimeField(null=True, blank=True)
    progress_pct = models.PositiveSmallIntegerField(default=0)
    notes = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        "core.User", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="created_deliveries",
    )
    updated_by = models.ForeignKey(
        "core.User", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="updated_deliveries",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["site"],
                condition=models.Q(status__in=[
                    "planned", "in_progress", "on_hold",
                    "installed", "commissioned",
                ]),
                name="uniq_active_delivery_per_site",
            ),
            models.CheckConstraint(
                check=models.Q(progress_pct__gte=0, progress_pct__lte=100),
                name="delivery_progress_pct_range",
            ),
        ]

    def __str__(self):
        return f"Delivery {self.id} ({self.site.code if self.site_id else '?'}) — {self.status}"


class InstallationUnit(models.Model):
    class UnitType(models.TextChoices):
        PANEL = "panel", "پنل"
        INVERTER = "inverter", "اینورتر"
        BATTERY = "battery", "باتری"
        MOUNTING = "mounting", "سازه"
        CABLING = "cabling", "کابل‌کشی"
        METER = "meter", "کنتور"
        OTHER = "other", "سایر"

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار"
        INSTALLED = "installed", "نصب‌شده"
        VERIFIED = "verified", "تأییدشده"

    tenant = models.ForeignKey("core.Tenant", on_delete=models.CASCADE)
    delivery = models.ForeignKey(
        DeliveryRecord, on_delete=models.CASCADE, related_name="units",
    )
    unit_type = models.CharField(max_length=16, choices=UnitType.choices)
    serial_number = models.CharField(max_length=100, blank=True, default="")
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING,
    )
    installed_at = models.DateTimeField(null=True, blank=True)
    installed_by = models.ForeignKey(
        "core.User", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="installed_units",
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        "core.User", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="verified_units",
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                check=models.Q(quantity__gt=0),
                name="unit_quantity_positive",
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if (self.quantity or 0) > 1 and (self.serial_number or "").strip():
            errors["serial_number"] = "برای quantity>1 نباید serial_number ثبت شود."
        if self.delivery_id and self.tenant_id and self.delivery.tenant_id != self.tenant_id:
            errors["tenant"] = "Delivery در همان tenant نیست."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"Unit {self.id} ({self.unit_type}) — {self.status}"
