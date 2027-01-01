from django.db import migrations, models

from core.role_catalog import ensure_standard_roles


def resync_standard_roles(apps, schema_editor):
    """Re-apply the canonical role catalog after adding can_manage_commercial."""
    Tenant = apps.get_model("core", "Tenant")
    Role = apps.get_model("core", "Role")
    User = apps.get_model("core", "User")
    for tenant in Tenant.objects.all():
        ensure_standard_roles(tenant, role_model=Role, user_model=User)


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0010_standard_roles"),
    ]

    operations = [
        migrations.AddField(
            model_name="role",
            name="can_manage_commercial",
            field=models.BooleanField(default=False),
        ),
        migrations.RunPython(resync_standard_roles, noop),
    ]
