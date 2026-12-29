"""Import Phase 3-G portal data from an xlsx file.

Expected sheets (case-insensitive, both optional, at least one required):

  weights:
      project_code (optional if --project is given), wbs_code, weight

  procurement:
      project_code, name, wbs_code, description, po_date,
      expected_delivery, actual_delivery, status, is_long_lead

Example:
    python manage.py import_portal_v2 ..\\data\\template\\portal_v2.xlsx --tenant BRD --project DSP
"""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.dateparse import parse_date
from openpyxl import load_workbook

from apps.projects.models import Project, Milestone, ProcurementItem
from core.models import Tenant

TRUTHY = {"1", "true", "yes", "y", "on"}


def find_tenant(key):
    if str(key).isdigit():
        t = Tenant.objects.filter(id=int(key)).first()
        if t:
            return t
    t = Tenant.objects.filter(code=key).first()
    if t:
        return t
    t = Tenant.objects.filter(name__iexact=key).first()
    if t:
        return t
    raise CommandError(f"tenant not found by id/code/name: {key}")


def read_sheet(wb, name):
    """Return list of dict rows for sheet `name` (case-insensitive) or None."""
    target = None
    for sheet_name in wb.sheetnames:
        if sheet_name.strip().lower() == name.lower():
            target = sheet_name
            break
    if target is None:
        return None
    ws = wb[target]
    it = ws.iter_rows(values_only=True)
    try:
        headers = [str(h).strip() if h is not None else "" for h in next(it)]
    except StopIteration:
        return []
    headers = [h.lower() for h in headers]
    rows = []
    for row in it:
        if all(v is None for v in row):
            continue
        rows.append(dict(zip(headers, row)))
    return rows


def to_date(value):
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return parse_date(str(value).strip())


def clean(value):
    if value is None:
        return ""
    return str(value).strip()


class Command(BaseCommand):
    help = "Import WBS L1 weights and long-lead procurement items from xlsx"

    def add_arguments(self, parser):
        parser.add_argument("file")
        parser.add_argument("--tenant", required=True)
        parser.add_argument("--project", default="", help="Default project code")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **opts):
        tenant = find_tenant(opts["tenant"])
        try:
            wb = load_workbook(opts["file"], read_only=True, data_only=True)
        except FileNotFoundError:
            raise CommandError(f"file not found: {opts['file']}")

        weights_rows = read_sheet(wb, "weights")
        proc_rows = read_sheet(wb, "procurement")
        wb.close()
        if weights_rows is None and proc_rows is None:
            raise CommandError("no 'weights' or 'procurement' sheet found")

        projects = {}
        default_project = opts["project"].strip()
        if default_project:
            p = Project.objects.filter(tenant=tenant, code=default_project).first()
            if not p:
                raise CommandError(f"project not found: {default_project}")
            projects[default_project] = p

        def get_project(row, row_no, sheet):
            code = clean(row.get("project_code")) or default_project
            if not code:
                raise CommandError(
                    f"[{sheet} row {row_no}] project_code is empty (or pass --project)"
                )
            if code not in projects:
                p = Project.objects.filter(tenant=tenant, code=code).first()
                if not p:
                    raise CommandError(
                        f"[{sheet} row {row_no}] project not found: {code}"
                    )
                projects[code] = p
            return projects[code]

        weights_updated = weights_skipped = 0
        proc_created = proc_updated = proc_skipped = 0

        with transaction.atomic():
            for i, row in enumerate(weights_rows or [], start=2):
                wbs_code = clean(row.get("wbs_code"))
                raw_weight = row.get("weight")
                if not wbs_code or raw_weight in (None, ""):
                    self.stderr.write(f"[weights row {i}] skip: empty wbs_code/weight")
                    weights_skipped += 1
                    continue
                try:
                    weight = Decimal(str(raw_weight))
                except InvalidOperation:
                    self.stderr.write(f"[weights row {i}] skip: invalid weight {raw_weight!r}")
                    weights_skipped += 1
                    continue
                if weight < 0 or weight > 100:
                    self.stderr.write(f"[weights row {i}] skip: weight out of range (0-100)")
                    weights_skipped += 1
                    continue

                project = get_project(row, i, "weights")
                milestone = (
                    project.milestones.filter(name__startswith=f"{wbs_code} ").first()
                    or project.milestones.filter(name=wbs_code).first()
                )
                if not milestone:
                    self.stderr.write(
                        f"[weights row {i}] skip: milestone not found for {wbs_code}"
                    )
                    weights_skipped += 1
                    continue
                milestone.weight = weight.quantize(Decimal("0.01"))
                milestone.save(update_fields=["weight"])
                weights_updated += 1

            for i, row in enumerate(proc_rows or [], start=2):
                name = clean(row.get("name"))
                if not name:
                    self.stderr.write(f"[procurement row {i}] skip: empty name")
                    proc_skipped += 1
                    continue
                project = get_project(row, i, "procurement")
                status = clean(row.get("status")).lower().replace(" ", "_")
                if not status:
                    status = ProcurementItem.Status.NOT_STARTED
                if status not in ProcurementItem.Status.values:
                    self.stderr.write(
                        f"[procurement row {i}] skip: invalid status {status!r}"
                    )
                    proc_skipped += 1
                    continue
                raw_long_lead = row.get("is_long_lead")
                if raw_long_lead in (None, ""):
                    is_long_lead = True
                elif isinstance(raw_long_lead, bool):
                    is_long_lead = raw_long_lead
                else:
                    is_long_lead = clean(raw_long_lead).lower() in TRUTHY

                wbs_code = clean(row.get("wbs_code"))
                _, created = ProcurementItem.objects.update_or_create(
                    project=project,
                    name=name,
                    wbs_code=wbs_code,
                    defaults={
                        "description": clean(row.get("description")),
                        "vendor": clean(row.get("vendor")),
                        "po_number": clean(row.get("po_number")),
                        "po_date": to_date(row.get("po_date")),
                        "expected_delivery": to_date(row.get("expected_delivery")),
                        "actual_delivery": to_date(row.get("actual_delivery")),
                        "status": status,
                        "is_long_lead": is_long_lead,
                    },
                )
                if created:
                    proc_created += 1
                else:
                    proc_updated += 1

            if opts["dry_run"]:
                transaction.set_rollback(True)

        prefix = "[DRY RUN] " if opts["dry_run"] else ""
        self.stdout.write(self.style.SUCCESS(
            f"{prefix}weights: updated={weights_updated} skipped={weights_skipped}; "
            f"procurement: created={proc_created} updated={proc_updated} "
            f"skipped={proc_skipped}"
        ))
