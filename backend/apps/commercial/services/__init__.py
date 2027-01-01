"""DEV-07b: Commercial domain services.

All proposal/contract state changes happen inside these atomic service
functions; every mutation writes core.AuditLog. Domain guards raise DRF
ValidationError with an English key and a Persian message.
"""
import re
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.commercial.models import (
    CURRENCY_VALUES,
    Approval,
    Contract,
    ContractPackage,
    ContractSite,
    Proposal,
    ProposalVersion,
)
from apps.commercial.permissions import can_manage_commercial, same_tenant
from apps.crm.models import Lead, PublicInquiry
from apps.projects.models import Package, Project, Site
from core.audit import log_audit
from core.models import Tenant

ANCHOR_MODELS = {
    "inquiry": PublicInquiry,
    "lead": Lead,
    "project": Project,
}

CONTRACT_TRANSITIONS = {
    Contract.Status.DRAFT: {Contract.Status.ACTIVE, Contract.Status.CANCELLED},
    Contract.Status.ACTIVE: {Contract.Status.SIGNED, Contract.Status.CANCELLED},
    Contract.Status.SIGNED: {Contract.Status.CLOSED, Contract.Status.CANCELLED},
    Contract.Status.CLOSED: set(),
    Contract.Status.CANCELLED: set(),
}

PACKAGE_EDITABLE_STATUSES = {Contract.Status.DRAFT, Contract.Status.ACTIVE}
_UNSET = object()


def _raise(key, message):
    raise ValidationError({key: message})


def _check(condition, key, message):
    if not condition:
        _raise(key, message)


def _audit(
    request, actor, action, model_name, object_id=None, object_code="",
    changes=None, tenant=None, classification="internal",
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


def _require_writer(actor):
    if not actor or not getattr(actor, "is_authenticated", False):
        _raise("permission", "برای انجام این عملیات باید وارد سامانه شوید.")
    if not can_manage_commercial(actor):
        _raise("permission", "نقش شما اجازه مدیریت بخش تجاری را ندارد.")


def _require_same_tenant(actor, tenant_id):
    if not same_tenant(actor, tenant_id):
        _raise("permission", "شما به این موجودیت در فضای کاری فعلی دسترسی ندارید.")


def _to_decimal(value, key, default="0"):
    if value is None or value == "":
        value = default
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        _raise(key, "مقدار عددی نامعتبر است.")


def _non_negative(value, key):
    dec = _to_decimal(value, key)
    if dec < 0:
        _raise(key, "مقدار نباید منفی باشد.")
    return dec


def _validate_currency(currency):
    currency = (currency or "IRT").strip().upper()
    if currency not in CURRENCY_VALUES:
        _raise("currency", "واحد پول نامعتبر است. مقادیر مجاز: IRT، USD، EUR.")
    return currency


def _validate_line_items(line_items):
    if line_items is None:
        return []
    if not isinstance(line_items, list):
        _raise("line_items", "اقلام پیشنهاد باید به صورت فهرست JSON ثبت شوند.")
    for item in line_items:
        if not isinstance(item, dict):
            _raise("line_items", "هر قلم پیشنهاد باید به صورت شیء JSON باشد.")
    return line_items


def _validate_version_fields(title, line_items, total_amount, currency):
    title = (title or "").strip()
    if not title:
        _raise("title", "عنوان نسخه پیشنهاد الزامی است.")
    return {
        "title": title,
        "line_items": _validate_line_items(line_items),
        "total_amount": _non_negative(total_amount, "total_amount"),
        "currency": _validate_currency(currency),
    }


def _tenant_slug(tenant):
    raw = (getattr(tenant, "code", "") or "").strip()
    if not raw:
        raw = re.sub(r"[^A-Za-z0-9]+", "-", getattr(tenant, "name", "") or "")
        raw = raw.strip("-").lower()
    raw = re.sub(r"[^A-Za-z0-9-]+", "-", raw).strip("-")
    if not raw:
        raw = f"t{tenant.pk}"
    return raw[:30].strip("-") or f"t{tenant.pk}"


@transaction.atomic
def generate_contract_number(tenant):
    """Return CN-{tenant_slug}-{YYYY}-{seq}.

    Sequence is per tenant per year; a lock on the tenant row serializes
    concurrent allocation. The global unique constraint on contract_number
    is respected even if two tenants share the same prefix.
    """
    if tenant is None or not getattr(tenant, "pk", None):
        _raise("tenant", "فضای کاری برای تولید شماره قرارداد الزامی است.")
    # Serialize number allocation per tenant where the DB supports row locks.
    Tenant.objects.select_for_update().filter(pk=tenant.pk).first()
    year = timezone.localdate().year
    prefix = f"CN-{_tenant_slug(tenant)}-{year}-"
    max_seq = 0
    existing = Contract.objects.filter(
        contract_number__startswith=prefix,
    ).values_list("contract_number", flat=True)
    for number in existing:
        suffix = number[len(prefix):]
        if suffix.isdigit():
            max_seq = max(max_seq, int(suffix))
    return f"{prefix}{max_seq + 1:04d}"


@transaction.atomic
def create_proposal(
    *, anchor_type, anchor_id, user, title, scope_summary="", line_items=None,
    total_amount="0", currency="IRT", payment_terms="", valid_until=None,
    request=None,
):
    _require_writer(user)
    anchor_type = (anchor_type or "").strip().lower()
    if anchor_type not in ANCHOR_MODELS:
        _raise(
            "anchor_type",
            "نوع لنگر باید یکی از inquiry، lead یا project باشد.",
        )
    model = ANCHOR_MODELS[anchor_type]
    try:
        anchor = model.objects.get(pk=anchor_id)
    except (model.DoesNotExist, ValueError, TypeError):
        _raise("anchor_id", "لنگر انتخاب‌شده یافت نشد.")

    tenant = getattr(user, "tenant", None)
    if tenant is None:
        if not getattr(user, "is_superuser", False):
            _raise("permission", "کاربر به هیچ فضای کاری متصل نیست.")
        tenant = anchor.tenant
    if not same_tenant(user, anchor.tenant_id):
        _raise("anchor_id", "لنگر انتخاب‌شده باید متعلق به همان فضای کاری باشد.")

    fields = _validate_version_fields(
        title, line_items, total_amount, currency,
    )
    proposal = Proposal.objects.create(
        tenant=tenant,
        **{anchor_type: anchor},
        status=Proposal.Status.DRAFT,
        created_by=user,
    )
    version = ProposalVersion.objects.create(
        proposal=proposal,
        version_no=1,
        title=fields["title"],
        scope_summary=(scope_summary or "").strip(),
        line_items=fields["line_items"],
        total_amount=fields["total_amount"],
        currency=fields["currency"],
        payment_terms=(payment_terms or "").strip(),
        valid_until=valid_until,
        status=ProposalVersion.Status.DRAFT,
        created_by=user,
    )
    proposal.current_version = version
    proposal.save(update_fields=["current_version", "updated_at"])

    _audit(
        request, user, "create", "Proposal",
        object_id=proposal.id,
        object_code=f"PROP-{proposal.id}",
        changes={
            "anchor_type": anchor_type,
            "anchor_id": str(anchor.id),
            "status": proposal.status,
            "version_no": version.version_no,
            "title": version.title,
            "total_amount": str(version.total_amount),
            "currency": version.currency,
        },
        tenant=tenant,
    )
    return proposal


@transaction.atomic
def add_proposal_version(
    proposal, *, user, title, scope_summary="", line_items=None,
    total_amount="0", currency="IRT", payment_terms="", valid_until=None,
    request=None,
):
    locked = (
        Proposal.objects.select_for_update()
        .select_related("tenant")
        .get(pk=proposal.pk)
    )
    _require_writer(user)
    _require_same_tenant(user, locked.tenant_id)
    if locked.status not in (Proposal.Status.DRAFT, Proposal.Status.REJECTED):
        _raise(
            "proposal_status",
            "افزودن نسخه جدید فقط برای پیشنهاد پیش‌نویس یا ردشده مجاز است.",
        )
    fields = _validate_version_fields(
        title, line_items, total_amount, currency,
    )
    last_no = (
        ProposalVersion.objects.filter(proposal=locked)
        .aggregate(last=Max("version_no"))
        .get("last")
        or 0
    )
    version = ProposalVersion.objects.create(
        proposal=locked,
        version_no=last_no + 1,
        title=fields["title"],
        scope_summary=(scope_summary or "").strip(),
        line_items=fields["line_items"],
        total_amount=fields["total_amount"],
        currency=fields["currency"],
        payment_terms=(payment_terms or "").strip(),
        valid_until=valid_until,
        status=ProposalVersion.Status.DRAFT,
        created_by=user,
    )
    locked.current_version = version
    if locked.status == Proposal.Status.REJECTED:
        locked.status = Proposal.Status.DRAFT
    locked.save(update_fields=["current_version", "status", "updated_at"])

    _audit(
        request, user, "create", "ProposalVersion",
        object_id=version.id,
        object_code=f"PROP-{locked.id}-v{version.version_no}",
        changes={
            "proposal": locked.id,
            "version_no": version.version_no,
            "status": version.status,
            "title": version.title,
            "total_amount": str(version.total_amount),
            "currency": version.currency,
        },
        tenant=locked.tenant,
    )
    return version


@transaction.atomic
def submit_proposal_version(version, *, user, request=None):
    locked = (
        ProposalVersion.objects.select_for_update()
        .select_related("proposal__tenant")
        .get(pk=version.pk)
    )
    proposal = locked.proposal
    _require_writer(user)
    _require_same_tenant(user, proposal.tenant_id)
    if locked.status != ProposalVersion.Status.DRAFT:
        _raise("status", "فقط نسخه پیش‌نویس قابل ارسال برای تصمیم‌گیری است.")
    if proposal.status in (Proposal.Status.ACCEPTED, Proposal.Status.CANCELLED):
        _raise("proposal_status", "پیشنهاد پذیرفته‌شده یا لغوشده قابل ارسال مجدد نیست.")

    old_version_status = locked.status
    old_proposal_status = proposal.status
    now = timezone.now()
    locked.status = ProposalVersion.Status.SUBMITTED
    locked.submitted_at = now
    locked.submitted_by = user
    locked.save(update_fields=[
        "status", "submitted_at", "submitted_by", "updated_at",
    ])
    proposal.status = Proposal.Status.SUBMITTED
    proposal.current_version = locked
    proposal.save(update_fields=["status", "current_version", "updated_at"])

    _audit(
        request, user, "update", "ProposalVersion",
        object_id=locked.id,
        object_code=f"PROP-{proposal.id}-v{locked.version_no}",
        changes={
            "status": [old_version_status, locked.status],
            "proposal_status": [old_proposal_status, proposal.status],
            "submitted_by": getattr(user, "id", None),
        },
        tenant=proposal.tenant,
    )
    return locked


@transaction.atomic
def decide_proposal_version(version, *, user, decision, note="", request=None):
    locked = (
        ProposalVersion.objects.select_for_update()
        .select_related("proposal__tenant")
        .get(pk=version.pk)
    )
    proposal = locked.proposal
    _require_writer(user)
    _require_same_tenant(user, proposal.tenant_id)

    decision = (decision or "").strip().lower()
    if decision not in (Approval.Decision.APPROVED, Approval.Decision.REJECTED):
        _raise("decision", "تصمیم باید approved یا rejected باشد.")
    if locked.status != ProposalVersion.Status.SUBMITTED:
        _raise("status", "فقط نسخه ارسال‌شده قابل تأیید یا رد است.")
    if proposal.created_by_id == getattr(user, "id", None):
        _raise("self_approval", "تصمیم‌گیرنده نمی‌تواند سازنده پیشنهاد باشد.")

    note = (note or "").strip()
    now = timezone.now()
    old_version_status = locked.status
    old_proposal_status = proposal.status
    new_version_status = (
        ProposalVersion.Status.ACCEPTED
        if decision == Approval.Decision.APPROVED
        else ProposalVersion.Status.REJECTED
    )
    locked.status = new_version_status
    locked.decided_at = now
    locked.decided_by = user
    locked.decision_note = note
    locked.save(update_fields=[
        "status", "decided_at", "decided_by", "decision_note", "updated_at",
    ])

    approval = Approval.objects.create(
        proposal_version=locked,
        decision=decision,
        decided_by=user,
        decided_at=now,
        note=note,
    )

    if decision == Approval.Decision.APPROVED:
        proposal.status = Proposal.Status.ACCEPTED
        proposal.accepted_at = now
        proposal.accepted_by = user
    else:
        proposal.status = Proposal.Status.REJECTED
        proposal.accepted_at = None
        proposal.accepted_by = None
    proposal.current_version = locked
    proposal.save(update_fields=[
        "status", "accepted_at", "accepted_by", "current_version", "updated_at",
    ])

    _audit(
        request, user, "update", "ProposalVersion",
        object_id=locked.id,
        object_code=f"PROP-{proposal.id}-v{locked.version_no}",
        changes={
            "status": [old_version_status, locked.status],
            "proposal_status": [old_proposal_status, proposal.status],
            "decision": decision,
            "approval": approval.id,
            "note": note,
        },
        tenant=proposal.tenant,
    )
    return locked


@transaction.atomic
def create_contract(
    proposal, *, user, total_amount=None, currency=None, effective_from=None,
    effective_to=None, notes="", request=None,
):
    locked = (
        Proposal.objects.select_for_update()
        .select_related("tenant")
        .get(pk=proposal.pk)
    )
    _require_writer(user)
    _require_same_tenant(user, locked.tenant_id)

    accepted_version = (
        locked.versions.filter(status=ProposalVersion.Status.ACCEPTED)
        .order_by("-version_no")
        .first()
    )
    if accepted_version is None:
        _raise(
            "proposal",
            "برای ایجاد قرارداد، پیشنهاد باید حداقل یک نسخه پذیرفته‌شده داشته باشد.",
        )
    if Contract.objects.filter(proposal=locked).exists():
        _raise("proposal", "برای این پیشنهاد قبلاً قرارداد ثبت شده است.")

    if total_amount in (None, ""):
        amount = accepted_version.total_amount
    else:
        amount = _non_negative(total_amount, "total_amount")
    cur = _validate_currency(currency or accepted_version.currency or "IRT")
    if effective_from and effective_to and effective_to < effective_from:
        _raise("effective_to", "تاریخ پایان اعتبار نباید پیش از تاریخ شروع باشد.")

    number = generate_contract_number(locked.tenant)
    contract = Contract.objects.create(
        tenant=locked.tenant,
        proposal=locked,
        contract_number=number,
        status=Contract.Status.DRAFT,
        total_amount=amount,
        currency=cur,
        effective_from=effective_from,
        effective_to=effective_to,
        notes=(notes or "").strip(),
        created_by=user,
    )
    _audit(
        request, user, "create", "Contract",
        object_id=contract.id,
        object_code=contract.contract_number,
        changes={
            "proposal": locked.id,
            "accepted_version": accepted_version.version_no,
            "status": contract.status,
            "total_amount": str(contract.total_amount),
            "currency": contract.currency,
        },
        tenant=locked.tenant,
    )
    return contract


@transaction.atomic
def transition_contract(contract, *, user, to_status, note="", request=None):
    locked = (
        Contract.objects.select_for_update()
        .select_related("tenant")
        .get(pk=contract.pk)
    )
    _require_writer(user)
    _require_same_tenant(user, locked.tenant_id)
    to_status = (to_status or "").strip().lower()
    valid_statuses = {choice[0] for choice in Contract.Status.choices}
    if to_status not in valid_statuses:
        _raise("status", "وضعیت مقصد قرارداد نامعتبر است.")
    allowed = CONTRACT_TRANSITIONS.get(locked.status, set())
    if to_status not in allowed:
        _raise(
            "status",
            f"تغییر وضعیت قرارداد از «{locked.get_status_display()}» به وضعیت انتخاب‌شده مجاز نیست.",
        )

    old_status = locked.status
    locked.status = to_status
    update_fields = ["status", "updated_at"]
    if to_status == Contract.Status.SIGNED and locked.signed_at is None:
        locked.signed_at = timezone.now()
        update_fields.append("signed_at")
    locked.save(update_fields=update_fields)

    _audit(
        request, user, "update", "Contract",
        object_id=locked.id,
        object_code=locked.contract_number,
        changes={
            "status": [old_status, locked.status],
            "note": (note or "").strip(),
            "signed_at": locked.signed_at.isoformat() if locked.signed_at else None,
        },
        tenant=locked.tenant,
    )
    return locked


def _lock_editable_contract(contract, user):
    locked = (
        Contract.objects.select_for_update()
        .select_related("tenant")
        .get(pk=contract.pk)
    )
    _require_writer(user)
    _require_same_tenant(user, locked.tenant_id)
    if locked.status not in PACKAGE_EDITABLE_STATUSES:
        _raise(
            "contract_status",
            "افزودن یا ویرایش بسته‌ها و سایت‌های قرارداد فقط در وضعیت پیش‌نویس یا فعال مجاز است.",
        )
    return locked


def _validate_package_tenant(package, tenant_id):
    if package is None:
        return
    package_tenant_id = package.program.project.tenant_id
    if package_tenant_id != tenant_id:
        _raise("package", "بسته انتخاب‌شده باید متعلق به همان فضای کاری باشد.")


def _validate_site_tenant(site, tenant_id):
    if site is None:
        return
    if site.tenant_id != tenant_id:
        _raise("site", "سایت انتخاب‌شده باید متعلق به همان فضای کاری باشد.")


@transaction.atomic
def add_contract_package(
    contract, *, user, name="", quantity="1", unit_price="0", total=None,
    package=None, notes="", request=None,
):
    locked = _lock_editable_contract(contract, user)
    if package is not None:
        package = Package.objects.select_related("program__project").get(pk=package.pk)
        _validate_package_tenant(package, locked.tenant_id)
    resolved_name = (name or (package.name if package else "") or "").strip()
    if not resolved_name:
        _raise("name", "نام بسته قرارداد الزامی است.")
    qty = _non_negative(quantity, "quantity")
    price = _non_negative(unit_price, "unit_price")
    if total in (None, ""):
        amount = (qty * price).quantize(Decimal("0.01"))
    else:
        amount = _non_negative(total, "total")

    row = ContractPackage.objects.create(
        contract=locked,
        package=package,
        name=resolved_name[:200],
        quantity=qty,
        unit_price=price,
        total=amount,
        notes=(notes or "").strip(),
    )
    _audit(
        request, user, "create", "ContractPackage",
        object_id=row.id,
        object_code=f"{locked.contract_number}-PKG-{row.id}",
        changes={
            "contract": locked.id,
            "package": package.id if package else None,
            "name": row.name,
            "quantity": str(row.quantity),
            "unit_price": str(row.unit_price),
            "total": str(row.total),
        },
        tenant=locked.tenant,
    )
    return row


@transaction.atomic
def update_contract_package(
    contract, *, user, package_id, name=None, quantity=None, unit_price=None,
    total=None, package=_UNSET, notes=None, request=None,
):
    locked = _lock_editable_contract(contract, user)
    row = ContractPackage.objects.filter(pk=package_id, contract=locked).first()
    if row is None:
        _raise("package", "بسته قرارداد یافت نشد.")
    old = {
        "name": row.name,
        "package": row.package_id,
        "quantity": str(row.quantity),
        "unit_price": str(row.unit_price),
        "total": str(row.total),
    }
    if package is not _UNSET:
        if package is not None:
            package = Package.objects.select_related("program__project").get(pk=package.pk)
            _validate_package_tenant(package, locked.tenant_id)
        row.package = package
        if name is None and package is not None:
            row.name = package.name[:200]
    if name is not None:
        name = (name or "").strip()
        if not name:
            _raise("name", "نام بسته قرارداد الزامی است.")
        row.name = name[:200]
    if quantity is not None:
        row.quantity = _non_negative(quantity, "quantity")
    if unit_price is not None:
        row.unit_price = _non_negative(unit_price, "unit_price")
    if total is not None:
        row.total = _non_negative(total, "total")
    elif quantity is not None or unit_price is not None:
        row.total = (row.quantity * row.unit_price).quantize(Decimal("0.01"))
    if notes is not None:
        row.notes = (notes or "").strip()
    row.save()
    _audit(
        request, user, "update", "ContractPackage",
        object_id=row.id,
        object_code=f"{locked.contract_number}-PKG-{row.id}",
        changes={
            "contract": locked.id,
            "before": old,
            "after": {
                "name": row.name,
                "package": row.package_id,
                "quantity": str(row.quantity),
                "unit_price": str(row.unit_price),
                "total": str(row.total),
            },
        },
        tenant=locked.tenant,
    )
    return row


@transaction.atomic
def remove_contract_package(contract, *, user, package_id, request=None):
    locked = _lock_editable_contract(contract, user)
    row = ContractPackage.objects.filter(pk=package_id, contract=locked).first()
    if row is None:
        _raise("package", "بسته قرارداد یافت نشد.")
    row_id = row.id
    name = row.name
    row.delete()
    _audit(
        request, user, "delete", "ContractPackage",
        object_id=row_id,
        object_code=f"{locked.contract_number}-PKG-{row_id}",
        changes={"contract": locked.id, "name": name},
        tenant=locked.tenant,
    )
    return True


@transaction.atomic
def add_contract_site(
    contract, *, user, name="", address="", capacity_kw=None, site=None,
    notes="", request=None,
):
    locked = _lock_editable_contract(contract, user)
    if site is not None:
        site = Site.objects.get(pk=site.pk)
        _validate_site_tenant(site, locked.tenant_id)
    resolved_name = (
        name or (site.name if site else "") or (site.code if site else "") or ""
    ).strip()
    if not resolved_name:
        _raise("name", "نام سایت قرارداد الزامی است.")
    resolved_address = (
        address if address not in (None, "") else (site.address if site else "")
    )
    capacity = None
    if capacity_kw not in (None, ""):
        capacity = _non_negative(capacity_kw, "capacity_kw")
    elif site is not None and site.total_capacity_kw:
        capacity = site.total_capacity_kw

    row = ContractSite.objects.create(
        contract=locked,
        site=site,
        name=resolved_name[:200],
        address=(resolved_address or "").strip(),
        capacity_kw=capacity,
        notes=(notes or "").strip(),
    )
    _audit(
        request, user, "create", "ContractSite",
        object_id=row.id,
        object_code=f"{locked.contract_number}-SITE-{row.id}",
        changes={
            "contract": locked.id,
            "site": site.id if site else None,
            "name": row.name,
            "capacity_kw": str(row.capacity_kw) if row.capacity_kw is not None else None,
        },
        tenant=locked.tenant,
    )
    return row


@transaction.atomic
def update_contract_site(
    contract, *, user, site_id, name=None, address=None, capacity_kw=_UNSET,
    site=_UNSET, notes=None, request=None,
):
    locked = _lock_editable_contract(contract, user)
    row = ContractSite.objects.filter(pk=site_id, contract=locked).first()
    if row is None:
        _raise("site", "سایت قرارداد یافت نشد.")
    old = {
        "name": row.name,
        "site": row.site_id,
        "address": row.address,
        "capacity_kw": str(row.capacity_kw) if row.capacity_kw is not None else None,
    }
    if site is not _UNSET:
        if site is not None:
            site = Site.objects.get(pk=site.pk)
            _validate_site_tenant(site, locked.tenant_id)
        row.site = site
        if name is None and site is not None:
            row.name = (site.name or site.code)[:200]
    if name is not None:
        name = (name or "").strip()
        if not name:
            _raise("name", "نام سایت قرارداد الزامی است.")
        row.name = name[:200]
    if address is not None:
        row.address = (address or "").strip()
    if capacity_kw is not _UNSET:
        row.capacity_kw = (
            None if capacity_kw in (None, "") else _non_negative(capacity_kw, "capacity_kw")
        )
    if notes is not None:
        row.notes = (notes or "").strip()
    row.save()
    _audit(
        request, user, "update", "ContractSite",
        object_id=row.id,
        object_code=f"{locked.contract_number}-SITE-{row.id}",
        changes={
            "contract": locked.id,
            "before": old,
            "after": {
                "name": row.name,
                "site": row.site_id,
                "address": row.address,
                "capacity_kw": str(row.capacity_kw) if row.capacity_kw is not None else None,
            },
        },
        tenant=locked.tenant,
    )
    return row


@transaction.atomic
def remove_contract_site(contract, *, user, site_id, request=None):
    locked = _lock_editable_contract(contract, user)
    row = ContractSite.objects.filter(pk=site_id, contract=locked).first()
    if row is None:
        _raise("site", "سایت قرارداد یافت نشد.")
    row_id = row.id
    name = row.name
    row.delete()
    _audit(
        request, user, "delete", "ContractSite",
        object_id=row_id,
        object_code=f"{locked.contract_number}-SITE-{row_id}",
        changes={"contract": locked.id, "name": name},
        tenant=locked.tenant,
    )
    return True
