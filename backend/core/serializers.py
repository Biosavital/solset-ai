from rest_framework import serializers
from django.utils import timezone
from core.models import User, Tenant, Invitation
import uuid


class UserSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source='tenant.name', read_only=True, allow_null=True)

    class Meta:
        model = User
        fields = [
            'id', 'email', 'username', 'full_name', 'phone',
            'is_superuser', 'tenant', 'tenant_name',
        ]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    tenant_name = serializers.CharField(write_only=True, required=False, allow_blank=True)
    invite_code = serializers.CharField(write_only=True, required=False, allow_blank=True)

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
                raise serializers.ValidationError({'invite_code': 'کد دعوت نامعتبر است.'})
            if not inv.is_valid:
                raise serializers.ValidationError({'invite_code': 'این دعوت‌نامه منقضی یا استفاده شده است.'})
            if inv.email.lower() != attrs['email'].lower():
                raise serializers.ValidationError({'email': 'ایمیل با دعوت‌نامه مطابقت ندارد.'})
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