"""DEV-09: Management dashboard overview API (portfolio, capacity, delivery)."""
from decimal import Decimal

from django.db.models import Count, Sum
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.commercial.models import Contract, ProposalVersion
from apps.crm.models import Lead
from apps.projects.models import DeliveryRecord, Project, Site


class ManagementDashboardPermission(BasePermission):
    """Internal tenant user with portfolio visibility; superuser allowed."""

    message = "دسترسی به داشبورد مدیریتی مجاز نیست."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return False
        if getattr(user, "is_superuser", False):
            return True
        if not getattr(user, "tenant_id", None):
            return False
        role = getattr(user, "role", None)
        if role is None or getattr(role, "code", None) == "client":
            return False
        return bool(getattr(role, "can_view_all_projects", False))


def _float(value):
    """Normalize a Decimal to a two-decimal JSON float."""
    amount = value if isinstance(value, Decimal) else Decimal(str(value or 0))
    return float(amount.quantize(Decimal("0.01")))


def _sum(qs, field):
    return qs.aggregate(total=Sum(field))["total"] or Decimal("0")


def _scope(qs, tenant_id):
    if tenant_id is None:
        return qs
    return qs.filter(tenant_id=tenant_id)


def _count_by(qs, field):
    return {
        row[field]: row["count"]
        for row in qs.values(field).annotate(count=Count("id"))
    }


def _tenant_id_for(user):
    """Return tenant id to scope by, or None for a superuser (all tenants)."""
    if getattr(user, "is_superuser", False):
        return None
    return getattr(user, "tenant_id", None)


def _tenant_scoped(qs, user):
    return _scope(qs, _tenant_id_for(user))


def _portfolio(tenant_id):
    projects = _scope(Project.objects.all(), tenant_id)
    active_projects = projects.filter(
        status__in=[Project.Status.APPROVED, Project.Status.PUBLISHED],
    ).count()

    contracts = _scope(Contract.objects.all(), tenant_id).filter(
        status__in=[Contract.Status.ACTIVE, Contract.Status.SIGNED],
    )
    proposals = ProposalVersion.objects.filter(
        status=ProposalVersion.Status.SUBMITTED,
    )
    if tenant_id is not None:
        proposals = proposals.filter(proposal__tenant_id=tenant_id)

    sites = _scope(Site.objects.all(), tenant_id)
    return {
        "active_projects": active_projects,
        "contracts_value": _float(_sum(contracts, "total_amount")),
        "pipeline_value": _float(_sum(proposals, "total_amount")),
        "total_capacity_kw": _float(_sum(sites, "total_capacity_kw")),
    }


def _capacity(tenant_id):
    sites = _scope(Site.objects.all(), tenant_id)
    total_kw = _sum(sites, "total_capacity_kw")
    rows = (
        sites.filter(program__project__isnull=False)
        .values(
            "program__project_id",
            "program__project__code",
            "program__project__name",
        )
        .annotate(kw=Sum("total_capacity_kw"))
        .order_by("-kw", "program__project__code")
    )
    return {
        "total_kw": _float(total_kw),
        "by_project": [
            {
                "code": row["program__project__code"],
                "name": row["program__project__name"],
                "kw": _float(row["kw"]),
            }
            for row in rows
        ],
    }


def _delivery(tenant_id):
    deliveries = _scope(DeliveryRecord.objects.all(), tenant_id)
    by_status = _count_by(deliveries, "status")
    return {
        "counts": [
            {
                "status": value,
                "label": label,
                "count": by_status.get(value, 0),
            }
            for value, label in DeliveryRecord.Status.choices
        ],
    }


def _funnel(user):
    leads = _tenant_scoped(Lead.objects.all(), user)
    projects = _tenant_scoped(Project.objects.all(), user)
    deliveries = _tenant_scoped(DeliveryRecord.objects.all(), user)
    handed_over = deliveries.filter(status=DeliveryRecord.Status.HANDED_OVER)
    return {
        "stages": [
            {"key": "leads", "label": "سرنخ‌ها", "count": leads.count()},
            {"key": "projects", "label": "پروژه‌ها", "count": projects.count()},
            {"key": "deliveries", "label": "تحویل‌ها", "count": deliveries.count()},
            {"key": "handed_over", "label": "تحویل‌شده", "count": handed_over.count()},
        ],
    }


def build_management_overview(user):
    """Build the tenant-scoped management overview payload."""
    tenant_id = _tenant_id_for(user)
    return {
        "portfolio": _portfolio(tenant_id),
        "capacity": _capacity(tenant_id),
        "delivery": _delivery(tenant_id),
        "funnel": _funnel(user),
    }


class ManagementOverviewView(APIView):
    """GET /api/dashboard/management/overview/ — per-tenant portfolio overview."""

    permission_classes = [IsAuthenticated, ManagementDashboardPermission]

    def get(self, request):
        return Response(build_management_overview(request.user))
