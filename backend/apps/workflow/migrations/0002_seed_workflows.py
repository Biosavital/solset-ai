"""
Seed global default workflows (tenant=None) during migrate.

This runs BEFORE `0003_migrate_project_logs` so a fresh database always has the
global project workflow available for that data migration.
"""

from django.db import migrations

from apps.workflow.defaults import WORKFLOWS


def seed_workflows(apps, schema_editor):
    Workflow = apps.get_model("workflow", "Workflow")
    for wf_data in WORKFLOWS:
        Workflow.objects.update_or_create(
            code=wf_data["code"],
            tenant=None,
            defaults={
                "name": wf_data["name"],
                "entity_type": wf_data["entity_type"],
                "initial_state": wf_data["initial_state"],
                "states": wf_data["states"],
                "transitions": wf_data["transitions"],
                "is_active": True,
            },
        )


def unseed_workflows(apps, schema_editor):
    Workflow = apps.get_model("workflow", "Workflow")
    Workflow.objects.filter(
        code__in=[w["code"] for w in WORKFLOWS],
        tenant=None,
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("workflow", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_workflows, unseed_workflows),
    ]
