"""DEV-08b: Delivery records + InstallationUnit lifecycle."""
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import APIException

from apps.projects.models import DeliveryRecord, InstallationUnit, Site
from core.audit import log_audit


ELIGIBLE_TRANSITIONS = {
    "planned": {"in_progress", "on_hold", "cancelled"},
    "in_progress": {"installed", "on_hold", "cancelled"},
    "on_hold": {"in_progress", "cancelled"},
    "installed": {"commissioned", "cancelled"},
    "commissioned": {"handed_over"},
    "handed_over": set(),
    "cancelled": set(),
}


class DeliveryError(APIException):
    status_code = 400
    default_code = "delivery_error"

    def __init__(self, detail=None):
        if detail is None:
            detail = {"detail": "Delivery error"}
        super().__init__(detail=detail)


class DeliveryConflict(APIException):
    status_code = 409
    default_code = "delivery_conflict"

    def __init__(self, detail=None):
        if detail is None:
            detail = {"detail": "Delivery conflict"}
        super().__init__(detail=detail)


def _fail(key, message):
    raise DeliveryError({key: message})


def _audit(request, actor, action, model_name, object_id, object_code="",
           changes=None, classification="internal", tenant=None):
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


def derive_project_from_site(site):
    """Resolve the Project a Site belongs to via program or lead chain."""
    projects = set()
    if site.program_id and site.program.project_id:
        projects.add(site.program.project_id)
    if site.lead_id:
        # lead.project exists only if lead has been converted to project
        project = getattr(site.lead, "project", None)
        if project is not None:
            projects.add(project.id)
    if not projects:
        _fail("site", "این Site به هیچ Project متصل نیست.")
    if len(projects) > 1:
        _fail("site", "این Site به چند Project مختلف اشاره می‌کند.")
    from apps.projects.models import Project
    return Project.objects.get(pk=projects.pop())


@transaction.atomic
def create_delivery(*, site_id, user, request=None, notes=""):
    """Create a DeliveryRecord for a Site; derive project from site chain."""
    try:
        site = (
            Site.objects.select_for_update()
            .select_related("program", "lead", "tenant")
            .get(pk=site_id)
        )
    except (Site.DoesNotExist, ValueError, TypeError):
        _fail("site", "Site یافت نشد.")

    if not getattr(user, "is_superuser", False) and user.tenant_id != site.tenant_id:
        _fail("tenant", "Site در فضای کاری شما نیست.")

    project = derive_project_from_site(site)

    # Tenant integrity clarification B
    if project.tenant_id != site.tenant_id:
        _fail("tenant", "Project و Site در یک tenant نیستند.")

    # No active delivery on this site (partial unique is final guard;
    # check here for a friendlier error)
    if DeliveryRecord.objects.filter(
        site=site,
        status__in=["planned", "in_progress", "on_hold", "installed", "commissioned"],
    ).exists():
        raise DeliveryConflict({"site": "این Site از قبل یک Delivery فعال دارد."})

    delivery = DeliveryRecord(
        tenant=site.tenant,
        project=project,
        site=site,
        status=DeliveryRecord.Status.PLANNED,
        notes=notes or "",
        created_by=user,
        updated_by=user,
    )
    try:
        delivery.full_clean()
        with transaction.atomic():
            delivery.save()
    except DjangoValidationError as exc:
        raise DeliveryError(getattr(exc, "message_dict", None) or {"detail": [str(exc)]})
    except IntegrityError:
        raise DeliveryConflict({"site": "این Site از قبل یک Delivery فعال دارد."})

    _audit(
        request=request, actor=user, action="create",
        model_name="DeliveryRecord",
        object_id=delivery.id,
        object_code=f"DLV-{delivery.id}",
        changes={
            "project_id": str(project.id),
            "site_id": site.id,
            "status": delivery.status,
            "delivery_id": delivery.id,
        },
        tenant=delivery.tenant,
    )
    return delivery


@transaction.atomic
def transition_delivery(*, delivery_id, to_status, user, note="", request=None):
    """Advance a DeliveryRecord through the state machine."""
    try:
        locked = (
            DeliveryRecord.objects.select_for_update()
            .select_related("project", "site", "tenant")
            .get(pk=delivery_id)
        )
    except (DeliveryRecord.DoesNotExist, ValueError, TypeError):
        _fail("delivery", "Delivery یافت نشد.")

    if not getattr(user, "is_superuser", False) and user.tenant_id != locked.tenant_id:
        _fail("tenant", "Delivery در فضای کاری شما نیست.")

    if locked.status == to_status:
        _fail("status", "وضعیت فعلی و مقصد یکسان است.")

    allowed = ELIGIBLE_TRANSITIONS.get(locked.status, set())
    if to_status not in allowed:
        _fail(
            "status",
            f"انتقال از {locked.status} به {to_status} مجاز نیست.",
        )

    old_status = locked.status
    now = timezone.now()
    locked.status = to_status
    locked.updated_by = user
    if to_status == "in_progress":
        locked.started_at = now
    elif to_status == "installed":
        locked.installed_at = now
    elif to_status == "commissioned":
        locked.commissioned_at = now
    elif to_status == "handed_over":
        locked.handed_over_at = now

    locked.full_clean()
    locked.save()

    _audit(
        request=request, actor=user, action="update",
        model_name="DeliveryRecord",
        object_id=locked.id,
        object_code=f"DLV-{locked.id}",
        changes={
            "status": [old_status, locked.status],
            "note": note or "",
        },
        tenant=locked.tenant,
    )
    return locked


@transaction.atomic
def add_installation_unit(
    *, delivery_id, unit_type, quantity=1, serial_number="", notes="",
    user, request=None,
):
    """Add an InstallationUnit to a DeliveryRecord."""
    try:
        locked = (
            DeliveryRecord.objects.select_for_update()
            .select_related("project", "site", "tenant")
            .get(pk=delivery_id)
        )
    except (DeliveryRecord.DoesNotExist, ValueError, TypeError):
        _fail("delivery", "Delivery یافت نشد.")

    if not getattr(user, "is_superuser", False) and user.tenant_id != locked.tenant_id:
        _fail("tenant", "Delivery در فضای کاری شما نیست.")

    if locked.status not in ("planned", "in_progress"):
        _fail(
            "delivery_status",
            "در وضعیت فعلی Delivery نمی‌توان Unit اضافه کرد.",
        )

    unit = InstallationUnit(
        tenant=locked.tenant,
        delivery=locked,
        unit_type=unit_type,
        quantity=quantity,
        serial_number=serial_number or "",
        notes=notes or "",
    )
    try:
        unit.full_clean()
        with transaction.atomic():
            unit.save()
    except DjangoValidationError as exc:
        raise DeliveryError(getattr(exc, "message_dict", None) or {"detail": [str(exc)]})

    _audit(
        request=request, actor=user, action="create",
        model_name="InstallationUnit",
        object_id=unit.id,
        object_code=f"UNIT-{unit.id}",
        changes={
            "delivery_id": locked.id,
            "unit_type": unit.unit_type,
            "quantity": str(unit.quantity),
            "serial_number": unit.serial_number,
            "status": unit.status,
        },
        tenant=unit.tenant,
    )
    return unit


@transaction.atomic
def install_unit(*, unit_id, user, request=None):
    """Mark a unit as installed. Delivery must be in_progress; unit must be pending."""
    try:
        unit = (
            InstallationUnit.objects.select_for_update()
            .select_related("delivery", "tenant")
            .get(pk=unit_id)
        )
    except (InstallationUnit.DoesNotExist, ValueError, TypeError):
        _fail("unit", "Unit یافت نشد.")

    if not getattr(user, "is_superuser", False) and user.tenant_id != unit.tenant_id:
        _fail("tenant", "Unit در فضای کاری شما نیست.")

    if unit.delivery.status != "in_progress":
        _fail("delivery_status", "Delivery باید در وضعیت in_progress باشد.")
    if unit.status != "pending":
        _fail("status", "فقط Unit در وضعیت pending قابل نصب است.")

    unit.status = "installed"
    unit.installed_at = timezone.now()
    unit.installed_by = user
    unit.save()

    _audit(
        request=request, actor=user, action="update",
        model_name="InstallationUnit",
        object_id=unit.id,
        object_code=f"UNIT-{unit.id}",
        changes={
            "status": ["pending", "installed"],
            "delivery_id": unit.delivery_id,
        },
        tenant=unit.tenant,
    )
    return unit


@transaction.atomic
def verify_unit(*, unit_id, user, request=None):
    """Mark a unit as verified. Delivery must be installed; unit must be installed."""
    try:
        unit = (
            InstallationUnit.objects.select_for_update()
            .select_related("delivery", "tenant")
            .get(pk=unit_id)
        )
    except (InstallationUnit.DoesNotExist, ValueError, TypeError):
        _fail("unit", "Unit یافت نشد.")

    if not getattr(user, "is_superuser", False) and user.tenant_id != unit.tenant_id:
        _fail("tenant", "Unit در فضای کاری شما نیست.")

    if unit.delivery.status != "installed":
        _fail("delivery_status", "Delivery باید در وضعیت installed باشد.")
    if unit.status != "installed":
        _fail("status", "فقط Unit در وضعیت installed قابل تأیید است.")
    # Clarification C: verify installed_at is recorded
    if unit.installed_at is None:
        _fail("installed_at", "تاریخچهٔ نصب برای این Unit ثبت نشده است.")

    unit.status = "verified"
    unit.verified_at = timezone.now()
    unit.verified_by = user
    unit.save()

    _audit(
        request=request, actor=user, action="update",
        model_name="InstallationUnit",
        object_id=unit.id,
        object_code=f"UNIT-{unit.id}",
        changes={
            "status": ["installed", "verified"],
            "delivery_id": unit.delivery_id,
        },
        tenant=unit.tenant,
    )
    return unit


@transaction.atomic
def delete_unit(*, unit_id, user, request=None):
    """Delete an InstallationUnit only when pending."""
    try:
        unit = (
            InstallationUnit.objects.select_for_update()
            .select_related("delivery", "tenant")
            .get(pk=unit_id)
        )
    except (InstallationUnit.DoesNotExist, ValueError, TypeError):
        _fail("unit", "Unit یافت نشد.")

    if not getattr(user, "is_superuser", False) and user.tenant_id != unit.tenant_id:
        _fail("tenant", "Unit در فضای کاری شما نیست.")

    if unit.status != "pending":
        _fail("status", "فقط Unit در وضعیت pending قابل حذف است.")

    unit_id_snap = unit.id
    tenant_snap = unit.tenant
    delivery_id_snap = unit.delivery_id
    unit.delete()

    _audit(
        request=request, actor=user, action="delete",
        model_name="InstallationUnit",
        object_id=unit_id_snap,
        object_code=f"UNIT-{unit_id_snap}",
        changes={"delivery_id": delivery_id_snap, "deleted": True},
        tenant=tenant_snap,
    )
    return None
