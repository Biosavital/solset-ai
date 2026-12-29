"""Role-aware dashboard overview.

One endpoint (``GET /api/me/overview/``) returns only the sections a user is
allowed to see, tailored for the frontend role home views. This avoids a
fan-out of 6+ requests per page load (and the resulting 403 noise) while
keeping data filtering on the server.

Permission rules mirror the existing viewsets:
- projects / milestones / procurement / documents / reports: tenant scoped
- tickets / meetings: tenant scoped, client-origin hidden without
  ``can_communicate_with_client``
- payments / currency: only with ``can_view_all_money``
- leads: only with ``can_create_project`` or ``can_edit_project`` (same rule
  as CRM ``LeadViewSet``)
- audit: only with ``can_view_audit_log``
- team: only with ``can_manage_users``
"""

from datetime import date, datetime
from decimal import Decimal

from django.db.models import Count
from django.utils import timezone

from core.models import AuditLog, CurrencyRate, User
from apps.projects.models import (
    Document, MeetingRequest, Milestone, Payment, ProcurementItem,
    ProgressSnapshot, Project, Ticket,
)
from apps.crm.models import Activity, Lead
from apps.workflow.services import available_actions

ACTION_LABELS = {
    "submit": "ارسال برای تأیید",
    "approve_pm": "تأیید مدیر پروژه",
    "reject_pm": "رد مدیر پروژه",
    "approve_pmo": "تأیید PMO",
    "reject_pmo": "رد PMO",
    "publish": "انتشار",
}

ACTIVITY_LABELS = {
    "call": "تماس تلفنی",
    "note": "یادداشت",
    "meeting": "جلسه",
    "email": "ایمیل",
    "followup": "پیگیری",
}


def _s(value):
    """JSON-safe scalar (dates, decimals)."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return str(value)


def _ids(rows):
    return {r["id"]: r["n"] for r in rows}


def build_overview(user):
    role = getattr(user, "role", None)
    is_super = bool(getattr(user, "is_superuser", False))
    tenant_id = getattr(user, "tenant_id", None)

    def has(flag):
        if is_super:
            return True
        return bool(role and getattr(role, flag, False))

    if role is not None:
        home_view = role.home_view or "general"
    else:
        home_view = "executive" if is_super else "general"

    today = timezone.localdate()
    now = timezone.now()

    # ------------------------------------------------------------------ scope
    projects_qs = Project.objects.select_related("client").prefetch_related("milestones")
    if not is_super:
        projects_qs = projects_qs.filter(tenant_id=tenant_id) if tenant_id else projects_qs.none()
    projects_all = list(projects_qs.order_by("-created_at"))

    def project_scoped(model, order_by):
        qs = model.objects.select_related("project")
        if not is_super:
            qs = qs.filter(project__tenant_id=tenant_id) if tenant_id else qs.none()
        return qs.order_by(order_by)

    # ---------------------------------------------------------------- projects
    projects = []
    projects_by_status = {}
    for p in projects_all:
        projects_by_status[p.status] = projects_by_status.get(p.status, 0) + 1
        projects.append({
            "id": str(p.pk),
            "code": p.code,
            "name": p.name,
            "client_name": (p.client.company_name or p.client.full_name) if p.client_id else "",
            "status": p.status,
            "status_label": p.get_status_display(),
            "e_progress": p.e_progress,
            "p_progress": p.p_progress,
            "c_progress": p.c_progress,
            "f_progress": p.f_progress,
            "overall_progress": p.overall_progress,
            "weighted_progress": p.weighted_progress,
            "start_date": _s(p.start_date),
            "end_date": _s(p.end_date),
            "delay_cause": p.delay_cause,
            "milestones_count": len(list(p.milestones.all())),
        })

    weights = [p["weighted_progress"] for p in projects if p["weighted_progress"] is not None]
    overalls = [p["overall_progress"] for p in projects]
    stats = {
        "projects_total": len(projects),
        "projects_by_status": projects_by_status,
        "avg_overall_progress": round(sum(overalls) / len(overalls), 1) if overalls else None,
        "avg_weighted_progress": round(sum(weights) / len(weights), 1) if weights else None,
    }

    # -------------------------------------------------------------- milestones
    upcoming, overdue, wbs = [], [], []
    for p in projects_all:
        for m in p.milestones.all():
            row = {
                "id": m.pk,
                "project_code": p.code,
                "project_name": p.name,
                "name": m.name,
                "progress": m.progress,
                "weight": _s(m.weight),
                "due_date": _s(m.due_date),
                "completed_at": _s(m.completed_at),
            }
            if m.weight and float(m.weight) > 0:
                wbs.append(row)
            if m.completed_at is not None:
                continue
            if m.due_date is not None and m.due_date < today:
                overdue.append(row)
            elif m.due_date is not None:
                upcoming.append(row)
    upcoming.sort(key=lambda r: r["due_date"] or "9999")
    overdue.sort(key=lambda r: r["due_date"] or "0000")
    wbs.sort(key=lambda r: (r["project_code"], r["name"]))
    stats["milestones_upcoming"] = len(upcoming)
    stats["milestones_overdue"] = len(overdue)

    # ---------------------------------------------------------------- approvals
    approvals = []
    for p in projects_all:
        try:
            actions = available_actions(p, user)
        except Exception:
            actions = []
        if actions:
            approvals.append({
                "code": p.code,
                "name": p.name,
                "status": p.status,
                "status_label": p.get_status_display(),
                "actions": [
                    {"action": a, "label": ACTION_LABELS.get(a, a)} for a in actions
                ],
            })

    # ------------------------------------------------------------------ tickets
    ticket_qs = Ticket.objects.select_related("project").order_by("-created_at")
    if not is_super:
        if tenant_id:
            ticket_qs = ticket_qs.filter(project__tenant_id=tenant_id)
        else:
            ticket_qs = ticket_qs.none()
        if not has("can_communicate_with_client"):
            ticket_qs = ticket_qs.filter(source=Ticket.Source.INTERNAL)
    ticket_counts = {s: 0 for s, _ in Ticket.Status.choices}
    for row in ticket_qs.order_by().values("status").annotate(n=Count("id")):
        ticket_counts[row["status"]] = row["n"]
    ticket_stats = {
        "tickets_by_status": ticket_counts,
        "tickets_active": ticket_counts.get("open", 0) + ticket_counts.get("in_progress", 0),
    }
    stats.update(ticket_stats)
    tickets = [{
        "id": t.pk,
        "subject": t.subject,
        "project_code": t.project.code,
        "project_name": t.project.name,
        "source": t.source,
        "source_label": t.get_source_display(),
        "status": t.status,
        "status_label": t.get_status_display(),
        "priority": t.priority,
        "created_at": _s(t.created_at),
    } for t in ticket_qs[:8]]

    # ----------------------------------------------------------------- meetings
    meeting_qs = MeetingRequest.objects.select_related(
        "project", "requested_by", "requested_by_client",
    ).order_by("-proposed_date")
    if not is_super:
        if tenant_id:
            meeting_qs = meeting_qs.filter(project__tenant_id=tenant_id)
        else:
            meeting_qs = meeting_qs.none()
        if not has("can_communicate_with_client"):
            meeting_qs = meeting_qs.filter(requested_by_client__isnull=True)
    stats["meetings_pending"] = meeting_qs.filter(status=MeetingRequest.Status.PENDING).count()
    meetings = []
    for m in meeting_qs[:8]:
        requester = ""
        if m.requested_by_id and m.requested_by:
            requester = m.requested_by.full_name or m.requested_by.email
        elif m.requested_by_client_id and m.requested_by_client:
            requester = "کارفرما"
        meetings.append({
            "id": m.pk,
            "project_code": m.project.code,
            "purpose": m.purpose,
            "proposed_date": _s(m.proposed_date),
            "status": m.status,
            "status_label": m.get_status_display(),
            "requester": requester,
            "requester_type": "client" if m.requested_by_client_id else "user",
        })

    # --------------------------------------------------------------- procurement
    proc_qs = project_scoped(ProcurementItem, "expected_delivery")
    proc_all = list(proc_qs)
    proc_by_status = {s: 0 for s, _ in ProcurementItem.Status.choices}
    proc_delayed = 0
    for item in proc_all:
        proc_by_status[item.status] = proc_by_status.get(item.status, 0) + 1
        if item.status == ProcurementItem.Status.DELAYED or (
            item.expected_delivery and item.expected_delivery < today
            and item.status != ProcurementItem.Status.DELIVERED
            and item.actual_delivery is None
        ):
            proc_delayed += 1
    stats["procurement_total"] = len(proc_all)
    stats["procurement_by_status"] = proc_by_status
    stats["procurement_delayed"] = proc_delayed
    stats["procurement_delivered"] = proc_by_status.get("delivered", 0)
    procurement = [{
        "id": i.pk,
        "name": i.name,
        "project_code": i.project.code,
        "wbs_code": i.wbs_code,
        "description": i.description,
        "vendor": i.vendor,
        "po_number": i.po_number,
        "po_date": _s(i.po_date),
        "expected_delivery": _s(i.expected_delivery),
        "actual_delivery": _s(i.actual_delivery),
        "status": i.status,
        "status_label": i.get_status_display(),
        "is_long_lead": i.is_long_lead,
        "is_overdue": bool(
            i.expected_delivery and i.expected_delivery < today
            and i.status != ProcurementItem.Status.DELIVERED
            and i.actual_delivery is None
        ),
    } for i in proc_all[:12]]

    # ----------------------------------------------------------------- documents
    doc_qs = project_scoped(Document, "-uploaded_at")
    doc_all = list(doc_qs)
    doc_by_status = {}
    for d in doc_all:
        key = d.status or "unset"
        doc_by_status[key] = doc_by_status.get(key, 0) + 1
    stats["documents_total"] = len(doc_all)
    stats["documents_by_status"] = doc_by_status
    stats["documents_pending"] = sum(
        n for s, n in doc_by_status.items() if s not in ("approved",)
    )
    documents = [{
        "id": d.pk,
        "project_code": d.project.code,
        "name": d.name,
        "doc_number": d.doc_number,
        "discipline": d.discipline,
        "type": d.type,
        "submit_class": d.submit_class,
        "revision": d.revision,
        "status": d.status,
        "planned_date": _s(d.planned_date),
        "actual_date": _s(d.actual_date),
        "uploaded_at": _s(d.uploaded_at),
    } for d in doc_all[:10]]

    # ------------------------------------------------------------------- reports
    report_qs = project_scoped(ProgressSnapshot, "-period")
    report_all = list(report_qs)
    stats["reports_total"] = len(report_all)
    reports = [{
        "id": r.pk,
        "project_code": r.project.code,
        "period": _s(r.period),
        "e_progress": r.e_progress,
        "p_progress": r.p_progress,
        "c_progress": r.c_progress,
        "f_progress": r.f_progress,
        "overall_progress": r.overall_progress,
        "narrative": r.narrative,
    } for r in report_all[:6]]

    # --------------------------------------------------------------------- tasks
    task_qs = Activity.objects.filter(is_done=False).select_related("lead")
    lead_scoped = True
    if not is_super:
        if tenant_id:
            task_qs = task_qs.filter(lead__tenant_id=tenant_id)
        else:
            task_qs = task_qs.none()
    tasks_all = list(task_qs.order_by("due_date", "id"))
    tasks_overdue = 0
    tasks = []
    for t in tasks_all:
        is_overdue = bool(t.due_date and t.due_date < now)
        if is_overdue:
            tasks_overdue += 1
        if len(tasks) < 8:
            tasks.append({
                "id": t.pk,
                "description": t.description,
                "activity_type": t.activity_type,
                "activity_type_label": ACTIVITY_LABELS.get(t.activity_type, t.activity_type),
                "due_date": _s(t.due_date),
                "lead_title": t.lead.title if t.lead_id else "",
                "lead_code": t.lead.code if t.lead_id else "",
                "is_overdue": is_overdue,
            })
    stats["tasks_open"] = len(tasks_all)
    stats["tasks_overdue"] = tasks_overdue

    # --------------------------------------------------------------------- leads
    leads = []
    if lead_scoped and (is_super or has("can_create_project") or has("can_edit_project")):
        lead_qs = Lead.objects.select_related("owner")
        if not is_super:
            lead_qs = lead_qs.filter(tenant_id=tenant_id)
        lead_all = list(lead_qs.order_by("-created_at"))
        leads_by_status = {}
        for lead in lead_all:
            leads_by_status[lead.status] = leads_by_status.get(lead.status, 0) + 1
        stats["leads_total"] = len(lead_all)
        stats["leads_by_status"] = leads_by_status
        leads = [{
            "id": lead.pk,
            "code": lead.code,
            "title": lead.title,
            "contact_name": lead.contact_name,
            "status": lead.status,
            "status_label": lead.get_status_display(),
            "owner_name": (lead.owner.full_name or lead.owner.email) if lead.owner_id else "",
            "created_at": _s(lead.created_at),
        } for lead in lead_all[:8]]

    # -------------------------------------------------------------------- money
    payments = []
    currency = None
    if has("can_view_all_money"):
        pay_qs = project_scoped(Payment, "due_date")
        pay_all = list(pay_qs)
        pay_pending = sum(1 for p in pay_all if p.status == Payment.Status.PENDING)
        pay_paid = sum(1 for p in pay_all if p.status == Payment.Status.PAID)
        pay_overdue = sum(
            1 for p in pay_all
            if p.status == Payment.Status.OVERDUE or (
                p.status == Payment.Status.PENDING and p.due_date and p.due_date < today
            )
        )
        stats["payments_total"] = len(pay_all)
        stats["payments_pending"] = pay_pending
        stats["payments_paid"] = pay_paid
        stats["payments_overdue"] = pay_overdue
        payments = [{
            "id": p.pk,
            "project_code": p.project.code,
            "amount": _s(p.amount),
            "currency": p.currency,
            "due_date": _s(p.due_date),
            "paid_at": _s(p.paid_at),
            "invoice_no": p.invoice_no,
            "status": p.status,
            "status_label": p.get_status_display(),
        } for p in pay_all[:10]]

        rate = None
        if tenant_id:
            rate = CurrencyRate.objects.filter(tenant_id=tenant_id).first()
        if rate is not None:
            currency = {
                "usd_free": _s(rate.usd_free),
                "usd_exchange": _s(rate.usd_exchange),
                "updated_at": _s(rate.updated_at),
            }

    # --------------------------------------------------------------------- audit
    audit = []
    if has("can_view_audit_log"):
        audit_qs = AuditLog.objects.all()
        if not is_super:
            audit_qs = audit_qs.filter(tenant_id=tenant_id) if tenant_id else audit_qs.none()
        audit = [{
            "id": a.pk,
            "action": a.action,
            "model_name": a.model_name,
            "object_code": a.object_code,
            "actor_email": a.actor_email,
            "actor_type": a.actor_type,
            "created_at": _s(a.created_at),
        } for a in audit_qs.order_by("-created_at")[:8]]

    # ---------------------------------------------------------------------- team
    team = None
    if has("can_manage_users"):
        users_qs = User.objects.all()
        if not is_super:
            users_qs = users_qs.filter(tenant_id=tenant_id) if tenant_id else users_qs.none()
        team_qs = users_qs.values("role__code", "role__name", "role__order").annotate(n=Count("id"))
        team_rows = sorted(team_qs, key=lambda r: (r["role__order"] is None, r["role__order"] or 0))
        team = {
            "users_count": users_qs.count(),
            "roles": [{
                "code": r["role__code"] or "",
                "name": r["role__name"] or "بدون نقش",
                "users_count": r["n"],
            } for r in team_rows],
        }
        stats["team_users"] = team["users_count"]

    sections = {
        "projects": projects,
        "approvals": approvals,
        "milestones_upcoming": upcoming[:8],
        "milestones_overdue": overdue[:8],
        "wbs": wbs[:40],
        "tickets": tickets,
        "meetings": meetings,
        "procurement": procurement,
        "documents": documents,
        "reports": reports,
        "tasks": tasks,
    }
    if leads or "leads_total" in stats:
        sections["leads"] = leads
    if payments or "payments_total" in stats:
        sections["payments"] = payments
    if currency is not None:
        sections["currency"] = currency
    if audit:
        sections["audit"] = audit
    if team is not None:
        sections["team"] = team

    return {
        "view": home_view,
        "role": {
            "code": role.code if role else None,
            "name": role.name if role else ("Superuser" if is_super else ""),
            "description": role.description if role else "",
            "home_view": home_view,
        },
        "stats": stats,
        "sections": sections,
    }
