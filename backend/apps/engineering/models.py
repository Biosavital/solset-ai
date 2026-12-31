from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class EngineeringAssessment(models.Model):
    """DEV-07a: human engineering assessment for a pre/post-contract anchor.

    An assessment may be anchored on a PublicInquiry, a Lead, or a Project
    (at least one is required), with an optional Site for multi-site cases.
    The model stores human inputs only; it never makes an automatic engineering
    decision or issue an automatic output.
    """

    tenant = models.ForeignKey(
        "core.Tenant", on_delete=models.CASCADE,
        related_name="engineering_assessments",
    )
    inquiry = models.ForeignKey(
        "crm.PublicInquiry", null=True, blank=True,
        on_delete=models.CASCADE,
        related_name="engineering_assessments",
    )
    lead = models.ForeignKey(
        "crm.Lead", null=True, blank=True,
        on_delete=models.CASCADE,
        related_name="engineering_assessments",
    )
    project = models.ForeignKey(
        "projects.Project", null=True, blank=True,
        on_delete=models.CASCADE,
        related_name="engineering_assessments",
    )
    site = models.ForeignKey(
        "projects.Site", null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="engineering_assessments",
    )

    title = models.CharField(max_length=255)
    scope_summary = models.TextField(blank=True, default="")
    capacity_kw_snapshot = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True,
    )
    checklist = models.JSONField(default=dict, blank=True)
    inputs = models.JSONField(default=dict, blank=True)
    assumptions = models.TextField(blank=True, default="")

    responsible_engineer = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="engineering_assessments_responsible",
    )
    assigned_approver = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="engineering_assessments_to_approve",
    )

    # ENG-07: referral of out-of-rule cases to a senior engineer.
    escalated_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="engineering_escalations",
    )
    escalation_reason = models.TextField(blank=True, default="")
    escalated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="engineering_escalations_made",
    )
    escalated_at = models.DateTimeField(null=True, blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="created_engineering_assessments",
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
                name="engineering_assessment_requires_anchor",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant", "created_at"]),
            models.Index(fields=["tenant", "project"]),
        ]

    def __str__(self):
        return f"ENG-{self.pk or 'NEW'} — {self.title}"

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
                "ارزیابی مهندسی باید به حداقل یکی از درخواست، سرنخ یا پروژه متصل باشد."
            )

        if self.tenant_id:
            for field_name in ("inquiry", "lead", "project", "site"):
                obj = getattr(self, field_name)
                if obj is not None and getattr(obj, "tenant_id", None) != self.tenant_id:
                    errors[field_name] = "موجودیت انتخاب‌شده باید متعلق به همان فضای کاری باشد."
            for field_name in (
                "responsible_engineer", "assigned_approver",
                "escalated_to", "escalated_by", "created_by",
            ):
                if not self._user_matches_tenant(getattr(self, field_name), self.tenant_id):
                    errors[field_name] = "کاربر انتخاب‌شده باید متعلق به همان فضای کاری باشد."

            if (
                self.responsible_engineer_id
                and self.assigned_approver_id
                and self.responsible_engineer_id == self.assigned_approver_id
            ):
                errors["assigned_approver"] = (
                    "تأییدکننده باید با مهندس مسئول متفاوت باشد."
                )

        if errors:
            raise ValidationError(errors)


class EngineeringReportVersion(models.Model):
    """Immutable-after-draft versioned engineering report (ENG-05/ENG-06)."""

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        PENDING_APPROVAL = "pending_approval", "در انتظار تأیید"
        APPROVED = "approved", "تأییدشده"
        REJECTED = "rejected", "ردشده"
        PUBLISHED = "published", "منتشرشده"
        SUPERSEDED = "superseded", "جایگزین‌شده"

    assessment = models.ForeignKey(
        EngineeringAssessment, on_delete=models.CASCADE,
        related_name="report_versions",
    )
    version = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20, choices=Status.choices,
        default=Status.DRAFT, db_index=True,
    )
    summary = models.TextField(blank=True, default="")
    file = models.FileField(
        upload_to="engineering/reports/%Y/%m/", null=True, blank=True,
    )
    original_filename = models.CharField(max_length=255, blank=True, default="")

    assumptions_snapshot = models.TextField(blank=True, default="")
    inputs_snapshot = models.JSONField(default=dict, blank=True)
    checklist_snapshot = models.JSONField(default=dict, blank=True)
    change_note = models.TextField(blank=True, default="")

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="created_engineering_reports",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="submitted_engineering_reports",
    )
    submitted_at = models.DateTimeField(null=True, blank=True)

    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="approved_engineering_reports",
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    rejected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="rejected_engineering_reports",
    )
    rejected_at = models.DateTimeField(null=True, blank=True)

    decision_note = models.TextField(blank=True, default="")

    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="published_engineering_reports",
    )
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-version"]
        constraints = [
            models.UniqueConstraint(
                fields=["assessment", "version"],
                name="uniq_engineering_report_version_per_assessment",
            ),
            models.UniqueConstraint(
                fields=["assessment"],
                condition=Q(status="published"),
                name="uniq_published_engineering_report_per_assessment",
            ),
            models.CheckConstraint(
                check=(
                    ~Q(status__in=["approved", "published", "superseded"])
                    | (
                        Q(approved_by__isnull=False)
                        & Q(approved_at__isnull=False)
                    )
                ),
                name="engineering_report_approved_requires_approver",
            ),
            models.CheckConstraint(
                check=(
                    ~Q(status__in=["published", "superseded"])
                    | (
                        Q(published_by__isnull=False)
                        & Q(published_at__isnull=False)
                    )
                ),
                name="engineering_report_published_requires_publisher",
            ),
        ]
        indexes = [
            models.Index(fields=["assessment", "status"]),
        ]

    def __str__(self):
        return f"Report {self.assessment_id} v{self.version} ({self.status})"


class EngineeringAttachment(models.Model):
    """Drawings / photos / documents attached to an engineering assessment."""

    class Kind(models.TextChoices):
        DRAWING = "drawing", "نقشه"
        PHOTO = "photo", "عکس"
        DOCUMENT = "document", "مدرک"
        OTHER = "other", "سایر"

    assessment = models.ForeignKey(
        EngineeringAssessment, on_delete=models.CASCADE,
        related_name="attachments",
    )
    kind = models.CharField(
        max_length=16, choices=Kind.choices, default=Kind.DOCUMENT,
    )
    file = models.FileField(upload_to="engineering/attachments/%Y/%m/")
    original_filename = models.CharField(max_length=255, blank=True, default="")
    description = models.CharField(max_length=300, blank=True, default="")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="uploaded_engineering_attachments",
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]
        indexes = [
            models.Index(fields=["assessment", "kind"]),
        ]

    def __str__(self):
        return f"Attachment {self.pk} — {self.original_filename or self.kind}"
