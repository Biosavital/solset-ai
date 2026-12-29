from rest_framework import serializers
from apps.crm.models import Lead, Activity, ProjectLog


class LeadSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(
        source='tenant.name', read_only=True, allow_null=True
    )
    client_name = serializers.CharField(
        source='client.full_name', read_only=True, allow_null=True
    )

    class Meta:
        model = Lead
        fields = [
            'id', 'code', 'title', 'contact_name', 'phone',
            'source', 'status', 'notes', 'owner',
            'tenant', 'tenant_name',
            'client', 'client_name',
            'contract_number', 'progress_percent',
            'start_date', 'end_date',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'code', 'owner', 'tenant', 'created_at', 'updated_at',
        ]



class LeadCreateSerializer(serializers.ModelSerializer):
    """ثبت سرنخ: فقط فیلدهای ثبت سرنخ؛ قرارداد/درصد پیشرفت/تاریخ شروع و پایان در ایجاد پذیرفته نمی‌شوند."""
    class Meta:
        model = Lead
        fields = [
            'id', 'code', 'title', 'contact_name', 'phone',
            'source', 'status', 'notes',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'code', 'created_at', 'updated_at']


class ActivitySerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    activity_type_display = serializers.CharField(
        source='get_activity_type_display', read_only=True
    )
    lead_title = serializers.CharField(source='lead.title', read_only=True)

    class Meta:
        model = Activity
        fields = [
            'id', 'lead', 'lead_title',
            'activity_type', 'activity_type_display',
            'description', 'due_date', 'is_done',
            'is_visible_to_client',
            'created_by', 'created_by_name', 'created_at',
        ]
        read_only_fields = ['id', 'lead', 'created_by', 'created_at']

    def get_created_by_name(self, obj):
        if obj.created_by:
            return obj.created_by.full_name or obj.created_by.email
        return 'نامشخص'


class ProjectLogSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    log_type_display = serializers.CharField(
        source='get_log_type_display', read_only=True
    )

    class Meta:
        model = ProjectLog
        fields = [
            'id', 'lead', 'log_type', 'log_type_display',
            'title', 'description', 'log_date', 'file_url',
            'is_visible_to_client',
            'created_by', 'created_by_name',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'lead', 'created_by', 'created_at', 'updated_at']

    def get_created_by_name(self, obj):
        if obj.created_by:
            return obj.created_by.full_name or obj.created_by.email
        return 'نامشخص'


# ===== Portal serializers =====


class PortalLeadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lead
        fields = [
            'id', 'code', 'title',
            'contract_number', 'progress_percent',
            'start_date', 'end_date',
            'status', 'created_at', 'updated_at',
        ]
        read_only_fields = fields


class PortalActivitySerializer(serializers.ModelSerializer):
    activity_type_display = serializers.CharField(
        source='get_activity_type_display', read_only=True
    )

    class Meta:
        model = Activity
        fields = [
            'id', 'activity_type', 'activity_type_display',
            'description', 'due_date', 'is_done', 'created_at',
        ]
        read_only_fields = fields


class PortalProjectLogSerializer(serializers.ModelSerializer):
    log_type_display = serializers.CharField(
        source='get_log_type_display', read_only=True
    )

    class Meta:
        model = ProjectLog
        fields = [
            'id', 'log_type', 'log_type_display',
            'title', 'description', 'log_date', 'file_url',
            'created_at',
        ]
        read_only_fields = fields