"""DEV-06 — Qualification rules, scoring, SLA and funnel helpers.

Rules live in versioned, immutable ``QualificationRuleSet`` rows. Every
assessment is stored as an immutable ``QualificationAssessment`` history row
and mirrored onto ``PublicInquiry`` cached fields for fast list/funnel queries.
"""
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
import re

from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone

from apps.crm.models import (
    PublicInquiry,
    QualificationAssessment,
    QualificationRuleSet,
)

UNSET = object()
CENT = Decimal("0.01")
CAPACITY_TOLERANCE = Decimal("0.01")

DEFAULT_RULESET_CONFIG = {
    "min_total_capacity_kw": 10,
    "max_total_capacity_kw": 10_000_000,
    "supported_provinces": [],
    "priority": {
        "weights": {
            "scale": 30,
            "financing": 15,
            "contract": 10,
            "company": 10,
            "readiness": 10,
            "installation": 10,
            "source": 15,
        },
        "scale_bands": [
            {"min_kw": 30000, "score": 100},
            {"min_kw": 5000, "score": 70},
            {"min_kw": 1000, "score": 45},
            {"min_kw": 0, "score": 20},
        ],
        "financing": {"self": 100, "loan": 70, "crowd": 50, "other": 30},
        "contract": {"turnkey": 100, "epc": 80, "epc_f": 60},
        "installation": {"ground": 100, "roof": 75, "other": 50},
        "source": {"referral": 100, "event": 80, "public_form": 60},
        "company_present": 100,
        "company_missing": 40,
        "readiness": {"detailed": 100, "aggregate": 60},
        "tiers": {"high": 70, "medium": 40},
    },
    "complexity": {
        "weights": {
            "scale": 25,
            "site_count": 25,
            "dispersion": 20,
            "installation_mix": 15,
            "financing": 10,
            "contract": 10,
        },
        "scale_bands": [
            {"min_kw": 30000, "score": 100},
            {"min_kw": 5000, "score": 65},
            {"min_kw": 1000, "score": 35},
            {"min_kw": 0, "score": 10},
        ],
        "site_count_bands": [
            {"min": 31, "score": 100},
            {"min": 16, "score": 80},
            {"min": 6, "score": 55},
            {"min": 2, "score": 30},
            {"min": 1, "score": 0},
        ],
        "dispersion_bands": [
            {"min": 32, "score": 100},
            {"min": 16, "score": 85},
            {"min": 6, "score": 55},
            {"min": 2, "score": 30},
            {"min": 1, "score": 0},
        ],
        "installation_mix": {"roof": 25, "other": 50, "ground": 60, "mixed": 80},
        "financing": {"self": 15, "loan": 45, "crowd": 75, "other": 60},
        "contract": {"turnkey": 30, "epc": 55, "epc_f": 75},
        "tiers": {"high": 60, "medium": 35},
    },
    "track": {"fast_max_complexity": 35},
    "sla_hours": {"high": 24, "medium": 72, "low": 168, "unassessed": 72},
    "auto_awaiting_info": True,
}


class QualificationError(Exception):
    """Raised when a qualification action is not allowed."""


def _to_decimal(value, default="0"):
    if value is None or value == "":
        return Decimal(str(default))
    try:
        return Decimal(str(value))
    except Exception:
        return Decimal(str(default))


def _money(value):
    return _to_decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def _money_str(value):
    return str(_money(value))


def _band(value, bands, key="min_kw"):
    """Pick score of first band whose threshold <= value; first in list wins."""
    try:
        number = Decimal(str(value))
    except Exception:
        number = Decimal("0")
    try:
        ordered = sorted(bands or [], key=lambda b: Decimal(str(b.get(key, 0))), reverse=True)
    except Exception:
        return Decimal("0")
    for band in ordered:
        try:
            threshold = Decimal(str(band.get(key, 0)))
            if number >= threshold:
                return _to_decimal(band.get("score", 0))
        except Exception:
            continue
    return Decimal("0")


def _mapping_score(mapping, key, default=0):
    if not isinstance(mapping, dict):
        return _to_decimal(default)
    return _to_decimal(mapping.get(key, default), default)


def _tier(score, tiers, default_high="70", default_medium="40"):
    tiers = tiers if isinstance(tiers, dict) else {}
    high = _to_decimal(tiers.get("high", default_high), default_high)
    medium = _to_decimal(tiers.get("medium", default_medium), default_medium)
    if score >= high:
        return "high"
    if score >= medium:
        return "medium"
    return "low"


def _weighted(components, weights):
    """Return (score Decimal, breakdown dict) using normalized weights."""
    total_weight = Decimal("0")
    raw = {}
    for name, weight in (weights or {}).items():
        w = _to_decimal(weight)
        if w <= 0:
            continue
        total_weight += w
        raw[name] = (_to_decimal(components.get(name, 0)), w)
    if total_weight <= 0:
        return Decimal("0.00"), {"components": {}, "total_weight": "0"}
    weighted_sum = sum((value * w for value, w in raw.values()), Decimal("0"))
    score = _money(weighted_sum / total_weight)
    breakdown = {}
    for name, (value, w) in raw.items():
        contribution = (value * w / total_weight).quantize(CENT, rounding=ROUND_HALF_UP)
        breakdown[name] = {
            "raw": _money_str(value),
            "weight": _money_str(w),
            "contribution": str(contribution),
        }
    return score, {
        "components": breakdown,
        "total_weight": _money_str(total_weight),
        "score": str(score),
    }


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?[0-9][0-9()\-\s]{6,18}$")


def _inquiry_provinces(inquiry, sites):
    provinces = set()
    if sites:
        for site in sites:
            if site.province and site.province.strip():
                provinces.add(site.province.strip())
        return provinces
    distribution = inquiry.province_distribution
    if isinstance(distribution, dict) and distribution:
        for key in distribution:
            if str(key).strip():
                provinces.add(str(key).strip())
        return provinces
    if inquiry.province and inquiry.province.strip():
        provinces.add(inquiry.province.strip())
    return provinces


def evaluate_inquiry(inquiry, ruleset):
    """Pure evaluation of an inquiry against a ruleset. Does not write DB."""
    config = ruleset.config if isinstance(ruleset.config, dict) else {}
    sites = list(inquiry.sites.all())
    detailed = inquiry.intake_mode == PublicInquiry.IntakeMode.DETAILED
    total_capacity = _to_decimal(inquiry.total_capacity_kw)
    provinces = _inquiry_provinces(inquiry, sites)

    # ------------------------------------------------------------------ gates
    gates = []

    def add_gate(code, label, severity, passed, message):
        gates.append({
            "code": code,
            "label": label,
            "severity": severity,
            "passed": bool(passed),
            "message": message,
        })

    add_gate(
        "consent",
        "رضایت ثبت درخواست",
        "hard",
        bool(inquiry.consent_given),
        "رضایت متقاضی ثبت شده است." if inquiry.consent_given else "رضایت متقاضی ثبت نشده است.",
    )

    min_kw = _to_decimal(config.get("min_total_capacity_kw", 10), "10")
    max_kw = _to_decimal(config.get("max_total_capacity_kw", 10_000_000), "10000000")
    add_gate(
        "min_capacity",
        "حداقل ظرفیت کل",
        "hard",
        total_capacity >= min_kw and total_capacity > 0,
        f"حداقل ظرفیت مجاز {_money_str(min_kw)} کیلووات است.",
    )
    add_gate(
        "max_capacity",
        "حداکثر ظرفیت پیش‌فرض",
        "hard",
        total_capacity <= max_kw,
        f"حداکثر ظرفیت قابل بررسی {_money_str(max_kw)} کیلووات است.",
    )

    # Capacity consistency (data integrity)
    if detailed:
        if not sites:
            consistency_ok = True
            consistency_message = "سایت تفصیلی ثبت نشده است."
        else:
            sites_total = sum(
                (site.capacity_per_unit_kw * site.unit_count for site in sites),
                Decimal("0"),
            )
            consistency_ok = (
                abs(sites_total - total_capacity) <= CAPACITY_TOLERANCE
                and all(site.unit_count >= 1 and site.capacity_per_unit_kw > 0 for site in sites)
            )
            consistency_message = (
                "مجموع ظرفیت سایت‌ها با ظرفیت کل مطابقت دارد."
                if consistency_ok
                else "مجموع ظرفیت سایت‌ها با ظرفیت کل درخواست مطابقت ندارد."
            )
    else:
        per_unit = inquiry.capacity_per_unit_kw
        units = inquiry.unit_count or 0
        expected = (per_unit or Decimal("0")) * units
        consistency_ok = (
            per_unit is not None
            and per_unit > 0
            and units >= 1
            and abs(expected - total_capacity) <= CAPACITY_TOLERANCE
        )
        consistency_message = (
            "ظرفیت کل با حاصل‌ضرب ظرفیت هر واحد در تعداد واحد مطابقت دارد."
            if consistency_ok
            else "ظرفیت کل با ظرفیت هر واحد × تعداد واحد مطابقت ندارد."
        )
    add_gate(
        "capacity_consistency",
        "سازگاری ظرفیت",
        "hard",
        consistency_ok,
        consistency_message,
    )

    supported = config.get("supported_provinces") or []
    if not isinstance(supported, list):
        supported = []
    supported_norm = {str(p).strip() for p in supported if str(p).strip()}
    if supported_norm and provinces:
        unsupported = sorted(p for p in provinces if p not in supported_norm)
        supported_ok = len(unsupported) == 0
        supported_message = (
            "همه استان‌ها در فهرست استان‌های پشتیبانی‌شده هستند."
            if supported_ok
            else "استان‌های پشتیبانی‌نشده: " + "، ".join(unsupported)
        )
    else:
        supported_ok = True
        supported_message = "محدودیت استانی فعال نیست."
    add_gate(
        "supported_province",
        "استان‌های پشتیبانی‌شده",
        "hard",
        supported_ok,
        supported_message,
    )

    # Contact completeness (missing, not hard failure)
    email = (inquiry.email or "").strip()
    phone = (inquiry.phone or "").strip()
    contact_ok = bool(EMAIL_RE.match(email)) and bool(PHONE_RE.match(phone))
    add_gate(
        "contact",
        "اطلاعات تماس معتبر",
        "missing",
        contact_ok,
        "ایمیل و شماره تماس معتبر ثبت شده است."
        if contact_ok
        else "ایمیل یا شماره تماس معتبر ثبت نشده است.",
    )

    # Location completeness (missing)
    if detailed:
        location_ok = bool(sites) and all(
            (site.province or "").strip() and (site.city or "").strip()
            for site in sites
        )
        location_message = (
            "استان و شهر همه سایت‌ها ثبت شده است."
            if location_ok
            else "استان/شهر برخی سایت‌ها یا فهرست سایت‌ها ناقص است."
        )
    else:
        location_ok = bool(provinces)
        location_message = (
            "استان یا پراکندگی استانی ثبت شده است."
            if location_ok
            else "استان یا پراکندگی استانی ثبت نشده است."
        )
    add_gate(
        "location",
        "موقعیت جغرافیایی",
        "missing",
        location_ok,
        location_message,
    )

    if detailed:
        add_gate(
            "detailed_sites",
            "سایت‌های ورودی تفصیلی",
            "missing",
            bool(sites),
            "حداقل یک سایت ثبت شده است." if sites else "برای ورودی تفصیلی حداقل یک سایت لازم است.",
        )

    hard_failed = [g for g in gates if g["severity"] == "hard" and not g["passed"]]
    missing_failed = [g for g in gates if g["severity"] == "missing" and not g["passed"]]
    if hard_failed:
        eligibility_status = QualificationAssessment.EligibilityStatus.INELIGIBLE
    elif missing_failed:
        eligibility_status = QualificationAssessment.EligibilityStatus.NEEDS_INFORMATION
    else:
        eligibility_status = QualificationAssessment.EligibilityStatus.ELIGIBLE
    eligible = eligibility_status == QualificationAssessment.EligibilityStatus.ELIGIBLE
    missing_fields = [g["code"] for g in missing_failed]

    # --------------------------------------------------------------- priority
    priority_cfg = config.get("priority") if isinstance(config.get("priority"), dict) else {}
    priority_components = {
        "scale": _band(total_capacity, priority_cfg.get("scale_bands"), key="min_kw"),
        "financing": _mapping_score(priority_cfg.get("financing"), inquiry.financing_type),
        "contract": _mapping_score(priority_cfg.get("contract"), inquiry.contract_type),
        "company": _to_decimal(
            priority_cfg.get("company_present", 100)
            if (inquiry.company or "").strip()
            else priority_cfg.get("company_missing", 40)
        ),
        "readiness": _mapping_score(priority_cfg.get("readiness"), inquiry.intake_mode, 60),
        "installation": _mapping_score(priority_cfg.get("installation"), inquiry.installation_type),
        "source": _mapping_score(priority_cfg.get("source"), inquiry.source, 60),
    }
    priority_score, priority_breakdown = _weighted(
        priority_components, priority_cfg.get("weights") or {}
    )
    priority_tier = _tier(
        priority_score, priority_cfg.get("tiers"), default_high="70", default_medium="40"
    )
    priority_breakdown["tier"] = priority_tier
    priority_breakdown["inputs"] = {
        "total_capacity_kw": _money_str(total_capacity),
        "company_present": bool((inquiry.company or "").strip()),
        "intake_mode": inquiry.intake_mode,
        "installation_type": inquiry.installation_type,
        "contract_type": inquiry.contract_type,
        "financing_type": inquiry.financing_type,
        "source": inquiry.source,
    }

    # ------------------------------------------------------------- complexity
    complexity_cfg = config.get("complexity") if isinstance(config.get("complexity"), dict) else {}
    if detailed and sites:
        site_count = len(sites)
    else:
        site_count = max(int(inquiry.site_count or 0), 1)
    dispersion_count = len(provinces)

    if detailed and sites:
        site_types = {
            (site.installation_type or inquiry.installation_type or "")
            for site in sites
        }
        site_types.discard("")
        if len(site_types) > 1:
            installation_mix_key = "mixed"
        elif len(site_types) == 1:
            installation_mix_key = next(iter(site_types))
        else:
            installation_mix_key = inquiry.installation_type or "other"
    else:
        site_types = {inquiry.installation_type} if inquiry.installation_type else set()
        installation_mix_key = inquiry.installation_type or "other"

    complexity_components = {
        "scale": _band(total_capacity, complexity_cfg.get("scale_bands"), key="min_kw"),
        "site_count": _band(site_count, complexity_cfg.get("site_count_bands"), key="min"),
        "dispersion": _band(
            dispersion_count, complexity_cfg.get("dispersion_bands"), key="min"
        ),
        "installation_mix": _mapping_score(
            complexity_cfg.get("installation_mix"), installation_mix_key, 50
        ),
        "financing": _mapping_score(complexity_cfg.get("financing"), inquiry.financing_type),
        "contract": _mapping_score(complexity_cfg.get("contract"), inquiry.contract_type),
    }
    complexity_score, complexity_breakdown = _weighted(
        complexity_components, complexity_cfg.get("weights") or {}
    )
    complexity_tier = _tier(
        complexity_score, complexity_cfg.get("tiers"), default_high="60", default_medium="35"
    )
    per_site = []
    if detailed and sites:
        for site in sites:
            site_capacity = site.capacity_per_unit_kw * site.unit_count
            site_install = site.installation_type or inquiry.installation_type or "other"
            per_site.append({
                "site_id": site.id,
                "label": site.name or f"سایت {site.id}",
                "province": site.province,
                "capacity_kw": _money_str(site_capacity),
                "unit_count": site.unit_count,
                "installation_type": site_install,
                "scale_score": _money_str(
                    _band(site_capacity, complexity_cfg.get("scale_bands"), key="min_kw")
                ),
                "installation_score": _money_str(
                    _mapping_score(complexity_cfg.get("installation_mix"), site_install, 50)
                ),
            })
    complexity_breakdown["tier"] = complexity_tier
    complexity_breakdown["inputs"] = {
        "total_capacity_kw": _money_str(total_capacity),
        "site_count": site_count,
        "province_count": dispersion_count,
        "installation_mix": installation_mix_key,
        "intake_mode": inquiry.intake_mode,
    }
    complexity_breakdown["per_site"] = per_site

    # ------------------------------------------------------------------ track
    if eligible:
        track_cfg = config.get("track") if isinstance(config.get("track"), dict) else {}
        fast_max = _to_decimal(track_cfg.get("fast_max_complexity", 35), "35")
        track_auto = (
            "fast" if complexity_tier == "low" and complexity_score <= fast_max else "detailed"
        )
        track = track_auto
        track_reason = "auto"
    else:
        track_auto = ""
        track = ""
        track_reason = eligibility_status

    return {
        "eligibility_status": eligibility_status,
        "eligible": eligible,
        "gates": gates,
        "missing_fields": missing_fields,
        "priority_score": priority_score,
        "priority_tier": priority_tier,
        "priority_breakdown": priority_breakdown,
        "complexity_score": complexity_score,
        "complexity_tier": complexity_tier,
        "complexity_breakdown": complexity_breakdown,
        "track_auto": track_auto,
        "track": track,
        "track_reason": track_reason,
        "requires_human_review": track == "detailed",
    }


def validate_config(config):
    """Validate a ruleset config dict; raises ValueError on bad shape."""
    if not isinstance(config, dict):
        raise ValueError("پیکربندی قواعد باید یک شیء JSON باشد.")
    for key in (
        "min_total_capacity_kw", "max_total_capacity_kw", "priority",
        "complexity", "track", "sla_hours",
    ):
        if key not in config:
            raise ValueError(f"کلید «{key}» در پیکربندی الزامی است.")
    min_kw = _to_decimal(config.get("min_total_capacity_kw"), "-1")
    max_kw = _to_decimal(config.get("max_total_capacity_kw"), "-1")
    if min_kw <= 0 or max_kw < min_kw:
        raise ValueError("محدوده ظرفیت (حداقل/حداکثر) معتبر نیست.")
    if "supported_provinces" in config and not isinstance(config["supported_provinces"], list):
        raise ValueError("فهرست استان‌های پشتیبانی‌شده باید آرایه باشد.")
    for section in ("priority", "complexity"):
        block = config.get(section)
        if not isinstance(block, dict):
            raise ValueError(f"بخش «{section}» باید شیء باشد.")
        weights = block.get("weights")
        if not isinstance(weights, dict) or not weights:
            raise ValueError(f"وزن‌های بخش «{section}» الزامی است.")
        for name, weight in weights.items():
            if not isinstance(name, str) or _to_decimal(weight, "-1") <= 0:
                raise ValueError(f"وزن «{name}» در بخش «{section}» باید عددی مثبت باشد.")
        tiers = block.get("tiers")
        if not isinstance(tiers, dict):
            raise ValueError(f"آستانه‌های سطح در بخش «{section}» الزامی است.")
        high = _to_decimal(tiers.get("high"), "-1")
        medium = _to_decimal(tiers.get("medium"), "-1")
        if high < 0 or medium < 0 or high < medium:
            raise ValueError(f"آستانه‌های سطح در بخش «{section}» معتبر نیست.")
    track = config.get("track")
    if not isinstance(track, dict) or _to_decimal(track.get("fast_max_complexity"), "-1") < 0:
        raise ValueError("آستانه مسیر سریع معتبر نیست.")
    sla = config.get("sla_hours")
    if not isinstance(sla, dict):
        raise ValueError("پیکربندی SLA الزامی است.")
    for tier in ("high", "medium", "low"):
        if _to_decimal(sla.get(tier), "-1") <= 0:
            raise ValueError(f"ساعت‌های SLA سطح «{tier}» باید عددی مثبت باشد.")
    return True


def get_active_ruleset():
    ruleset = QualificationRuleSet.objects.filter(is_active=True).order_by("-version").first()
    if ruleset is not None:
        return ruleset
    return create_ruleset_version(DEFAULT_RULESET_CONFIG, actor=None, name="Default v1")


@transaction.atomic
def create_ruleset_version(config, actor=None, name=""):
    validate_config(config)
    QualificationRuleSet.objects.filter(is_active=True).update(is_active=False)
    last_version = (
        QualificationRuleSet.objects.order_by("-version")
        .values_list("version", flat=True)
        .first()
        or 0
    )
    return QualificationRuleSet.objects.create(
        version=last_version + 1,
        name=(name or "").strip() or f"v{last_version + 1}",
        config=config,
        is_active=True,
        created_by=actor if getattr(actor, "is_authenticated", False) else None,
    )


def compute_sla_due(start, tier, config):
    sla = config.get("sla_hours") if isinstance(config, dict) else {}
    sla = sla if isinstance(sla, dict) else {}
    hours = _to_decimal(sla.get(tier or "unassessed", sla.get("medium", 72)), "72")
    if hours <= 0:
        hours = Decimal("72")
    return start + timedelta(hours=float(hours))


SLA_CLOSED_STATUSES = (
    PublicInquiry.Status.CONVERTED,
    PublicInquiry.Status.REJECTED,
    PublicInquiry.Status.SPAM,
    PublicInquiry.Status.AWAITING_INFO,
)


def overdue_q(now=None):
    now = now or timezone.now()
    return Q(
        sla_due_at__isnull=False,
        sla_due_at__lt=now,
        assigned_to__isnull=False,
    ) & ~Q(status__in=SLA_CLOSED_STATUSES)


def is_overdue(inquiry, now=None):
    now = now or timezone.now()
    return bool(
        inquiry.assigned_to_id is not None
        and inquiry.sla_due_at is not None
        and inquiry.sla_due_at < now
        and inquiry.status not in SLA_CLOSED_STATUSES
    )


def sla_state(inquiry, now=None):
    """Derived SLA state for list/detail serializers and UI badges."""
    if inquiry.assigned_to_id is None or inquiry.sla_due_at is None:
        return "not_started"
    if inquiry.status in SLA_CLOSED_STATUSES:
        return "closed"
    now = now or timezone.now()
    if inquiry.sla_due_at < now:
        return "overdue"
    if inquiry.sla_due_at <= now + timedelta(hours=24):
        return "due_soon"
    return "on_track"


@transaction.atomic
def assess_inquiry(
    inquiry,
    actor=None,
    *,
    notes="",
    track_override=None,
    assign_to=UNSET,
    request=None,
    ruleset=None,
):
    """Run a new assessment, append history, update cache/SLA/status + audit."""
    from core.audit import log_audit

    locked = (
        PublicInquiry.objects.select_for_update()
        .select_related("tenant", "assigned_to")
        .get(pk=inquiry.pk)
    )
    blocked = (
        PublicInquiry.Status.CONVERTED,
        PublicInquiry.Status.REJECTED,
        PublicInquiry.Status.SPAM,
    )
    if locked.converted_lead_id or locked.status in blocked:
        raise QualificationError("درخواست‌های تبدیل‌شده، ردشده یا اسپم قابل ارزیابی نیستند.")

    if ruleset is None:
        ruleset = get_active_ruleset()
    result = evaluate_inquiry(locked, ruleset)

    if track_override == "":
        track_override = None
    if track_override is not None:
        if track_override not in ("fast", "detailed"):
            raise QualificationError("مسیر دستی فقط می‌تواند fast یا detailed باشد.")
        if result["eligibility_status"] != QualificationAssessment.EligibilityStatus.ELIGIBLE:
            raise QualificationError("اعمال مسیر دستی فقط برای درخواست واجد شرایط مجاز است.")

    if assign_to is not UNSET and assign_to is not None:
        if assign_to.tenant_id != locked.tenant_id or not assign_to.is_active:
            raise QualificationError("کاربر مسئول باید فعال و متعلق به همان فضای کاری باشد.")

    now = timezone.now()
    prev_status = locked.status
    prev_assigned_id = locked.assigned_to_id

    final_track = track_override or result["track_auto"]
    final_reason = "manual_override" if track_override else result["track_reason"]
    requires_review = final_track == "detailed"

    assessment = QualificationAssessment.objects.create(
        inquiry=locked,
        ruleset=ruleset,
        ruleset_version=ruleset.version,
        eligibility_status=result["eligibility_status"],
        eligible=result["eligible"],
        gates=result["gates"],
        missing_fields=result["missing_fields"],
        priority_score=result["priority_score"],
        priority_tier=result["priority_tier"],
        priority_breakdown=result["priority_breakdown"],
        complexity_score=result["complexity_score"],
        complexity_tier=result["complexity_tier"],
        complexity_breakdown=result["complexity_breakdown"],
        track=final_track,
        track_auto=result["track_auto"],
        track_reason=final_reason,
        requires_human_review=requires_review,
        notes=(notes or "").strip(),
        assessed_by=actor if getattr(actor, "is_authenticated", False) else None,
    )

    locked.qualification_status = result["eligibility_status"]
    locked.priority_score = result["priority_score"]
    locked.priority_tier = result["priority_tier"]
    locked.complexity_score = result["complexity_score"]
    locked.complexity_tier = result["complexity_tier"]
    locked.track = final_track
    locked.ruleset_version = ruleset.version
    locked.assessed_at = now
    locked.assessed_by = actor if getattr(actor, "is_authenticated", False) else None

    if result["eligibility_status"] == QualificationAssessment.EligibilityStatus.NEEDS_INFORMATION:
        if prev_status in (PublicInquiry.Status.NEW, PublicInquiry.Status.TRIAGED):
            locked.status = PublicInquiry.Status.AWAITING_INFO
    else:
        if prev_status in (PublicInquiry.Status.NEW, PublicInquiry.Status.AWAITING_INFO):
            locked.status = PublicInquiry.Status.TRIAGED

    if assign_to is not UNSET:
        if assign_to is None:
            locked.assigned_to = None
        elif assign_to.pk != locked.assigned_to_id:
            locked.assigned_to = assign_to

    if locked.status == PublicInquiry.Status.AWAITING_INFO:
        if not locked.awaiting_info_at:
            locked.awaiting_info_at = now
    else:
        locked.awaiting_info_at = None

    left_awaiting = (
        prev_status == PublicInquiry.Status.AWAITING_INFO
        and locked.status != PublicInquiry.Status.AWAITING_INFO
    )
    assigned_changed = prev_assigned_id != locked.assigned_to_id
    if locked.assigned_to_id is None:
        locked.assigned_at = None
        locked.sla_due_at = None
    elif assigned_changed or locked.assigned_at is None or left_awaiting:
        locked.assigned_at = now
        locked.sla_due_at = compute_sla_due(now, locked.priority_tier, ruleset.config)
    else:
        locked.sla_due_at = compute_sla_due(
            locked.assigned_at, locked.priority_tier, ruleset.config
        )

    locked.save(
        update_fields=[
            "qualification_status", "priority_score", "priority_tier",
            "complexity_score", "complexity_tier", "track", "ruleset_version",
            "assessed_at", "assessed_by", "status", "assigned_to",
            "awaiting_info_at", "assigned_at", "sla_due_at", "updated_at",
        ]
    )

    log_audit(
        request=request,
        action="create",
        model_name="QualificationAssessment",
        object_id=assessment.id,
        object_code=locked.reference,
        classification="confidential",
        tenant=locked.tenant,
        changes={
            "inquiry_id": locked.id,
            "ruleset_version": ruleset.version,
            "eligibility_status": assessment.eligibility_status,
            "priority_score": str(assessment.priority_score),
            "priority_tier": assessment.priority_tier,
            "complexity_score": str(assessment.complexity_score),
            "complexity_tier": assessment.complexity_tier,
            "track": assessment.track,
            "track_reason": assessment.track_reason,
            "missing_fields": assessment.missing_fields,
        },
    )
    log_audit(
        request=request,
        action="update",
        model_name="PublicInquiry",
        object_id=locked.id,
        object_code=locked.reference,
        classification="confidential",
        tenant=locked.tenant,
        changes={
            "qualification_status": locked.qualification_status,
            "priority_tier": locked.priority_tier,
            "complexity_tier": locked.complexity_tier,
            "track": locked.track,
            "ruleset_version": locked.ruleset_version,
            "status": locked.status,
            "assigned_to": locked.assigned_to_id,
            "assigned_at": locked.assigned_at.isoformat() if locked.assigned_at else None,
            "sla_due_at": locked.sla_due_at.isoformat() if locked.sla_due_at else None,
            "awaiting_info_at": (
                locked.awaiting_info_at.isoformat() if locked.awaiting_info_at else None
            ),
        },
    )
    return assessment, locked, prev_status != locked.status


def sync_inquiry_after_update(inquiry, previous_assigned_id, previous_status):
    """Side effects of PATCH update: awaiting_info_at, assigned_at, sla_due_at."""
    now = timezone.now()
    changed = []
    if inquiry.status == PublicInquiry.Status.AWAITING_INFO:
        if not inquiry.awaiting_info_at:
            inquiry.awaiting_info_at = now
            changed.append("awaiting_info_at")
    elif inquiry.awaiting_info_at is not None:
        inquiry.awaiting_info_at = None
        changed.append("awaiting_info_at")

    left_awaiting = (
        previous_status == PublicInquiry.Status.AWAITING_INFO
        and inquiry.status != PublicInquiry.Status.AWAITING_INFO
    )
    assigned_changed = previous_assigned_id != inquiry.assigned_to_id
    if inquiry.assigned_to_id is None:
        if inquiry.assigned_at is not None or inquiry.sla_due_at is not None:
            inquiry.assigned_at = None
            inquiry.sla_due_at = None
            changed.extend(["assigned_at", "sla_due_at"])
    elif assigned_changed or inquiry.assigned_at is None or left_awaiting:
        ruleset = get_active_ruleset()
        inquiry.assigned_at = now
        inquiry.sla_due_at = compute_sla_due(now, inquiry.priority_tier, ruleset.config)
        changed.extend(["assigned_at", "sla_due_at"])
    if changed:
        changed.append("updated_at")
        inquiry.save(update_fields=changed)
    return changed


@transaction.atomic
def request_inquiry_info(inquiry, actor=None, *, note, fields=None, request=None):
    from core.audit import log_audit

    locked = PublicInquiry.objects.select_for_update().get(pk=inquiry.pk)
    blocked = (
        PublicInquiry.Status.CONVERTED,
        PublicInquiry.Status.REJECTED,
        PublicInquiry.Status.SPAM,
    )
    if locked.converted_lead_id or locked.status in blocked:
        raise QualificationError("برای درخواست تبدیل‌شده، ردشده یا اسپم امکان درخواست اطلاعات نیست.")
    note = (note or "").strip()
    if not note:
        raise QualificationError("متن درخواست اطلاعات الزامی است.")
    cleaned_fields = []
    for item in fields or []:
        if isinstance(item, str) and item.strip():
            cleaned_fields.append(item.strip())
    now = timezone.now()
    locked.status = PublicInquiry.Status.AWAITING_INFO
    if not locked.awaiting_info_at:
        locked.awaiting_info_at = now
    locked.info_request_note = note
    locked.info_requested_fields = cleaned_fields
    locked.save(
        update_fields=[
            "status", "awaiting_info_at", "info_request_note",
            "info_requested_fields", "updated_at",
        ]
    )
    log_audit(
        request=request,
        action="update",
        model_name="PublicInquiry",
        object_id=locked.id,
        object_code=locked.reference,
        classification="confidential",
        tenant=locked.tenant,
        changes={
            "status": locked.status,
            "info_request_note_changed": True,
            "info_requested_fields": cleaned_fields,
        },
    )
    return locked


def _stage_stats(queryset):
    row = queryset.aggregate(count=Count("id"), total=Sum("total_capacity_kw"))
    return {
        "count": row["count"] or 0,
        "capacity_kw": _money_str(row["total"] or 0),
    }


def _group_counts(queryset, field, keys):
    counts = {key: 0 for key in keys}
    for row in queryset.values(field).annotate(count=Count("id")):
        key = row[field] or ""
        if key in counts:
            counts[key] += row["count"]
    return counts


def compute_funnel(queryset):
    """CRM-14 funnel: cumulative requested/assessed/proposed/contracted."""
    now = timezone.now()
    requested = queryset.exclude(
        status__in=[PublicInquiry.Status.REJECTED, PublicInquiry.Status.SPAM]
    )
    assessed = requested.filter(qualification_status="eligible")
    proposed = requested.filter(converted_lead__isnull=False).exclude(
        converted_lead__status="lost"
    )
    contracted = proposed.exclude(converted_lead__contract_number="")

    status_keys = [choice[0] for choice in PublicInquiry.Status.choices]
    qual_keys = ["unassessed", "eligible", "ineligible", "needs_information"]
    tier_keys = ["high", "medium", "low"]
    track_keys = ["fast", "detailed"]

    return {
        "stages": {
            "requested": _stage_stats(requested),
            "assessed": _stage_stats(assessed),
            "proposed": _stage_stats(proposed),
            "contracted": _stage_stats(contracted),
        },
        "by_status": _group_counts(queryset, "status", status_keys),
        "by_qualification_status": _group_counts(
            queryset, "qualification_status", qual_keys
        ),
        "by_priority_tier": _group_counts(queryset, "priority_tier", tier_keys),
        "by_complexity_tier": _group_counts(queryset, "complexity_tier", tier_keys),
        "by_track": _group_counts(queryset, "track", track_keys),
        "overdue_count": queryset.filter(overdue_q(now)).count(),
        "awaiting_info_count": queryset.filter(
            status=PublicInquiry.Status.AWAITING_INFO
        ).count(),
        "unassigned_count": queryset.filter(assigned_to__isnull=True)
        .exclude(
            status__in=[
                PublicInquiry.Status.CONVERTED,
                PublicInquiry.Status.REJECTED,
                PublicInquiry.Status.SPAM,
            ]
        )
        .count(),
        "total_count": queryset.count(),
    }
