"""DEV-05: Site materialization and Lead→Program adoption services."""
from django.db import transaction

from apps.projects.models import Package, Site
from core.audit import log_audit


@transaction.atomic
def materialize_inquiry_sites(inquiry, lead, actor=None, request=None):
    """Copy a converted inquiry's detailed sites into canonical Site rows.

    Idempotent through ``Site.source_inquiry_site`` (OneToOne). The caller
    normally runs inside the Inquiry→Lead conversion transaction.
    """
    created = 0
    skipped = 0
    sites = inquiry.sites.all().order_by("id")
    for inquiry_site in sites:
        if Site.objects.filter(source_inquiry_site=inquiry_site).exists():
            skipped += 1
            continue
        site = Site(
            tenant=inquiry.tenant,
            lead=lead,
            source_inquiry_site=inquiry_site,
            name=inquiry_site.name,
            province=inquiry_site.province,
            city=inquiry_site.city,
            address=inquiry_site.address,
            latitude=inquiry_site.latitude,
            longitude=inquiry_site.longitude,
            unit_count=inquiry_site.unit_count,
            capacity_per_unit_kw=inquiry_site.capacity_per_unit_kw,
            installation_type=(
                inquiry_site.installation_type or inquiry.installation_type
            ),
            status=Site.Status.PLANNED,
            created_by=actor if getattr(actor, "is_authenticated", False) else None,
        )
        site.full_clean(exclude=["code", "total_capacity_kw"])
        site.save()
        created += 1
        if request is not None:
            log_audit(
                request=request,
                action="create",
                model_name="Site",
                object_id=site.id,
                object_code=site.code,
                classification="confidential",
                tenant=inquiry.tenant,
                changes={
                    "source_inquiry_id": inquiry.id,
                    "source_inquiry_reference": inquiry.reference,
                    "source_inquiry_site_id": inquiry_site.id,
                    "program_id": site.program_id,
                    "lead_id": lead.id,
                },
            )
    return {"created": created, "skipped": skipped}


@transaction.atomic
def adopt_lead_sites(program, actor=None, request=None):
    """Attach Lead-linked pre-contract Sites to a Program, grouped by province."""
    lead = program.project.lead
    if lead is None:
        return {"assigned": 0, "packages_created": 0}
    sites = list(
        Site.objects.filter(
            tenant=program.tenant, lead=lead, program__isnull=True,
        ).order_by("id")
    )
    if not sites:
        return {"assigned": 0, "packages_created": 0}
    assigned = 0
    packages_created = 0
    package_cache = {}
    for site in sites:
        package_key = site.province or "بدون استان"
        package = package_cache.get(package_key)
        if package is None:
            package, created = Package.objects.get_or_create(
                program=program,
                name=package_key,
                defaults={"province": site.province or ""},
            )
            package_cache[package_key] = package
            if created:
                packages_created += 1
        site.program = program
        site.package = package
        site.save(update_fields=["program", "package", "updated_at"])
        assigned += 1
    if request is not None:
        log_audit(
            request=request,
            action="update",
            model_name="Program",
            object_id=program.id,
            object_code=program.code,
            classification="internal",
            tenant=program.tenant,
            changes={
                "adopted_sites": assigned,
                "packages_created": packages_created,
            },
        )
    return {"assigned": assigned, "packages_created": packages_created}
