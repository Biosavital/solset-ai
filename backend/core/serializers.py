from rest_framework import serializers
from django.utils import timezone
import uuid

from core.models import User, Tenant, Invitation, CurrencyRate, Role, Client, AuditLog


class UserSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(
        source='tenant.name', read_only=True, allow_null=True
    )
    role_code = serializers.SerializerMethodField()
    role_name = serializers.SerializerMethodField()
    role_home = serializers.SerializerMethodField()
    role_description = serializers.SerializerMethodField()
    role_permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'email', 'username', 'full_name', 'phone',
            'is_superuser', 'tenant', 'tenant_name',
            'dashboard_widgets',
            'role', 'role_code', 'role_name', 'role_home', 'role_description',
            'role_permissions',
        ]

    def get_role_code(self, obj):
        return obj.role.code if obj.role else None

    def get_role_name(self, obj):
        return obj.role.name if obj.role else None

    def get_role_home(self, obj):
        if obj.role:
            return obj.role.home_view
        return 'executive' if obj.is_superuser else 'general'

    def get_role_description(self, obj):
        return obj.role.description if obj.role else ''

    def get_role_permissions(self, obj):
        if not obj.role:
            return {}
        r = obj.role
        return {
            'can_view_all_projects': r.can_view_all_projects,
            'can_create_project': r.can_create_project,
            'can_edit_project': r.can_edit_project,
            'can_delete_project': r.can_delete_project,
            'can_communicate_with_client': r.can_communicate_with_client,
            'can_invite_client': r.can_invite_client,
            'can_manage_users': r.can_manage_users,
            'can_manage_roles': r.can_manage_roles,
            'can_view_audit_log': r.can_view_audit_log,
            'can_view_all_money': r.can_view_all_money,
            'can_manage_commercial': r.can_manage_commercial,
        }


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    tenant_name = serializers.CharField(
        write_only=True, required=False, allow_blank=True
    )
    invite_code = serializers.CharField(
        write_only=True, required=False, allow_blank=True
    )

    class Meta:
        model = User
        fields = ['email', 'full_name', 'password', 'tenant_name', 'invite_code']

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('این ایمیل قبلاً ثبت شده است.')
        return value

    def validate(self, attrs):
        invite_code = (attrs.get('invite_code') or '').strip()
        if invite_code:
            try:
                inv = Invitation.objects.get(code=invite_code)
            except Invitation.DoesNotExist:
                raise serializers.ValidationError(
                    {'invite_code': 'کد دعوت نامعتبر است.'}
                )
            if not inv.is_valid:
                raise serializers.ValidationError(
                    {'invite_code': 'این دعوت‌نامه منقضی یا استفاده شده است.'}
                )
            if inv.email.lower() != attrs['email'].lower():
                raise serializers.ValidationError(
                    {'email': 'ایمیل با دعوت‌نامه مطابقت ندارد.'}
                )
            attrs['_invitation'] = inv
        return attrs

    def create(self, validated_data):
        tenant_name = (validated_data.pop('tenant_name', '') or '').strip()
        validated_data.pop('invite_code', None)
        password = validated_data.pop('password')
        invitation = validated_data.pop('_invitation', None)

        if invitation:
            tenant = invitation.tenant
        else:
            if not tenant_name:
                tenant_name = f"Workspace {validated_data['email']}"
            tenant = Tenant.objects.create(name=tenant_name)

        base = validated_data['email'].split('@')[0][:30]
        username = f"{base}_{uuid.uuid4().hex[:6]}"

        user = User.objects.create_user(
            username=username,
            password=password,
            tenant=tenant,
            **validated_data,
        )

        # مؤسس Tenant تازه = ceo
        if not invitation:
            from core.models import Role
            ceo = Role.objects.filter(tenant=tenant, code='ceo').first()
            if ceo:
                user.role = ceo
                user.save(update_fields=['role'])

        # پذیرش دعوت‌نامه (جدا از بلوک بالا)
        if invitation:
            invitation.is_accepted = True
            invitation.accepted_by = user
            invitation.accepted_at = timezone.now()
            invitation.save()

        return user
        if invitation:
            invitation.is_accepted = True
            invitation.accepted_by = user
            invitation.accepted_at = timezone.now()
            invitation.save()

        return user


class InvitationSerializer(serializers.ModelSerializer):
    invited_by_name = serializers.SerializerMethodField()
    tenant_name = serializers.CharField(source='tenant.name', read_only=True)
    status = serializers.SerializerMethodField()

    class Meta:
        model = Invitation
        fields = [
            'id', 'email', 'code', 'tenant', 'tenant_name',
            'invited_by', 'invited_by_name',
            'is_accepted', 'status',
            'created_at', 'accepted_at', 'expires_at',
        ]
        read_only_fields = [
            'id', 'code', 'tenant', 'invited_by',
            'is_accepted', 'accepted_by',
            'created_at', 'accepted_at',
        ]

    def get_invited_by_name(self, obj):
        if obj.invited_by:
            return obj.invited_by.full_name or obj.invited_by.email
        return 'نامشخص'

    def get_status(self, obj):
        if obj.is_accepted:
            return 'accepted'
        if obj.expires_at and obj.expires_at < timezone.now():
            return 'expired'
        return 'pending'


class ProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['full_name', 'phone']


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_current_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('رمز فعلی نادرست است.')
        return value


class RoleSerializer(serializers.ModelSerializer):
    user_count = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = [
            'id', 'name', 'code', 'description', 'home_view',
            'can_view_all_projects', 'can_create_project',
            'can_edit_project', 'can_delete_project',
            'can_communicate_with_client', 'can_invite_client',
            'can_manage_users', 'can_manage_roles',
            'can_view_audit_log', 'can_view_all_money',
            'can_manage_commercial',
            'is_system', 'order', 'user_count',
        ]
        read_only_fields = ['id', 'is_system', 'user_count']

    def get_user_count(self, obj):
        return obj.users.count()


class TenantBrandingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = [
            'id', 'name', 'primary_color', 'logo_url', 'tagline', 'code',
            'city', 'latitude', 'longitude', 'timezone',
        ]
        read_only_fields = ['id', 'name']


class CurrencyRateSerializer(serializers.ModelSerializer):
    updated_by_name = serializers.SerializerMethodField()

    class Meta:
        model = CurrencyRate
        fields = [
            'usd_free', 'usd_exchange',
            'updated_by', 'updated_by_name', 'updated_at',
        ]
        read_only_fields = ['updated_by', 'updated_at']

    def get_updated_by_name(self, obj):
        if obj.updated_by:
            return obj.updated_by.full_name or obj.updated_by.email
        return '—'


# ===== Client (کارفرما) serializers =====


class ClientSelfSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source='tenant.name', read_only=True)
    tenant_code = serializers.CharField(source='tenant.code', read_only=True)

    class Meta:
        model = Client
        fields = [
            'id', 'email', 'full_name', 'company_name',
            'phone', 'position', 'avatar_url',
            'tenant_name', 'tenant_code',
        ]


class ClientLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        from django.contrib.auth.hashers import check_password

        email = attrs['email'].lower().strip()
        password = attrs['password']

        try:
            client = Client.objects.get(email__iexact=email)
        except Client.DoesNotExist:
            raise serializers.ValidationError('ایمیل یا رمز نادرست است.')

        if not check_password(password, client.password):
            raise serializers.ValidationError('ایمیل یا رمز نادرست است.')

        if not client.is_active:
            raise serializers.ValidationError('حساب شما فعال نیست.')

        attrs['client'] = client
        return attrs


class ClientAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = [
            'id', 'email', 'full_name', 'company_name',
            'phone', 'position', 'avatar_url',
            'is_active', 'email_verified',
            'created_at', 'last_login_at',
        ]
        read_only_fields = [
            'id', 'is_active', 'email_verified',
            'created_at', 'last_login_at',
        ]

    def validate_email(self, value):
        qs = Client.objects.filter(email__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                'این ایمیل قبلاً برای کارفرمای دیگری ثبت شده است.'
            )
        return value


class ClientSetupSerializer(serializers.Serializer):
    token = serializers.CharField()
    password = serializers.CharField(write_only=True, min_length=8)


# ===== AuditLog =====


class AuditLogSerializer(serializers.ModelSerializer):
    action_display = serializers.CharField(
        source='get_action_display', read_only=True
    )
    actor_type_display = serializers.CharField(
        source='get_actor_type_display', read_only=True
    )
    classification_display = serializers.CharField(
        source='get_classification_display', read_only=True
    )

    class Meta:
        model = AuditLog
        fields = [
            'id', 'tenant',
            'actor_type', 'actor_type_display',
            'actor_id', 'actor_email',
            'action', 'action_display',
            'model_name', 'object_id', 'object_code',
            'classification', 'classification_display',
            'changes', 'ip_address', 'user_agent',
            'created_at',
        ]
        read_only_fields = fields