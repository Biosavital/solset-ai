"""DEV-08a / BR-08-01: Lead→Project conversion service (Option C).

Preserves the Lead business reference verbatim as ``Project.code`` and
requires an existing valid Contract with a persisted ``contract_number``.
Identifiers are never regenerated or overwritten.
"""
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework.exceptions import (
    APIException,
    NotFound,
    PermissionDenied,
    ValidationError,
)

from apps.commercial.models import Contract
from apps.crm.models import Lead
from apps.projects.models import Project
from core.audit import log_audit
from core.models import Client

VALID_CONTRACT_STATUSES = {Contract.Status.ACTIVE, Contract.Status.SIGNED}


class HandoverConflict(APIException):
    """409 conflict for identifier/relationship clashes during handover."""

    status_code = 409
    default_code = "conflict"

    def __init__(self, key, message):
        super().__init__(detail={key: message}, code=self.default_code)


def _fail(key, message):
    raise ValidationError({key: message})


def _conflict(key, message):
    raise HandoverConflict(key, message)


def _can_convert(user):
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if getattr(user, "is_superuser", False):
        return True
    if not getattr(user, "tenant_id", None):
        return False
    role = getattr(user, "role", None)
    if role is None or getattr(role, "code", None) == "client":
        return False
    return bool(getattr(role, "can_create_project", False))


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


def _check_replay_conflicts(project, *, client_id, contract_id):
    if contract_id is not None and project.contract_id != contract_id:
        _conflict(
            "contract",
            "این سرنخ قبلاً با قرارداد دیگری به پروژه تبدیل شده است.",
        )
    if client_id is not None and project.client_id != client_id:
        _conflict(
            "client",
            "این سرنخ قبلاً با کارفرمای دیگری به پروژه تبدیل شده است.",
        )


def _raise_integrity_conflict(lead, selected_contract, *, client_id, contract_id):
    """Map a unique-constraint race to the right 409/200 outcome."""
    existing = (
        Project.objects.select_related("contract")
        .filter(lead_id=lead.id)
        .first()
    )
    if existing is not None:
        _check_replay_conflicts(
            existing, client_id=client_id, contract_id=contract_id,
        )
        return existing, False
    if Project.objects.filter(contract_id=selected_contract.pk).exists():
        _conflict(
            "contract",
            "این قرارداد قبلاً به پروژه دیگری متصل شده است.",
        )
    if Project.objects.filter(
        tenant_id=lead.tenant_id, code=lead.code,
    ).exists():
        _conflict(
            "code",
            "پروژه دیگری در این فضای کاری از کد مرجع این سرنخ استفاده می‌کند.",
        )
    raise IntegrityError("Lead→Project handover conflict could not be classified.")


@transaction.atomic
def convert_lead_to_project(
    *, lead_id, user, client_id=None, contract_id=None, name=None, request=None,
):
    """Convert a Lead into a DRAFT Project; returns ``(project, created)``.

    Idempotent: a repeated call returns the existing Project unchanged
    (``created=False``), raising a 409 conflict if the request explicitly
    supplies a different contract/client than the existing Project.
    """
    if not _can_convert(user):
        raise PermissionDenied("شما مجوز تبدیل سرنخ به پروژه را ندارید.")

    lead = (
        Lead.objects.select_for_update()
        .select_related("tenant", "client")
        .filter(pk=lead_id)
        .first()
    )
    if lead is None:
        raise NotFound("سرنخ مورد نظر یافت نشد.")
    if not getattr(user, "is_superuser", False):
        if (
            not getattr(user, "tenant_id", None)
            or user.tenant_id != lead.tenant_id
        ):
            raise PermissionDenied("شما به این سرنخ دسترسی ندارید.")

    existing = (
        Project.objects.select_for_update()
        .select_related("contract")
        .filter(lead_id=lead.id)
        .first()
    )
    if existing is not None:
        _check_replay_conflicts(
            existing, client_id=client_id, contract_id=contract_id,
        )
        return existing, False

    if lead.tenant_id is None:
        _fail("tenant", "سرنخ به فضای کاری متصل نیست.")
    if lead.status == "lost":
        _fail("lead_status", "سرنخ از دست‌رفته قابل تبدیل به پروژه نیست.")
    if not lead.code or not lead.code.strip():
        _fail("lead_code", "کد مرجع سرنخ برای تبدیل به پروژه الزامی است.")

    # ----- Client resolution (Q3: Lead.client else body client; no auto-create)
    provided_client = None
    if client_id is not None:
        provided_client = Client.objects.filter(pk=client_id).first()
        if provided_client is None:
            _fail("client", "کارفرمای انتخاب‌شده یافت نشد.")
    if lead.client_id:
        if (
            provided_client is not None
            and provided_client.pk != lead.client_id
        ):
            _fail(
                "client",
                "کارفرمای ارسالی با کارفرمای ثبت‌شده سرنخ یکسان نیست.",
            )
        client = lead.client
    else:
        if provided_client is None:
            _fail("client", "برای تبدیل سرنخ به پروژه، کارفرما الزامی است.")
        client = provided_client
    if client.tenant_id != lead.tenant_id:
        _fail("tenant", "کارفرما باید متعلق به همان فضای کاری سرنخ باشد.")

    # ----- Contract resolution via Proposal.lead (no duplicate relationship)
    contracts = list(
        Contract.objects.select_related("tenant", "proposal")
        .filter(proposal__lead_id=lead.id, proposal__isnull=False)
        .order_by("id")
    )
    if contract_id is not None:
        selected = next((c for c in contracts if c.pk == contract_id), None)
        if selected is None:
            _fail("contract", "قرارداد انتخاب‌شده به این سرنخ متصل نیست.")
    else:
        if not contracts:
            _fail("contract", "برای تبدیل سرنخ به پروژه، قرارداد معتبر الزامی است.")
        if len(contracts) > 1:
            _fail(
                "contract",
                "چند قرارداد به این سرنخ متصل است؛ قرارداد موردنظر را مشخص کنید.",
            )
        selected = contracts[0]

    if selected.pk is None:
        _fail("contract", "قرارداد باید ابتدا ذخیره شود.")
    if selected.status not in VALID_CONTRACT_STATUSES:
        _fail("contract_status", "وضعیت قرارداد باید فعال یا امضاشده باشد.")
    if not selected.contract_number or not selected.contract_number.strip():
        _fail("contract_number", "شماره قرارداد باید ثبت و ذخیره شده باشد.")

    # ----- Tenant consistency across Lead / Proposal / Contract / Client
    if selected.tenant_id != lead.tenant_id:
        _fail("tenant", "قرارداد باید متعلق به همان فضای کاری سرنخ باشد.")
    proposal = selected.proposal
    if proposal is None or proposal.lead_id != lead.id:
        _fail("contract", "قرارداد انتخاب‌شده به این سرنخ متصل نیست.")
    if proposal.tenant_id != lead.tenant_id:
        _fail("tenant", "پیشنهاد قرارداد باید متعلق به همان فضای کاری سرنخ باشد.")

    if Project.objects.filter(contract_id=selected.pk).exists():
        _conflict("contract", "این قرارداد قبلاً به پروژه دیگری متصل شده است.")

    # BR-08-01: never regenerate code; reject collision without mutating Lead.
    if Project.objects.filter(
        tenant_id=lead.tenant_id, code=lead.code,
    ).exists():
        _conflict(
            "code",
            "پروژه دیگری در این فضای کاری از کد مرجع این سرنخ استفاده می‌کند.",
        )

    project_name = (name or "").strip() if name is not None else ""
    if not project_name:
        project_name = lead.title

    project = Project(
        tenant=lead.tenant,
        code=lead.code,
        name=project_name,
        description=lead.notes or "",
        client=client,
        lead=lead,
        contract=selected,
        status=Project.Status.DRAFT,
        created_by=user,
    )
    try:
        with transaction.atomic():
            project.full_clean()
            project.save()
    except IntegrityError:
        return _raise_integrity_conflict(
            lead, selected, client_id=client_id, contract_id=contract_id,
        )
    except DjangoValidationError as exc:
        resolved = _raise_integrity_conflict(
            lead, selected, client_id=client_id, contract_id=contract_id,
        ) if (
            Project.objects.filter(lead_id=lead.id).exists()
            or Project.objects.filter(contract_id=selected.pk).exists()
            or Project.objects.filter(
                tenant_id=lead.tenant_id, code=lead.code,
            ).exists()
        ) else None
        if resolved is not None:
            return resolved
        if hasattr(exc, "message_dict"):
            raise ValidationError(exc.message_dict)
        raise ValidationError({"project": exc.messages})

    _audit(
        request=request,
        actor=user,
        action="create",
        model_name="Project",
        object_id=None,
        object_code=project.code,
        changes={
            "project_id": str(project.id),
            "lead_id": lead.id,
            "lead_reference_code": lead.code,
            "contract_id": selected.id,
            "contract_number": selected.contract_number,
            "created": True,
            "previous_lead_status": lead.status,
        },
        classification="internal",
        tenant=lead.tenant,
    )
    return project, True
