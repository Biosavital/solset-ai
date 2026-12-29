from django.db import migrations

from core.role_catalog import ensure_standard_roles


def seed_standard_roles(apps, schema_editor):
    """Ensure every tenant has the canonical standard role catalog.

    - adds missing roles (ceo, planner, pmo, CTO, EM, ...)
    - updates names/descriptions/home_view/default flags
    - merges legacy aliases (PCU -> planner) and re-assigns their users
    - updates the portal-only `client` role only if it already exists
    """
    Tenant = apps.get_model("core", "Tenant")
    Role = apps.get_model("core", "Role")
    User = apps.get_model("core", "User")
    for tenant in Tenant.objects.all():
        ensure_standard_roles(tenant, role_model=Role, user_model=User)


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0009_role_home_view_tenant_city_tenant_latitude_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_standard_roles, noop),
    ]
