from django.core.management.base import BaseCommand
from apps.workflow.models import Workflow


WORKFLOWS = [
    {
        "code": "project_approval",
        "name": "Project approval workflow",
        "entity_type": "project",
        "initial_state": "draft",
        "states": [
            {"code": "draft", "label": "پیش‌نویس", "is_final": False},
            {"code": "pending_pm", "label": "در انتظار تأیید PM", "is_final": False},
            {"code": "pending_pmo", "label": "در انتظار تأیید PMO", "is_final": False},
            {"code": "approved", "label": "تأیید شده", "is_final": False},
            {"code": "published", "label": "منتشر شده", "is_final": True},
        ],
        "transitions": [
            {"from": "draft", "to": "pending_pm", "action": "submit",
             "roles": ["planner", "pmo", "CTO", "ceo"], "requires_reason": False},
            {"from": "pending_pm", "to": "pending_pmo", "action": "approve_pm",
             "roles": ["project_manager", "project_director", "pmo", "CTO", "ceo"], "requires_reason": False},
            {"from": "pending_pm", "to": "draft", "action": "reject_pm",
             "roles": ["project_manager", "project_director", "pmo", "CTO", "ceo"], "requires_reason": True},
            {"from": "pending_pmo", "to": "approved", "action": "approve_pmo",
             "roles": ["pmo", "CTO", "ceo"], "requires_reason": False},
            {"from": "pending_pmo", "to": "draft", "action": "reject_pmo",
             "roles": ["pmo", "CTO", "ceo"], "requires_reason": True},
            {"from": "approved", "to": "published", "action": "publish",
             "roles": ["pmo", "CTO", "ceo"], "requires_reason": False},
        ],
    },
    {
        "code": "document_approval",
        "name": "Document approval workflow",
        "entity_type": "document",
        "initial_state": "draft",
        "states": [
            {"code": "draft", "label": "پیش‌نویس", "is_final": False},
            {"code": "pending_pm", "label": "در انتظار تأیید PM", "is_final": False},
            {"code": "pending_pmo", "label": "در انتظار تأیید PMO", "is_final": False},
            {"code": "approved", "label": "تأیید شده", "is_final": False},
            {"code": "published", "label": "منتشر شده", "is_final": True},
        ],
        "transitions": [
            {"from": "draft", "to": "pending_pm", "action": "submit",
             "roles": ["planner", "pmo", "CTO", "ceo"], "requires_reason": False},
            {"from": "pending_pm", "to": "pending_pmo", "action": "approve_pm",
             "roles": ["project_manager", "project_director", "pmo", "CTO", "ceo"], "requires_reason": False},
            {"from": "pending_pm", "to": "draft", "action": "reject_pm",
             "roles": ["project_manager", "project_director", "pmo", "CTO", "ceo"], "requires_reason": True},
            {"from": "pending_pmo", "to": "approved", "action": "approve_pmo",
             "roles": ["pmo", "CTO", "ceo"], "requires_reason": False},
            {"from": "pending_pmo", "to": "draft", "action": "reject_pmo",
             "roles": ["pmo", "CTO", "ceo"], "requires_reason": True},
            {"from": "approved", "to": "published", "action": "publish",
             "roles": ["pmo", "CTO", "ceo"], "requires_reason": False},
        ],
    },
    {
        "code": "ticket_lifecycle",
        "name": "Ticket lifecycle",
        "entity_type": "ticket",
        "initial_state": "open",
        "states": [
            {"code": "open", "label": "باز", "is_final": False},
            {"code": "in_progress", "label": "در حال بررسی", "is_final": False},
            {"code": "closed", "label": "بسته", "is_final": True},
        ],
        "transitions": [
            {"from": "open", "to": "in_progress", "action": "start",
             "roles": ["project_manager", "project_director", "pmo", "planner", "CTO", "ceo"], "requires_reason": False},
            {"from": "in_progress", "to": "closed", "action": "close",
             "roles": ["project_manager", "project_director", "pmo", "CTO", "ceo"], "requires_reason": False},
            {"from": "closed", "to": "open", "action": "reopen",
             "roles": ["project_manager", "project_director", "pmo", "CTO", "ceo"], "requires_reason": False},
        ],
    },
    {
        "code": "meeting_approval",
        "name": "Meeting request approval",
        "entity_type": "meeting",
        "initial_state": "pending",
        "states": [
            {"code": "pending", "label": "در انتظار", "is_final": False},
            {"code": "approved", "label": "تأیید شده", "is_final": True},
            {"code": "rejected", "label": "رد شده", "is_final": True},
        ],
        "transitions": [
            {"from": "pending", "to": "approved", "action": "approve",
             "roles": ["project_manager", "project_director", "pmo", "CTO", "ceo"], "requires_reason": False},
            {"from": "pending", "to": "rejected", "action": "reject",
             "roles": ["project_manager", "project_director", "pmo", "CTO", "ceo"], "requires_reason": True},
        ],
    },
]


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
                self.stdout.write(self.style.SUCCESS(f"✓ Created: {obj.code} ({obj.entity_type})"))
            else:
                updated_count += 1
                self.stdout.write(f"↻ Updated: {obj.code} ({obj.entity_type})")

        self.stdout.write(self.style.SUCCESS(
            f"\nDone — {created_count} created, {updated_count} updated"
        ))