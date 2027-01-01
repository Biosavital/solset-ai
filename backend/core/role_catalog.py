"""Standard role catalog for Solset-IR.

Single source of truth for the standard role list, their descriptions,
default capability flags and default dashboard view (``home_view``).

Used by:
- tenant-creation signal (new tenants)
- ``seed_roles`` management command
- data migration ``0010_standard_roles``
- tests

Rules (docs/STANDARDS_PERMISSIONS.md):
- ``Role.code``       -> organisational identity (workflow roles)
- ``Role.home_view``  -> default dashboard layout (presentation)
- ``can_*`` flags     -> data access (capabilities)
"""

PERMISSION_FIELDS = (
    "can_view_all_projects",
    "can_create_project",
    "can_edit_project",
    "can_delete_project",
    "can_communicate_with_client",
    "can_invite_client",
    "can_manage_users",
    "can_manage_roles",
    "can_view_audit_log",
    "can_view_all_money",
    "can_manage_commercial",
)

HOME_VIEW_CHOICES = [
    ("executive", "نمای مدیریت"),
    ("technical", "حاکمیت فنی"),
    ("development", "توسعه و مجوزها"),
    ("portfolio", "پورتفوی طرح‌ها"),
    ("governance", "حاکمیت پروژه"),
    ("planning", "برنامه‌ریزی و کنترل"),
    ("delivery", "فرماندهی پروژه"),
    ("site", "نمای کارگاه"),
    ("design", "میز طراحی"),
    ("procurement", "قیف تدارکات"),
    ("quality", "میز کیفیت"),
    ("hse", "میز HSE"),
    ("finance", "مالی"),
    ("crm", "CRM"),
    ("general", "کارهای من"),
    ("portal", "پورتال کارفرما"),
]

HOME_VIEW_KEYS = {key for key, _ in HOME_VIEW_CHOICES}

# Capability presets -------------------------------------------------------
FULL = set(PERMISSION_FIELDS)
LEAD = {
    "can_view_all_projects", "can_create_project", "can_edit_project",
    "can_communicate_with_client", "can_invite_client",
}
GOV = {
    "can_view_all_projects", "can_create_project", "can_edit_project",
    "can_view_audit_log",
}
EDIT = {"can_view_all_projects", "can_create_project", "can_edit_project"}
COMMERCIAL = EDIT | {"can_manage_commercial"}
MONEY = {"can_view_all_projects", "can_view_all_money"}
BASE = {"can_view_all_projects"}
PORTAL = {"can_view_all_projects"}


def _role(code, name, name_en, description, home_view, order, flags,
          *, portal_only=False):
    return {
        "code": code,
        "name": name,
        "name_en": name_en,
        "description": description,
        "home_view": home_view,
        "order": order,
        "flags": set(flags),
        "is_system": True,
        "portal_only": portal_only,
    }


STANDARD_ROLES = [
    _role(
        "ceo", "مدیرعامل", "CEO",
        "راهبری کل سازمان؛ دید کامل کسب‌وکار، مالی، تیم و حاکمیت",
        "executive", 1, FULL,
    ),
    _role(
        "CTO", "مدیر فناوری", "CTO",
        "رهبری فنی و مهندسی؛ تأییدهای فنی، مدارک و سلامت سیستم",
        "technical", 2, FULL,
    ),
    _role(
        "EM", "مدیر انرژی", "Energy Manager",
        "توسعه کسب‌وکار انرژی؛ مجوزها، اتصال به شبکه و ارتباط با کارفرما",
        "development", 3, LEAD,
    ),
    _role(
        "project_director", "مدیر طرح", "Project Director",
        "مدیریت پورتفوی طرح‌ها؛ پیشرفت، تأخیرها و تأییدهای مرحله‌ای",
        "portfolio", 4, LEAD,
    ),
    _role(
        "pmo", "مدیر PMO", "PMO Manager",
        "حاکمیت پروژه‌ها؛ تأیید نهایی، stage-gate و انطباق گزارش‌ها",
        "governance", 5, GOV,
    ),
    _role(
        "planner", "برنامه‌ریز", "Planner",
        "برنامه‌ریزی و کنترل پروژه؛ WBS، پیشرفت وزنی و گزارش‌های ماهانه",
        "planning", 6, EDIT,
    ),
    _role(
        "project_manager", "مدیر پروژه", "Project Manager",
        "اجرای روزمره پروژه؛ مایلستون‌ها، تیکت‌ها، جلسات و هماهنگی کارفرما",
        "delivery", 7, LEAD,
    ),
    _role(
        "site_supervisor", "سرپرست کارگاه", "Site Supervisor",
        "نظارت میدانی بر اجرا؛ پیشرفت کارگاهی و موارد میدانی",
        "site", 8, BASE,
    ),
    _role(
        "design_engineer", "مهندس طراح", "Design Engineer",
        "تهیه و بازبینی مدارک مهندسی در تخصص خود",
        "design", 9, BASE,
    ),
    _role(
        "procurement", "کارشناس تدارکات", "Procurement Officer",
        "تأمین اقلام کلیدی؛ از صدور سفارش تا تحویل",
        "procurement", 10, BASE,
    ),
    _role(
        "qc", "کنترل کیفیت", "Quality Control",
        "بازبینی کیفیت مدارک و تحویل‌شدنی‌ها",
        "quality", 11, BASE,
    ),
    _role(
        "hse", "افسر HSE", "HSE Officer",
        "ایمنی، بهداشت و محیط زیست؛ پیگیری موارد ایمنی",
        "hse", 12, BASE,
    ),
    _role(
        "accountant", "حسابدار", "Accountant",
        "پرداخت‌ها، نرخ ارز و اطلاعات مالی",
        "finance", 13, MONEY,
    ),
    _role(
        "sales", "کارشناس فروش", "Sales",
        "مدیریت سرنخ‌ها و فرصت‌های فروش تا تبدیل به پروژه",
        "crm", 14, COMMERCIAL,
    ),
    _role(
        "other", "سایر", "Other",
        "دسترسی عمومی محدود؛ نمای «کارهای من»",
        "general", 98, BASE,
    ),
    _role(
        "client", "کارفرما", "Client",
        "پورتال کارفرما؛ مشاهده پیشرفت، مدارک، تیکت‌ها و جلسات",
        "portal", 99, PORTAL, portal_only=True,
    ),
]

# Legacy role codes that must be merged into a canonical role.
ROLE_ALIASES = {
    "PCU": "planner",
}

_BY_CODE = {r["code"]: r for r in STANDARD_ROLES}


def get_role(code):
    """Return catalog entry for a role code (or None for custom codes)."""
    return _BY_CODE.get(code)


def home_view_for_code(code):
    role = _BY_CODE.get(code)
    return role["home_view"] if role else "general"


def role_model_defaults(role):
    """Return model field values for a catalog entry (without code/tenant)."""
    flags = role["flags"]
    data = {
        "name": role["name"],
        "description": role["description"],
        "home_view": role["home_view"],
        "is_system": role["is_system"],
        "order": role["order"],
    }
    for flag in PERMISSION_FIELDS:
        data[flag] = flag in flags
    return data


# Backwards-compatible export used by signals / seed_roles / older tests.
# Excludes portal-only `client` (never seeded to internal tenants).
DEFAULT_ROLES = [
    {"code": role["code"], **role_model_defaults(role)}
    for role in STANDARD_ROLES
    if not role["portal_only"]
]


def ensure_standard_roles(tenant, *, role_model=None, user_model=None):
    """Create/update the standard roles for ``tenant``.

    - internal standard roles are ``update_or_create``d with canonical
      name/description/home_view/flags/order
    - the portal-only ``client`` role is updated only if it already exists
    - legacy alias roles (e.g. ``PCU``) are merged into their canonical
      role and their users are re-assigned

    Returns ``{code: role_instance}`` for the canonical roles.
    """
    if role_model is None:
        from core.models import Role as role_model
    if user_model is None:
        from core.models import User as user_model

    by_code = {}
    for role in STANDARD_ROLES:
        defaults = role_model_defaults(role)
        if role["portal_only"]:
            obj = role_model.objects.filter(
                tenant=tenant, code=role["code"],
            ).first()
            if obj is None:
                continue
            for key, value in defaults.items():
                setattr(obj, key, value)
            obj.save()
            by_code[role["code"]] = obj
            continue
        obj, _ = role_model.objects.update_or_create(
            tenant=tenant, code=role["code"], defaults=defaults,
        )
        by_code[role["code"]] = obj

    for alias_code, canonical_code in ROLE_ALIASES.items():
        legacy = role_model.objects.filter(
            tenant=tenant, code=alias_code,
        ).first()
        if legacy is None:
            continue
        target = by_code.get(canonical_code)
        if target is None:
            continue
        user_model.objects.filter(role_id=legacy.pk).update(role_id=target.pk)
        legacy.delete()

    return by_code
