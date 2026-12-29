from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q
from django.utils.dateparse import parse_date

from apps.projects.models import Project
from core.models import Client, Tenant, User
from ._xlsx import read_rows

REQUIRED = {"code", "name", "client_name"}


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
    help = "Import projects from xlsx: code,name,client_name,[section,start_date,end_date,budget,currency,description]"

    def add_arguments(self, parser):
        parser.add_argument("file")
        parser.add_argument("--tenant", required=True, help="Tenant slug")
        parser.add_argument("--actor", required=True, help="User email (set as created_by)")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **opts):
        try:
            tenant = find_tenant(opts["tenant"])
        except Tenant.DoesNotExist:
            raise CommandError(f"tenant not found: {opts['tenant']}")
        try:
            actor = User.objects.get(email=opts["actor"])
        except User.DoesNotExist:
            raise CommandError(f"actor not found: {opts['actor']}")

        rows = list(read_rows(opts["file"]))
        if not rows:
            raise CommandError("file is empty")
        missing = REQUIRED - set(rows[0].keys())
        if missing:
            raise CommandError(f"missing columns: {sorted(missing)}")

        created = updated = skipped = 0
        with transaction.atomic():
            for i, r in enumerate(rows, start=2):
                client = Client.objects.filter(tenant=tenant).filter(
                    Q(company_name__iexact=str(r["client_name"]).strip())
                    | Q(full_name__iexact=str(r["client_name"]).strip())
                ).first()
                if not client:
                    self.stderr.write(f"[row {i}] skip: client not found — {r['client_name']}")
                    skipped += 1
                    continue

                code = str(r["code"]).strip()
                defaults = {
                    "name": str(r["name"]).strip(),
                    "description": r.get("description") or "",
                    "client": client,
                    "section": r.get("section") or "",
                    "start_date": parse_date(str(r["start_date"])) if r.get("start_date") else None,
                    "end_date": parse_date(str(r["end_date"])) if r.get("end_date") else None,
                    "budget": r.get("budget") or None,
                    "currency": (r.get("currency") or "IRR")[:3].upper(),
                }
                obj, is_new = Project.objects.update_or_create(
                    tenant=tenant, code=code,
                    defaults={**defaults, "created_by": actor},
                )
                created += is_new
                updated += (not is_new)

            if opts["dry_run"]:
                transaction.set_rollback(True)

        self.stdout.write(self.style.SUCCESS(
            f"created={created} updated={updated} skipped={skipped} dry_run={opts['dry_run']}"
        ))