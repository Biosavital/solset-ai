import os
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.projects.models import Project, Document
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
    help = "xlsx: project_code,name,file_path,[type,visibility]"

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
                path = str(r.get("file_path") or "").strip()
                doc = Document(
                    project=project,
                    name=str(r["name"]).strip(),
                    type=str(r.get("type") or (os.path.splitext(path)[1].lstrip(".") if path else "")).lower(),
                    visibility=str(r.get("visibility") or "internal").lower(),
                )
                if path and os.path.isfile(path):
                    with open(path, "rb") as fh:
                        doc.file.save(os.path.basename(path), File(fh), save=False)
                doc.save()
                created += 1
            if opts["dry_run"]:
                transaction.set_rollback(True)

        self.stdout.write(self.style.SUCCESS(f"created={created} skipped={skipped}"))