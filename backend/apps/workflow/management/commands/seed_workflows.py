from django.core.management.base import BaseCommand
from apps.workflow.defaults import WORKFLOWS
from apps.workflow.models import Workflow


class Command(BaseCommand):
    help = "Seed default workflow definitions (global, tenant=None)"

    def handle(self, *args, **options):
        created_count = 0
        updated_count = 0
        for wf_data in WORKFLOWS:
            obj, created = Workflow.objects.update_or_create(
                code=wf_data["code"],
                tenant=None,
                defaults=wf_data,
            )
            if created:
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f"[OK] Created: {obj.code} ({obj.entity_type})"))
            else:
                updated_count += 1
                self.stdout.write(f"[UPDATED] {obj.code} ({obj.entity_type})")

        self.stdout.write(self.style.SUCCESS(
            f"\nDone - {created_count} created, {updated_count} updated"
        ))