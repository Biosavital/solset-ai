"""R0-08: atomic, race-safe workflow transitions.

Deterministic rollback + stale-instance tests (no threads): these run on
SQLite where ``select_for_update()`` is a no-op, and still exercise the
transaction boundary and reload-before-validate semantics.
"""
from unittest.mock import patch

from django.db import DatabaseError
from django.test import TestCase, override_settings

from apps.projects.models import Project
from apps.workflow.models import Workflow, WorkflowLog
from apps.workflow.services import WorkflowError, transition
from core.models import Client, Role, Tenant, User


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class WorkflowTransitionAtomicityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(code="AT-T1", name="Atomicity Tenant")
        cls.role_planner = Role.objects.get(tenant=cls.tenant, code="planner")
        cls.role_pm = Role.objects.get(tenant=cls.tenant, code="project_manager")
        cls.role_pmo = Role.objects.get(tenant=cls.tenant, code="pmo")

        cls.planner = User.objects.create_user(
            username="at-planner", email="at-planner@test.local", password="x",
            tenant=cls.tenant, role=cls.role_planner,
        )
        cls.pm = User.objects.create_user(
            username="at-pm", email="at-pm@test.local", password="x",
            tenant=cls.tenant, role=cls.role_pm,
        )
        cls.pmo = User.objects.create_user(
            username="at-pmo", email="at-pmo@test.local", password="x",
            tenant=cls.tenant, role=cls.role_pmo,
        )
        cls.client_obj = Client.objects.create(
            tenant=cls.tenant, full_name="Client Contact",
            company_name="Client Co", email="at-client@test.local",
        )

        Workflow.objects.create(
            code="project_approval",
            name="Project approval",
            entity_type="project",
            initial_state="draft",
            states=[
                {"code": "draft", "label": "Draft", "is_final": False},
                {"code": "pending_pm", "label": "Pending PM", "is_final": False},
                {"code": "pending_pmo", "label": "Pending PMO", "is_final": False},
                {"code": "approved", "label": "Approved", "is_final": False},
                {"code": "published", "label": "Published", "is_final": True},
            ],
            transitions=[
                {"from": "draft", "to": "pending_pm", "action": "submit",
                 "roles": ["planner"], "requires_reason": False},
                {"from": "pending_pm", "to": "pending_pmo", "action": "approve_pm",
                 "roles": ["project_manager"], "requires_reason": False},
                {"from": "pending_pm", "to": "draft", "action": "reject_pm",
                 "roles": ["project_manager"], "requires_reason": True},
                {"from": "pending_pmo", "to": "approved", "action": "approve_pmo",
                 "roles": ["pmo"], "requires_reason": False},
            ],
        )

    def setUp(self):
        self.project = Project.objects.create(
            tenant=self.tenant, code="AT-P1", name="Atomic Project",
            client=self.client_obj, created_by=self.planner,
        )

    def test_success_updates_db_creates_log_and_syncs_passed_entity(self):
        log = transition(self.project, "submit", self.planner)

        self.project.refresh_from_db()
        self.assertEqual(self.project.status, Project.Status.PENDING_PM)
        # Caller's instance is synced after commit (used by API serializers).
        self.assertEqual(self.project.status, "pending_pm")

        logs = WorkflowLog.objects.filter(
            entity_type="project", entity_id=str(self.project.pk)
        )
        self.assertEqual(logs.count(), 1)
        self.assertEqual(log.pk, logs.first().pk)
        self.assertEqual(log.from_state, "draft")
        self.assertEqual(log.to_state, "pending_pm")
        self.assertEqual(log.action, "submit")
        self.assertEqual(log.actor_id, self.planner.pk)

    def test_log_creation_failure_rolls_back_status(self):
        with patch(
            "apps.workflow.services.WorkflowLog.objects.create",
            side_effect=DatabaseError("boom"),
        ):
            with self.assertRaises(DatabaseError):
                transition(self.project, "submit", self.planner)

        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "draft")
        self.assertEqual(WorkflowLog.objects.count(), 0)

    def test_status_save_failure_creates_no_log(self):
        with patch.object(Project, "save", side_effect=DatabaseError("boom")):
            with self.assertRaises(DatabaseError):
                transition(self.project, "submit", self.planner)

        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "draft")
        self.assertEqual(WorkflowLog.objects.count(), 0)

    def test_stale_entity_cannot_replay_transition(self):
        stale = Project.objects.get(pk=self.project.pk)

        transition(self.project, "submit", self.planner)
        self.assertEqual(self.project.status, "pending_pm")

        # The stale object still says "draft" in memory, but transition()
        # reloads the row under lock and must reject a second "submit".
        self.assertEqual(stale.status, "draft")
        with self.assertRaises(WorkflowError):
            transition(stale, "submit", self.planner)

        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "pending_pm")
        self.assertEqual(
            WorkflowLog.objects.filter(entity_id=str(self.project.pk)).count(), 1
        )

    def test_invalid_action_raises_and_writes_nothing(self):
        with self.assertRaises(WorkflowError):
            transition(self.project, "approve_pm", self.pm)

        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "draft")
        self.assertEqual(WorkflowLog.objects.count(), 0)

    def test_deleted_entity_raises_workflow_error(self):
        Project.objects.filter(pk=self.project.pk).delete()

        with self.assertRaisesMessage(WorkflowError, "entity no longer exists"):
            transition(self.project, "submit", self.planner)

        self.assertEqual(WorkflowLog.objects.count(), 0)
