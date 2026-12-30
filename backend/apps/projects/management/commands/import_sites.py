from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from apps.projects.models import Package, Program, Site
from core.models import Tenant, User
from ._table import normalize_number, normalize_text, read_table

MAX_IMPORT_ROWS = 5000
MAX_UNIT_COUNT = 1_000_000
MAX_TOTAL_CAPACITY_KW = Decimal("10000000.00")
REQUIRED_HEADERS = {"province", "city", "unit_count", "capacity_per_unit_kw"}


def find_tenant(key):
    key = str(key).strip()
    if key.isdigit():
        tenant = Tenant.objects.filter(id=int(key)).first()
        if tenant:
            return tenant
    tenant = Tenant.objects.filter(code=key).first()
    if tenant:
        return tenant
    tenant = Tenant.objects.filter(name__iexact=key).first()
    if tenant:
        return tenant
    raise CommandError(f"tenant not found by id/code/name: {key}")


def find_program(tenant, reference):
    reference = normalize_text(reference)
    if not reference:
        raise ValueError("program_code is required")
    program = Program.objects.filter(tenant=tenant, code=reference).first()
    if program:
        return program
    if reference.isdigit():
        program = Program.objects.filter(tenant=tenant, id=int(reference)).first()
        if program:
            return program
    raise ValueError(f"program not found: {reference}")


def parse_int(value, field):
    text = normalize_number(value)
    if not text:
        raise ValueError(f"{field} is required")
    try:
        number = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"{field} is not a valid integer") from exc
    if number != number.to_integral_value():
        raise ValueError(f"{field} is not a valid integer")
    return int(number)


def parse_decimal(value, field, required=False):
    text = normalize_number(value)
    if not text:
        if required:
            raise ValueError(f"{field} is required")
        return None
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"{field} is not a valid number") from exc


def format_validation_error(exc):
    if hasattr(exc, "message_dict"):
        parts = []
        for field, messages in exc.message_dict.items():
            parts.append(f"{field}: {' '.join(str(m) for m in messages)}")
        return "; ".join(parts)
    messages = getattr(exc, "messages", None)
    if messages:
        return "; ".join(str(m) for m in messages)
    return str(exc)


class Command(BaseCommand):
    help = (
        "Import sites from CSV/XLSX. Columns: "
        "program_code,code,package,name,province,city,address,latitude,longitude,"
        "unit_count,capacity_per_unit_kw,installation_type,status"
    )

    def add_arguments(self, parser):
        parser.add_argument("file")
        parser.add_argument("--tenant", required=True, help="Tenant id/code/name")
        parser.add_argument("--actor", required=True, help="User email (owner/auditor)")
        parser.add_argument(
            "--program", help="Default Program code/id when program_code column is empty"
        )
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument(
            "--strict", action="store_true",
            help="Rollback everything if any row is invalid",
        )

    def handle(self, *args, **opts):
        tenant = find_tenant(opts["tenant"])
        actor = User.objects.filter(email__iexact=opts["actor"]).first()
        if actor is None:
            raise CommandError(f"actor not found: {opts['actor']}")
        if not actor.is_superuser and actor.tenant_id != tenant.id:
            raise CommandError("actor does not belong to tenant")

        try:
            headers, rows = read_table(opts["file"])
        except FileNotFoundError as exc:
            raise CommandError(f"file not found: {opts['file']}") from exc
        except ValueError as exc:
            raise CommandError(str(exc)) from exc

        if not headers or not rows:
            raise CommandError("file is empty")
        missing = set(REQUIRED_HEADERS) - set(headers)
        if not opts.get("program") and "program_code" not in headers:
            missing.add("program_code")
        if missing:
            raise CommandError(f"missing columns: {sorted(missing)}")
        if len(rows) > MAX_IMPORT_ROWS:
            raise CommandError(
                f"too many rows: {len(rows)} (max {MAX_IMPORT_ROWS})"
            )

        created = updated = skipped = 0
        errors = []
        dry_run = bool(opts["dry_run"])
        strict = bool(opts["strict"])

        with transaction.atomic():
            for index, row in enumerate(rows, start=2):
                try:
                    with transaction.atomic():
                        was_created = self._import_row(
                            tenant=tenant, actor=actor, row=row, opts=opts,
                        )
                    if was_created:
                        created += 1
                    else:
                        updated += 1
                except (
                    ValidationError, ValueError, TypeError,
                    InvalidOperation, IntegrityError,
                ) as exc:
                    skipped += 1
                    message = format_validation_error(exc)
                    errors.append((index, message))
                    self.stderr.write(f"[row {index}] skip: {message}")

            if strict and errors:
                transaction.set_rollback(True)
                raise CommandError(
                    f"strict import aborted: {len(errors)} invalid row(s)"
                )

            if not dry_run:
                from core.audit import log_audit

                log_audit(
                    action="create",
                    model_name="Site",
                    object_id=None,
                    object_code="",
                    classification="internal",
                    tenant=tenant,
                    actor_type="user",
                    actor_id=actor.id,
                    actor_email=actor.email,
                    changes={
                        "operation": "import_sites",
                        "file": str(opts["file"]),
                        "created": created,
                        "updated": updated,
                        "skipped": skipped,
                        "dry_run": dry_run,
                    },
                )
            if dry_run:
                transaction.set_rollback(True)

        self.stdout.write(self.style.SUCCESS(
            f"created={created} updated={updated} skipped={skipped} "
            f"errors={len(errors)} dry_run={dry_run}"
        ))

    def _import_row(self, tenant, actor, row, opts):
        program_ref = (
            normalize_text(row.get("program_code")) or (opts.get("program") or "")
        )
        program = find_program(tenant, program_ref)

        province = normalize_text(row.get("province"))
        city = normalize_text(row.get("city"))
        if not province:
            raise ValueError("province is required")
        if not city:
            raise ValueError("city is required")

        unit_count = parse_int(row.get("unit_count"), "unit_count")
        capacity_per_unit_kw = parse_decimal(
            row.get("capacity_per_unit_kw"), "capacity_per_unit_kw", required=True,
        )
        if unit_count < 1 or unit_count > MAX_UNIT_COUNT:
            raise ValueError(
                f"unit_count must be between 1 and {MAX_UNIT_COUNT}"
            )
        if capacity_per_unit_kw <= 0:
            raise ValueError("capacity_per_unit_kw must be positive")
        total_capacity = capacity_per_unit_kw * unit_count
        if total_capacity > MAX_TOTAL_CAPACITY_KW:
            raise ValueError("total site capacity exceeds allowed maximum")

        latitude = parse_decimal(row.get("latitude"), "latitude")
        longitude = parse_decimal(row.get("longitude"), "longitude")
        if (latitude is None) != (longitude is None):
            raise ValueError("latitude and longitude must be provided together")
        if latitude is not None and not (Decimal("-90") <= latitude <= Decimal("90")):
            raise ValueError("latitude must be between -90 and 90")
        if longitude is not None and not (Decimal("-180") <= longitude <= Decimal("180")):
            raise ValueError("longitude must be between -180 and 180")

        installation_type = normalize_text(row.get("installation_type")).lower()
        status = normalize_text(row.get("status")).lower() or Site.Status.PLANNED
        code = normalize_text(row.get("code"))
        package_name = normalize_text(row.get("package"))
        package = None
        if package_name:
            package, package_created = Package.objects.get_or_create(
                program=program,
                name=package_name,
                defaults={"province": province},
            )
            if package_created:
                pass

        name = normalize_text(row.get("name"))
        address = normalize_text(row.get("address"))

        if code:
            site = Site.objects.filter(tenant=tenant, code=code).first()
            is_new = site is None
            if is_new:
                site = Site(tenant=tenant, code=code, created_by=actor)
        else:
            site = Site(tenant=tenant, created_by=actor)
            is_new = True

        site.program = program
        site.package = package
        site.name = name
        site.province = province
        site.city = city
        site.address = address
        site.latitude = latitude
        site.longitude = longitude
        site.unit_count = unit_count
        site.capacity_per_unit_kw = capacity_per_unit_kw
        site.installation_type = installation_type
        site.status = status
        if is_new:
            site.lead = None

        exclude = ["code"] if is_new and not code else None
        site.full_clean(exclude=exclude)
        site.save()
        return is_new
