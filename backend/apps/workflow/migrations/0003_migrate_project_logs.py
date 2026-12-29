"""
Copy legacy ProjectWorkflowLog rows into the generic WorkflowLog table.

Idempotent: legacy rows that were already migrated are skipped, so this
migration is safe on databases where the old 0002_migrate_project_logs
migration was already applied before the seed migration existed.
"""

from django.db import migrations


def forward(apps, schema_editor):
    ProjectWorkflowLog = apps.get_model("projects", "ProjectWorkflowLog")
    Workflow = apps.get_model("workflow", "Workflow")
    WorkflowLog = apps.get_model("workflow", "WorkflowLog")

    wf = Workflow.objects.filter(
        entity_type="project", tenant__isnull=True, is_active=True
    ).first()
    if not wf:
        raise RuntimeError(
            "No global project workflow found. "
            "workflow.0002_seed_workflows should have seeded it."
        )

    migrated = 0
    skipped = 0
    for old in ProjectWorkflowLog.objects.all():
        entity_id = str(old.project_id)
        already_exists = WorkflowLog.objects.filter(
            entity_type="project",
            entity_id=entity_id,
            from_state=old.from_state,
            to_state=old.to_state,
            action=old.action,
            actor_id=old.actor_id,
            reason=old.reason,
            created_at=old.created_at,
        ).exists()
        if already_exists:
            skipped += 1
            continue

        log = WorkflowLog.objects.create(
            workflow=wf,
            entity_type="project",
            entity_id=entity_id,
            from_state=old.from_state,
            to_state=old.to_state,
            action=old.action,
            actor_id=old.actor_id,
            reason=old.reason,
        )
        # Preserve original created_at (auto_now_add would override it)
        WorkflowLog.objects.filter(pk=log.pk).update(created_at=old.created_at)
        migrated += 1

    print(
        f"\n  WorkflowLog migration: {migrated} migrated, {skipped} already migrated"
    )


def reverse(apps, schema_editor):
    WorkflowLog = apps.get_model("workflow", "WorkflowLog")
    WorkflowLog.objects.filter(entity_type="project").delete()


class Migration(migrations.Migration):

    dependencies = [
        ("workflow", "0002_seed_workflows"),
        ("projects", "0005_ticketmessage_author_client_and_more"),
    ]

    operations = [
        migrations.RunPython(forward, reverse),
    ]
