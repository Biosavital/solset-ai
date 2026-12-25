from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.dateparse import parse_date

from apps.projects.models import Project, Milestone, Payment
from core.models import Tenant
from ._xlsx import read_rows

REQUIRED = {"project_code", "amount"}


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


class Command(BaseCommand):
    help = "xlsx: project_code,amount,[milestone_name,currency,due_date,paid_at,invoice_no,status]"

    def add_arguments(self, parser):
        parser.add_argument("file")
        parser.add_argument("--tenant", required=True)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **opts):
        tenant = find_tenant(opts["tenant"])
        rows = list(read_rows(opts["file"]))
        if not rows:
            self.stdout.write(self.style.SUCCESS("created=0 skipped=0 (empty file — nothing to import)"))
            return
        missing = REQUIRED - set(rows[0].keys())
        if missing:
            raise CommandError(f"missing columns: {sorted(missing)}")

        created = skipped = 0
        with transaction.atomic():
            for i, r in enumerate(rows, start=2):
                project = Project.objects.filter(
                    tenant=tenant, code=str(r["project_code"]).strip()
                ).first()
                if not project:
                    self.stderr.write(f"[row {i}] skip: project not found — {r['project_code']}")
                    skipped += 1
                    continue
                milestone = None
                if r.get("milestone_name"):
                    milestone = Milestone.objects.filter(
                        project=project, name=str(r["milestone_name"]).strip()
                    ).first()
                Payment.objects.create(
                    project=project,
                    milestone=milestone,
                    amount=r["amount"],
                    currency=(r.get("currency") or "IRR")[:3].upper(),
                    due_date=parse_date(str(r["due_date"])) if r.get("due_date") else None,
                    paid_at=parse_date(str(r["paid_at"])) if r.get("paid_at") else None,
                    invoice_no=str(r.get("invoice_no") or "").strip(),
                    status=str(r.get("status") or "pending").lower(),
                )
                created += 1
            if opts["dry_run"]:
                transaction.set_rollback(True)

        self.stdout.write(self.style.SUCCESS(f"created={created} skipped={skipped}"))