from rest_framework import serializers
from apps.projects.models import (
    Project, Milestone, Payment, Document,
    Ticket, TicketMessage, MeetingRequest,
    ProcurementItem, ProgressSnapshot,
)
from apps.workflow.models import WorkflowLog


class MilestoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Milestone
        fields = (
            "id", "name", "description", "due_date", "completed_at",
            "progress", "weight",
        )


class ProcurementItemSerializer(serializers.ModelSerializer):
    """Internal — includes vendor and PO number."""
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = ProcurementItem
        fields = (
            "id", "name", "description", "wbs_code",
            "vendor", "po_number", "po_date",
            "expected_delivery", "actual_delivery",
            "status", "status_label", "is_long_lead",
            "created_at", "updated_at",
        )


class PortalProcurementItemSerializer(serializers.ModelSerializer):
    """Portal — hides vendor and PO number."""
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = ProcurementItem
        fields = (
            "id", "name", "description", "wbs_code",
            "po_date", "expected_delivery", "actual_delivery",
            "status", "status_label",
        )


class ProgressSnapshotSerializer(serializers.ModelSerializer):
    created_by_email = serializers.CharField(
        source="created_by.email", read_only=True, default="",
    )
    overall_progress = serializers.IntegerField(read_only=True)

    class Meta:
        model = ProgressSnapshot
        fields = (
            "id", "period",
            "e_progress", "p_progress", "c_progress", "f_progress",
            "overall_progress", "narrative", "file",
            "created_by_email", "created_at", "updated_at",
        )


class PortalProgressSnapshotSerializer(serializers.ModelSerializer):
    overall_progress = serializers.IntegerField(read_only=True)

    class Meta:
        model = ProgressSnapshot
        fields = (
            "id", "period",
            "e_progress", "p_progress", "c_progress", "f_progress",
            "overall_progress", "narrative", "file", "created_at",
        )


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = (
            "id", "doc_number", "name", "description",
            "discipline", "type", "submit_class", "revision",
            "status", "visibility",
            "planned_date", "actual_date",
            "uploaded_at",
        )


class PaymentSerializer(serializers.ModelSerializer):
    milestone_name = serializers.CharField(source="milestone.name", read_only=True, default="")

    class Meta:
        model = Payment
        fields = (
            "id", "amount", "currency", "due_date", "paid_at",
            "invoice_no", "status", "milestone", "milestone_name",
        )


class WorkflowLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.CharField(source="actor.email", read_only=True, default="")

    class Meta:
        model = WorkflowLog
        fields = (
            "id", "action", "from_state", "to_state",
            "actor_email", "reason", "created_at",
        )

class TicketMessageSerializer(serializers.ModelSerializer):
    author_email = serializers.SerializerMethodField()
    author_type = serializers.SerializerMethodField()

    class Meta:
        model = TicketMessage
        fields = ("id", "author_email", "author_type", "body", "created_at")

    def get_author_email(self, obj):
        if obj.author:
            return obj.author.email
        if obj.author_client:
            return obj.author_client.email
        return ""

    def get_author_type(self, obj):
        if obj.author:
            return "user"
        if obj.author_client:
            return "client"
        return "unknown"


class TicketSerializer(serializers.ModelSerializer):
    project_code = serializers.CharField(source="project.code", read_only=True)
    created_by_email = serializers.SerializerMethodField()
    created_by_type = serializers.SerializerMethodField()
    messages = TicketMessageSerializer(many=True, read_only=True)

    class Meta:
        model = Ticket
        fields = (
            "id", "project_code", "source", "subject", "body",
            "status", "priority",
            "created_by_email", "created_by_type", "created_at", "updated_at",
            "messages",
        )

    def get_created_by_email(self, obj):
        if obj.created_by:
            return obj.created_by.email
        if obj.created_by_client:
            return obj.created_by_client.email
        return ""

    def get_created_by_type(self, obj):
        if obj.created_by:
            return "user"
        if obj.created_by_client:
            return "client"
        return "unknown"


class MeetingRequestSerializer(serializers.ModelSerializer):
    project_code = serializers.CharField(source="project.code", read_only=True)
    requested_by_email = serializers.SerializerMethodField()
    requested_by_type = serializers.SerializerMethodField()
    responded_by_email = serializers.SerializerMethodField()

    class Meta:
        model = MeetingRequest
        fields = (
            "id", "project_code", "proposed_date", "purpose", "status",
            "requested_by_email", "requested_by_type", "response_note",
            "responded_by_email", "responded_at", "created_at",
        )

    def get_requested_by_email(self, obj):
        if obj.requested_by:
            return obj.requested_by.email
        if obj.requested_by_client:
            return obj.requested_by_client.email
        return ""

    def get_requested_by_type(self, obj):
        if obj.requested_by:
            return "user"
        if obj.requested_by_client:
            return "client"
        return "unknown"

    def get_responded_by_email(self, obj):
        return obj.responded_by.email if obj.responded_by else ""


class ProjectSerializer(serializers.ModelSerializer):
    """Compact — for list endpoints."""
    client_name = serializers.CharField(source="client.company_name", read_only=True, default="")

    class Meta:
        model = Project
        fields = (
            "id", "code", "name", "client_name",
            "status", "section", "currency",
            "e_progress", "p_progress", "c_progress", "f_progress",
            "start_date", "end_date", "budget",
            "created_at", "updated_at",
        )


class ProjectDetailSerializer(ProjectSerializer):
    """Full — for retrieve."""
    milestones_count = serializers.SerializerMethodField()
    documents_count = serializers.SerializerMethodField()
    documents_client_count = serializers.SerializerMethodField()
    payments_count = serializers.SerializerMethodField()
    tickets_count = serializers.SerializerMethodField()
    meeting_requests_count = serializers.SerializerMethodField()
    procurement_count = serializers.SerializerMethodField()
    reports_count = serializers.SerializerMethodField()
    overall_progress = serializers.SerializerMethodField()
    weighted_progress = serializers.FloatField(read_only=True, allow_null=True)

    class Meta(ProjectSerializer.Meta):
        fields = ProjectSerializer.Meta.fields + (
            "description", "delay_cause",
            "lead", "created_by",
            "milestones_count", "documents_count", "documents_client_count",
            "payments_count", "tickets_count", "meeting_requests_count",
            "procurement_count", "reports_count",
            "overall_progress", "weighted_progress",
        )

    def get_milestones_count(self, obj):
        return obj.milestones.count()

    def get_documents_count(self, obj):
        return obj.documents.count()

    def get_documents_client_count(self, obj):
        return obj.documents.filter(visibility="client").count()

    def get_payments_count(self, obj):
        return obj.payments.count()

    def get_tickets_count(self, obj):
        return obj.tickets.count()

    def get_meeting_requests_count(self, obj):
        return obj.meeting_requests.count()

    def get_procurement_count(self, obj):
        return obj.procurement_items.filter(is_long_lead=True).count()

    def get_reports_count(self, obj):
        return obj.progress_snapshots.count()

    def get_overall_progress(self, obj):
        return obj.overall_progress


class PortalProjectSerializer(serializers.ModelSerializer):
    """نسخه امن برای پورتال کارفرما — بدون بودجه و اطلاعات داخلی."""
    client_name = serializers.CharField(source="client.company_name", read_only=True, default="")

    class Meta:
        model = Project
        fields = (
            "id", "code", "name", "client_name",
            "status", "section",
            "e_progress", "p_progress", "c_progress", "f_progress",
            "start_date", "end_date",
            "created_at", "updated_at",
            # ❌ budget حذف
            # ❌ lead حذف
            # ❌ created_by حذف
            # ❌ delay_cause حذف
        )


class PortalProjectDetailSerializer(PortalProjectSerializer):
    """جزئیات امن برای پورتال."""
    milestones_count = serializers.SerializerMethodField()
    documents_count = serializers.SerializerMethodField()
    documents_client_count = serializers.SerializerMethodField()
    payments_count = serializers.SerializerMethodField()
    tickets_count = serializers.SerializerMethodField()
    meeting_requests_count = serializers.SerializerMethodField()
    procurement_count = serializers.SerializerMethodField()
    reports_count = serializers.SerializerMethodField()
    overall_progress = serializers.SerializerMethodField()
    weighted_progress = serializers.FloatField(read_only=True, allow_null=True)

    class Meta(PortalProjectSerializer.Meta):
        fields = PortalProjectSerializer.Meta.fields + (
            "description",
            "milestones_count", "documents_count", "documents_client_count",
            "payments_count", "tickets_count", "meeting_requests_count",
            "procurement_count", "reports_count",
            "overall_progress", "weighted_progress",
            # ❌ delay_cause حذف
        )

    def get_milestones_count(self, obj):
        return obj.milestones.count()

    def get_documents_count(self, obj):
        return obj.documents.filter(
            visibility="client", status="published",
        ).count()

    def get_documents_client_count(self, obj):
        return obj.documents.filter(
            visibility="client", status="published",
        ).count()

    def get_payments_count(self, obj):
        return obj.payments.count()

    def get_tickets_count(self, obj):
        return obj.tickets.count()

    def get_meeting_requests_count(self, obj):
        return obj.meeting_requests.count()

    def get_procurement_count(self, obj):
        return obj.procurement_items.filter(is_long_lead=True).count()

    def get_reports_count(self, obj):
        return obj.progress_snapshots.count()

    def get_overall_progress(self, obj):
        return obj.overall_progress


class TransitionInputSerializer(serializers.Serializer):
    action = serializers.CharField(max_length=32)
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class MeetingTransitionInputSerializer(TransitionInputSerializer):
    response_note = serializers.CharField(required=False, allow_blank=True, default="")