"""DEV-07a: Engineering assessment & report domain services.

All status changes happen here inside an explicit service call invoked by an
authenticated POST action. No serializer or signal changes report status, and
no automatic engineering decision or publish is ever issued.
"""
import copy
import os

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from apps.engineering.models import (
    EngineeringAssessment,
    EngineeringReportVersion,
)
from apps.engineering.permissions import (
    can_approve_report,
    can_publish_report,
    can_write,
    is_approver,
    same_tenant,
)
from core.audit import log_audit


class EngineeringError(Exception):
    """Invalid domain operation (HTTP 400)."""


class EngineeringPermissionError(EngineeringError):
    """Actor lacks permission for the domain operation (HTTP 403)."""


def _audit(
    request, actor, action, model_name, object_id=None, object_code="",
    changes=None, classification="internal", tenant=None,
):
    log_audit(
        request=request,
        action=action,
        model_name=model_name,
        object_id=object_id,
        object_code=object_code or "",
        classification=classification,
        changes=changes or {},
        actor_type="user",
        actor_id=getattr(actor, "id", None),
        actor_email=getattr(actor, "email", "") or "",
        tenant=tenant,
    )


def _require_tenant(actor, tenant_id):
    if not same_tenant(actor, tenant_id):
        raise EngineeringPermissionError(
            "شما به این ارزیابی مهندسی در فضای کاری فعلی دسترسی ندارید."
        )


def _require_writer(actor):
    if not can_write(actor):
        raise EngineeringPermissionError(
            "نقش شما اجازه ویرایش ارزیابی مهندسی را ندارد."
        )


def _user_belongs_to_tenant(user, tenant_id):
    if user is None:
        return True
    if getattr(user, "is_superuser", False):
        return True
    return user.tenant_id == tenant_id


@transaction.atomic
def create_report_version(assessment, actor, data, request=None):
    """Create the next draft report version with an atomic snapshot."""
    _require_tenant(actor, assessment.tenant_id)
    _require_writer(actor)

    locked = (
        EngineeringAssessment.objects.select_for_update()
        .select_related("tenant")
        .get(pk=assessment.pk)
    )
    if EngineeringReportVersion.objects.filter(
        assessment=locked,
        status__in=[
            EngineeringReportVersion.Status.DRAFT,
            EngineeringReportVersion.Status.PENDING_APPROVAL,
        ],
    ).exists():
        raise EngineeringError(
            "یک نسخه پیش‌نویس یا در انتظار تأیید برای این ارزیابی وجود دارد؛ "
            "ابتدا آن را تکمیل یا رد کنید."
        )

    last_version = (
        EngineeringReportVersion.objects.filter(assessment=locked)
        .aggregate(last=Max("version"))
        .get("last")
        or 0
    )
    version = last_version + 1

    data = data or {}
    file_obj = data.get("file")
    original_filename = ""
    if file_obj is not None:
        original_filename = os.path.basename(
            getattr(file_obj, "name", "") or ""
        )[:255]

    report = EngineeringReportVersion.objects.create(
        assessment=locked,
        version=version,
        status=EngineeringReportVersion.Status.DRAFT,
        summary=(data.get("summary") or "").strip(),
        file=file_obj or None,
        original_filename=original_filename,
        assumptions_snapshot=locked.assumptions,
        inputs_snapshot=copy.deepcopy(locked.inputs or {}),
        checklist_snapshot=copy.deepcopy(locked.checklist or {}),
        change_note=(data.get("change_note") or "").strip(),
        created_by=actor,
    )

    _audit(
        request, actor, "create", "EngineeringReportVersion",
        object_id=report.id,
        object_code=f"ENG-RPT-{locked.id}-v{version}",
        changes={
            "assessment": locked.id,
            "version": version,
            "status": report.status,
            "has_file": bool(file_obj),
        },
        tenant=locked.tenant,
    )
    return report


@transaction.atomic
def submit_report(report, actor, request=None):
    locked = (
        EngineeringReportVersion.objects.select_for_update()
        .select_related(
            "assessment__responsible_engineer",
            "assessment__assigned_approver",
            "assessment__tenant",
        )
        .get(pk=report.pk)
    )
    assessment = locked.assessment
    _require_tenant(actor, assessment.tenant_id)
    _require_writer(actor)

    if locked.status != EngineeringReportVersion.Status.DRAFT:
        raise EngineeringError("فقط گزارش پیش‌نویس قابل ارسال برای تأیید است.")

    responsible = assessment.responsible_engineer
    approver = assessment.assigned_approver
    if responsible is None:
        raise EngineeringError("ثبت مهندس مسئول پیش از ارسال گزارش الزامی است.")
    if approver is None:
        raise EngineeringError("ثبت تأییدکننده پیش از ارسال گزارش الزامی است.")
    if not _user_belongs_to_tenant(responsible, assessment.tenant_id):
        raise EngineeringError("مهندس مسئول باید متعلق به همان فضای کاری باشد.")
    if not _user_belongs_to_tenant(approver, assessment.tenant_id):
        raise EngineeringError("تأییدکننده باید متعلق به همان فضای کاری باشد.")
    if not is_approver(approver):
        raise EngineeringError(
            "تأییدکننده باید یکی از نقش‌های CTO، مدیر طرح یا PMO باشد."
        )
    if responsible.id == approver.id:
        raise EngineeringError("تأییدکننده باید با مهندس مسئول متفاوت باشد.")
    if not locked.summary.strip() and not locked.file:
        raise EngineeringError(
            "برای ارسال گزارش، ثبت خلاصه یا بارگذاری فایل گزارش الزامی است."
        )

    old_status = locked.status
    locked.status = EngineeringReportVersion.Status.PENDING_APPROVAL
    locked.submitted_by = actor
    locked.submitted_at = timezone.now()
    locked.save(update_fields=[
        "status", "submitted_by", "submitted_at", "updated_at",
    ])

    _audit(
        request, actor, "update", "EngineeringReportVersion",
        object_id=locked.id,
        object_code=f"ENG-RPT-{assessment.id}-v{locked.version}",
        changes={
            "status": [old_status, locked.status],
            "submitted_by": getattr(actor, "id", None),
        },
        tenant=assessment.tenant,
    )
    return locked


def _require_decision_permission(assessment, actor):
    if not can_approve_report(actor, assessment):
        raise EngineeringPermissionError(
            "شما مجاز به تأیید یا رد این گزارش نیستید."
        )


@transaction.atomic
def approve_report(report, actor, comment="", request=None):
    locked = (
        EngineeringReportVersion.objects.select_for_update()
        .select_related("assessment__tenant")
        .get(pk=report.pk)
    )
    assessment = locked.assessment
    _require_tenant(actor, assessment.tenant_id)
    _require_decision_permission(assessment, actor)

    if locked.status != EngineeringReportVersion.Status.PENDING_APPROVAL:
        raise EngineeringError("فقط گزارش در انتظار تأیید قابل تأیید است.")

    old_status = locked.status
    now = timezone.now()
    locked.status = EngineeringReportVersion.Status.APPROVED
    locked.approved_by = actor
    locked.approved_at = now
    locked.decision_note = (comment or "").strip()
    locked.save(update_fields=[
        "status", "approved_by", "approved_at", "decision_note", "updated_at",
    ])

    _audit(
        request, actor, "update", "EngineeringReportVersion",
        object_id=locked.id,
        object_code=f"ENG-RPT-{assessment.id}-v{locked.version}",
        changes={
            "status": [old_status, locked.status],
            "decision": "approved",
            "comment": locked.decision_note,
        },
        tenant=assessment.tenant,
    )
    return locked


@transaction.atomic
def reject_report(report, actor, comment, request=None):
    locked = (
        EngineeringReportVersion.objects.select_for_update()
        .select_related("assessment__tenant")
        .get(pk=report.pk)
    )
    assessment = locked.assessment
    _require_tenant(actor, assessment.tenant_id)
    _require_decision_permission(assessment, actor)

    if locked.status != EngineeringReportVersion.Status.PENDING_APPROVAL:
        raise EngineeringError("فقط گزارش در انتظار تأیید قابل رد شدن است.")
    comment = (comment or "").strip()
    if not comment:
        raise EngineeringError("ثبت دلیل رد گزارش الزامی است.")

    old_status = locked.status
    now = timezone.now()
    locked.status = EngineeringReportVersion.Status.REJECTED
    locked.rejected_by = actor
    locked.rejected_at = now
    locked.decision_note = comment
    locked.save(update_fields=[
        "status", "rejected_by", "rejected_at", "decision_note", "updated_at",
    ])

    _audit(
        request, actor, "update", "EngineeringReportVersion",
        object_id=locked.id,
        object_code=f"ENG-RPT-{assessment.id}-v{locked.version}",
        changes={
            "status": [old_status, locked.status],
            "decision": "rejected",
            "comment": comment,
        },
        tenant=assessment.tenant,
    )
    return locked


@transaction.atomic
def publish_report(report, actor, request=None):
    locked = (
        EngineeringReportVersion.objects.select_for_update()
        .select_related("assessment__tenant")
        .get(pk=report.pk)
    )
    assessment = locked.assessment
    _require_tenant(actor, assessment.tenant_id)
    if not can_publish_report(actor):
        raise EngineeringPermissionError(
            "فقط نقش‌های CTO، مدیر طرح یا PMO مجاز به انتشار گزارش هستند."
        )
    if locked.status != EngineeringReportVersion.Status.APPROVED:
        raise EngineeringError("فقط گزارش تأییدشده قابل انتشار است.")

    now = timezone.now()
    superseded = (
        EngineeringReportVersion.objects.select_for_update()
        .filter(
            assessment_id=locked.assessment_id,
            status=EngineeringReportVersion.Status.PUBLISHED,
        )
        .exclude(pk=locked.pk)
    )
    superseded_count = superseded.update(
        status=EngineeringReportVersion.Status.SUPERSEDED,
        updated_at=now,
    )

    old_status = locked.status
    locked.status = EngineeringReportVersion.Status.PUBLISHED
    locked.published_by = actor
    locked.published_at = now
    locked.save(update_fields=[
        "status", "published_by", "published_at", "updated_at",
    ])

    _audit(
        request, actor, "update", "EngineeringReportVersion",
        object_id=locked.id,
        object_code=f"ENG-RPT-{assessment.id}-v{locked.version}",
        changes={
            "status": [old_status, locked.status],
            "superseded_versions": superseded_count,
        },
        tenant=assessment.tenant,
    )
    return locked


@transaction.atomic
def escalate_assessment(assessment, actor, escalated_to, reason, request=None):
    _require_tenant(actor, assessment.tenant_id)
    _require_writer(actor)
    reason = (reason or "").strip()
    if not reason:
        raise EngineeringError("ثبت دلیل ارجاع الزامی است.")
    if escalated_to is None:
        raise EngineeringError("انتخاب مهندس ارشد برای ارجاع الزامی است.")

    locked = (
        EngineeringAssessment.objects.select_for_update()
        .select_related("tenant")
        .get(pk=assessment.pk)
    )
    if not _user_belongs_to_tenant(escalated_to, locked.tenant_id):
        raise EngineeringError("مهندس ارشد باید متعلق به همان فضای کاری باشد.")
    if getattr(getattr(escalated_to, "role", None), "code", None) == "client":
        raise EngineeringError("ارجاع به نقش کارفرما مجاز نیست.")

    locked.escalated_to = escalated_to
    locked.escalation_reason = reason
    locked.escalated_by = actor
    locked.escalated_at = timezone.now()
    locked.save(update_fields=[
        "escalated_to", "escalation_reason", "escalated_by",
        "escalated_at", "updated_at",
    ])

    _audit(
        request, actor, "update", "EngineeringAssessment",
        object_id=locked.id,
        object_code=f"ENG-{locked.id}",
        changes={
            "escalated_to": getattr(escalated_to, "id", None),
            "escalation_reason": reason,
        },
        tenant=locked.tenant,
    )
    return locked
