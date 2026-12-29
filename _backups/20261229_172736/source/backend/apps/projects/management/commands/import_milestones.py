from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.dateparse import parse_date

from apps.projects.models import Project, Milestone
from core.models import Tenant
from ._xlsx import read_rows

REQUIRED = {"project_code", "name"}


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
    help = "xlsx: project_code,name,[description,due_date,completed_at,progress]"

    def add_arguments(self, parser):
        parser.add_argument("file")
        parser.add_argument("--tenant", required=True)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **opts):
        tenant = find_tenant(opts["tenant"])
        rows = list(read_rows(opts["file"]))
        if not rows:
            raise CommandError("empty file")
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
                Milestone.objects.create(
                    project=project,
                    name=str(r["name"]).strip(),
                    description=r.get("description") or "",
                    due_date=parse_date(str(r["due_date"])) if r.get("due_date") else None,
                    completed_at=parse_date(str(r["completed_at"])) if r.get("completed_at") else None,
                    progress=int(r.get("progress") or 0),
                )
                created += 1
            if opts["dry_run"]:
                transaction.set_rollback(True)

        self.stdout.write(self.style.SUCCESS(f"created={created} skipped={skipped}"))