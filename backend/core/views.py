from datetime import timedelta
from django.utils import timezone
from django.db.models import Q
import secrets

from rest_framework import serializers as drf_serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny, BasePermission
from rest_framework import status, generics, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.decorators import action

from core.models import User, Tenant, Invitation, CurrencyRate, Role, Client, AuditLog

from apps.crm.models import Lead, Activity, ProjectLog
from apps.crm.serializers import (
    PortalLeadSerializer,
    PortalActivitySerializer,
    PortalProjectLogSerializer,
)

from core.audit import log_audit
from core.client_auth import create_client_tokens, IsClient
from core.serializers import (
    UserSerializer,
    RegisterSerializer,
    InvitationSerializer,
    ProfileUpdateSerializer,
    ChangePasswordSerializer,
    TenantBrandingSerializer,
    CurrencyRateSerializer,
    RoleSerializer,
    ClientLoginSerializer,
    ClientSelfSerializer,
    ClientAdminSerializer,
    ClientSetupSerializer,
    AuditLogSerializer,
)


def _role_perm(user, attr):
    """سوپریوزر همیشه مجاز؛ کاربر بدون نقش → رد."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if getattr(user, "is_superuser", False):
        return True
    role = getattr(user, "role", None)
    if role is None:
        return False    # ← fail-closed
    return bool(getattr(role, attr, False))


class _RolePermission(BasePermission):
    attr = None

    def has_permission(self, request, view):
        return _role_perm(getattr(request, "user", None), self.attr)


class CanManageUsers(_RolePermission):
    attr = "can_manage_users"


class CanManageRolesPermission(_RolePermission):
    attr = "can_manage_roles"


class CanViewAllMoney(_RolePermission):
    attr = "can_view_all_money"



class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class MeOverviewView(APIView):
    """Role-aware dashboard overview (single request, permission-filtered)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from core.overview import build_overview
        return Response(build_overview(request.user))


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class TeamMembersView(generics.ListAPIView):
    serializer_class = UserSerializer
    permission_classes = [CanManageUsers]

    def get_queryset(self):
        u = self.request.user
        if u.tenant_id:
            return User.objects.filter(tenant_id=u.tenant_id).order_by('id')
        return User.objects.none()


class InvitationListCreateView(generics.ListCreateAPIView):
    serializer_class = InvitationSerializer
    permission_classes = [CanManageUsers]

    def get_queryset(self):
        u = self.request.user
        if u.tenant_id:
            return Invitation.objects.filter(tenant_id=u.tenant_id).order_by('-created_at')
        return Invitation.objects.none()

    def perform_create(self, serializer):
        user = self.request.user
        if not user.tenant_id:
            raise ValidationError('شما به هیچ فضای کاری متصل نیستید.')

        # چک محدودیت پلن
        from core.plans import check_invitation_limit
        from rest_framework.exceptions import PermissionDenied
        allowed, msg = check_invitation_limit(user.tenant)
        if not allowed:
            raise PermissionDenied(msg)

        email = serializer.validated_data['email'].lower().strip()
        # ... بقیه کد بدون تغییر

        if User.objects.filter(email__iexact=email, tenant_id=user.tenant_id).exists():
            raise ValidationError({'email': 'این کاربر قبلاً عضو این فضای کاری است.'})

        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError({'email': 'این ایمیل قبلاً در سامانه ثبت شده است.'})

        existing = Invitation.objects.filter(
            email__iexact=email,
            tenant_id=user.tenant_id,
            is_accepted=False,
        ).filter(
            Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
        ).first()
        if existing:
            raise ValidationError({'email': 'دعوت‌نامه فعالی برای این ایمیل وجود دارد.'})

        code = secrets.token_urlsafe(24)
        while Invitation.objects.filter(code=code).exists():
            code = secrets.token_urlsafe(24)

        serializer.save(
            tenant=user.tenant,
            invited_by=user,
            code=code,
            expires_at=timezone.now() + timedelta(days=7),
        )


class InvitationDetailView(generics.DestroyAPIView):
    permission_classes = [CanManageUsers]

    def get_queryset(self):
        u = self.request.user
        if u.tenant_id:
            return Invitation.objects.filter(tenant_id=u.tenant_id)
        return Invitation.objects.none()


class InvitationLookupView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        code = (request.query_params.get('code') or '').strip()
        if not code:
            return Response({'detail': 'کد دعوت ارسال نشده است.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            inv = Invitation.objects.select_related('tenant').get(code=code)
        except Invitation.DoesNotExist:
            return Response({'detail': 'کد دعوت یافت نشد.'}, status=status.HTTP_404_NOT_FOUND)

        if inv.is_accepted:
            return Response({'detail': 'این دعوت‌نامه قبلاً استفاده شده است.'}, status=status.HTTP_400_BAD_REQUEST)
        if inv.expires_at and inv.expires_at < timezone.now():
            return Response({'detail': 'این دعوت‌نامه منقضی شده است.'}, status=status.HTTP_400_BAD_REQUEST)

        return Response({
            'email': inv.email,
            'tenant_name': inv.tenant.name,
            'expires_at': inv.expires_at,
        })


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(
            request.user, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user).data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save()

        refresh = RefreshToken.for_user(user)
        return Response({
            'detail': 'رمز عبور با موفقیت تغییر کرد.',
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        })


class TenantBrandingView(APIView):
    """Tenant branding; GET is public for login pages with ``?tenant=CODE``."""

    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAuthenticated()]

    def get(self, request):
        user = request.user
        tenant = getattr(user, 'tenant', None) if user.is_authenticated else None
        if tenant is None:
            code = (request.query_params.get('tenant') or '').strip()
            if code:
                tenant = Tenant.objects.filter(code__iexact=code).first()
                if tenant is None:
                    return Response(
                        {'detail': 'فضای کاری یافت نشد.'},
                        status=status.HTTP_404_NOT_FOUND,
                    )
        if tenant is None:
            return Response(
                {'detail': 'شما به هیچ فضای کاری متصل نیستید.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(TenantBrandingSerializer(tenant).data)

    def patch(self, request):
        user = request.user
        if not user.tenant:
            return Response(
                {'detail': 'شما به هیچ فضای کاری متصل نیستید.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not _role_perm(user, 'can_manage_roles'):
            return Response({'detail': 'دسترسی کافی برای تغییر برندینگ ندارید.'}, status=status.HTTP_403_FORBIDDEN)
        serializer = TenantBrandingSerializer(
            user.tenant, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(TenantBrandingSerializer(user.tenant).data)


class CurrencyRateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if not user.tenant:
            return Response(
                {'detail': 'شما به هیچ فضای کاری متصل نیستید.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            rate = user.tenant.currency_rate
        except CurrencyRate.DoesNotExist:
            return Response({
                'usd_free': None,
                'usd_exchange': None,
                'updated_by': None,
                'updated_by_name': None,
                'updated_at': None,
            })
        return Response(CurrencyRateSerializer(rate).data)

    def put(self, request):
        user = request.user
        if not user.tenant:
            return Response(
                {'detail': 'شما به هیچ فضای کاری متصل نیستید.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not _role_perm(user, 'can_view_all_money'):
            return Response({'detail': 'دسترسی کافی برای ثبت نرخ ارز ندارید.'}, status=status.HTTP_403_FORBIDDEN)
        serializer = CurrencyRateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        rate, _ = CurrencyRate.objects.update_or_create(
            tenant=user.tenant,
            defaults={
                'usd_free': serializer.validated_data['usd_free'],
                'usd_exchange': serializer.validated_data['usd_exchange'],
                'updated_by': user,
            },
        )
        return Response(CurrencyRateSerializer(rate).data)


class UserWidgetsView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        widgets = request.data.get('dashboard_widgets')
        if not isinstance(widgets, dict):
            return Response(
                {'detail': 'فرمت نامعتبر است.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = request.user
        user.dashboard_widgets = widgets
        user.save()
        return Response(UserSerializer(user).data)


class IsRoleManager(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        return _role_perm(user, 'can_manage_roles')


class RoleViewSet(viewsets.ModelViewSet):
    serializer_class = RoleSerializer
    permission_classes = [IsRoleManager]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser and not user.tenant_id:
            return Role.objects.all()
        if user.tenant_id:
            return Role.objects.filter(tenant_id=user.tenant_id).order_by('order', 'name')
        return Role.objects.none()

    def perform_create(self, serializer):
        user = self.request.user
        if not user.tenant_id:
            raise ValidationError('شما به هیچ فضای کاری متصل نیستید.')
        code = secrets.token_urlsafe(32)
        while Client.objects.filter(setup_token=code).exists():
            code = secrets.token_urlsafe(32)

        serializer.save(
            tenant=user.tenant,
            created_by=user,
            password='',
            is_active=False,
            email_verified=False,
            setup_token=code,
            setup_token_expires_at=timezone.now() + timedelta(days=7),
        )

    def perform_destroy(self, instance):
        if instance.is_system:
            raise ValidationError('نقش‌های سیستمی قابل حذف نیستند.')
        instance.delete()


# ===== Client (کارفرما) endpoints =====


class ClientTokenObtainView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ClientLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        client = serializer.validated_data['client']

        tokens = create_client_tokens(client)
        client.last_login_at = timezone.now()
        client.save(update_fields=['last_login_at'])

        log_audit(
            request=request,
            action='login',
            model_name='Client',
            object_id=client.id,
            object_code=client.email,
            classification='internal',
            actor_type='client',
            actor_id=client.id,
            actor_email=client.email,
            tenant=client.tenant,
        )

        return Response({
            'access': tokens['access'],
            'refresh': tokens['refresh'],
            'client': ClientSelfSerializer(client).data,
        })


class PortalBrandingView(APIView):
    """Tenant branding for the client portal (client token)."""
    permission_classes = [IsClient]

    def get(self, request):
        client = request._client
        return Response(TenantBrandingSerializer(client.tenant).data)


class PortalMeView(APIView):
    permission_classes = [IsClient]

    def get(self, request):
        client = getattr(request, '_client', None)
        if client is None:
            return Response({'detail': 'این سرویس فقط برای توکن کارفرما است.'}, status=status.HTTP_403_FORBIDDEN)
        data = dict(ClientSelfSerializer(client).data)
        if client.tenant:
            data['tenant_branding'] = TenantBrandingSerializer(client.tenant).data
        else:
            data['tenant_branding'] = None
        return Response(data)

# ===== Client CRUD توسط admin + Setup flow =====


class IsClientManager(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        return bool(user.role and user.role.can_invite_client)


class ClientViewSet(viewsets.ModelViewSet):
    serializer_class = ClientAdminSerializer
    permission_classes = [IsClientManager]

    def get_queryset(self):
        user = self.request.user
        if not user.tenant_id:
            return Client.objects.none()
        return Client.objects.filter(
            tenant_id=user.tenant_id
        ).order_by('-created_at')

    def perform_create(self, serializer):
        user = self.request.user
        if not user.tenant_id:
            raise ValidationError('شما به هیچ فضای کاری متصل نیستید.')

        code = secrets.token_urlsafe(32)
        while Client.objects.filter(setup_token=code).exists():
            code = secrets.token_urlsafe(32)

        serializer.save(
            tenant=user.tenant,
            created_by=user,
            password='',
            is_active=False,
            email_verified=False,
            setup_token=code,
            setup_token_expires_at=timezone.now() + timedelta(days=7),
        )

    def create(self, request, *args, **kwargs):
        """setup_token فقط یک بار در پاسخ ساخت برمی‌گردد."""
        serializer = self.get_serializer(data=request.data)
        ...

    def create(self, request, *args, **kwargs):
        """ setup_token فقط یک بار در پاسخ ساخت برمی‌گردد."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        # Reload from DB — مقاوم‌تر از serializer.instance
        email = request.data.get('email')
        client = Client.objects.filter(email__iexact=email).first()

        data = dict(serializer.data)
        if client:
            data['setup_token'] = client.setup_token
            data['setup_token_expires_at'] = client.setup_token_expires_at
        headers = self.get_success_headers(serializer.data)
        return Response(data, status=status.HTTP_201_CREATED, headers=headers)
    
    def regenerate_setup_token(self, request, pk=None):
        """اگر ادمین توکن را گم کرد، دوباره بسازد."""
        client = self.get_object()
        if client.is_active:
            return Response(
                {'detail': 'این حساب قبلاً فعال شده است.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        code = secrets.token_urlsafe(32)
        while Client.objects.filter(setup_token=code).exists():
            code = secrets.token_urlsafe(32)
        client.setup_token = code
        client.setup_token_expires_at = timezone.now() + timedelta(days=7)
        client.save(update_fields=['setup_token', 'setup_token_expires_at'])
        return Response({
            'setup_token': code,
            'setup_token_expires_at': client.setup_token_expires_at,
        })
    
        serializer.save(
            tenant=user.tenant,
            created_by=user,
            password='',
            is_active=False,
            email_verified=False,
            setup_token=code,
            setup_token_expires_at=timezone.now() + timedelta(days=7),
        )


class ClientSetupVerifyView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        token = (request.query_params.get('token') or '').strip()
        if not token:
            return Response(
                {'detail': 'کد راه‌اندازی ارسال نشده است.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            client = Client.objects.get(setup_token=token)
        except Client.DoesNotExist:
            return Response(
                {'detail': 'کد راه‌اندازی نامعتبر است.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if client.is_active:
            return Response(
                {'detail': 'این حساب قبلاً فعال شده است.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if (
            client.setup_token_expires_at
            and client.setup_token_expires_at < timezone.now()
        ):
            return Response(
                {'detail': 'این کد راه‌اندازی منقضی شده است.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response({
            'email': client.email,
            'full_name': client.full_name,
            'company_name': client.company_name,
        })


class ClientSetupView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ClientSetupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        token = serializer.validated_data['token'].strip()
        password = serializer.validated_data['password']

        try:
            client = Client.objects.get(setup_token=token)
        except Client.DoesNotExist:
            return Response(
                {'detail': 'کد راه‌اندازی نامعتبر است.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if client.is_active:
            return Response(
                {'detail': 'این حساب قبلاً فعال شده است.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if (
            client.setup_token_expires_at
            and client.setup_token_expires_at < timezone.now()
        ):
            return Response(
                {'detail': 'این کد راه‌اندازی منقضی شده است.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        from django.contrib.auth.hashers import make_password

        client.password = make_password(password)
        client.is_active = True
        client.email_verified = True
        client.setup_token = ''
        client.setup_token_expires_at = None
        client.save()

        tokens = create_client_tokens(client)
        return Response({
            'detail': 'حساب شما فعال شد.',
            'access': tokens['access'],
            'refresh': tokens['refresh'],
            'client': ClientSelfSerializer(client).data,
        })


# ===== AuditLog =====


class IsAuditViewer(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        return bool(user.role and user.role.can_view_audit_log)


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuditViewer]

    def get_queryset(self):
        user = self.request.user
        if not user.tenant_id:
            return AuditLog.objects.none()
        qs = AuditLog.objects.filter(tenant_id=user.tenant_id)

        model_filter = self.request.query_params.get('model')
        if model_filter:
            qs = qs.filter(model_name=model_filter)

        action_filter = self.request.query_params.get('action')
        if action_filter:
            qs = qs.filter(action=action_filter)

        return qs.order_by('-created_at')


class UserTokenObtainPairView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            email = (request.data.get('email') or '').lower().strip()
            if email:
                try:
                    user = User.objects.get(email__iexact=email)
                    log_audit(
                        request=request,
                        action='login',
                        model_name='User',
                        object_id=user.id,
                        object_code=user.email,
                        classification='internal',
                        actor_type='user',
                        actor_id=user.id,
                        actor_email=user.email,
                        tenant=user.tenant,
                    )
                except User.DoesNotExist:
                    pass
        return response

class PortalLeadsView(generics.ListAPIView):
    """لیست پروژه‌های کارفرمای فعلی"""
    serializer_class = PortalLeadSerializer
    permission_classes = [IsClient]

    def get_queryset(self):
        client = getattr(self.request, '_client', None)
        if client is None:
            return Lead.objects.none()
        return Lead.objects.filter(client=client).order_by('-created_at')


class PortalLeadDetailView(generics.RetrieveAPIView):
    """جزئیات یک پروژه — با کد یکتا"""
    serializer_class = PortalLeadSerializer
    permission_classes = [IsClient]
    lookup_field = 'code'

    def get_queryset(self):
        client = getattr(self.request, '_client', None)
        if client is None:
            return Lead.objects.none()
        return Lead.objects.filter(client=client)


class PortalLeadActivitiesView(generics.ListAPIView):
    """فعالیت‌های قابل‌مشاهده برای کارفرما در یک پروژه"""
    serializer_class = PortalActivitySerializer
    permission_classes = [IsClient]

    def get_queryset(self):
        client = getattr(self.request, '_client', None)
        if client is None:
            return Activity.objects.none()
        code = self.kwargs['code']
        return Activity.objects.filter(
            lead__code=code,
            lead__client=client,
            is_visible_to_client=True,
        ).order_by('-created_at')

class PortalLeadLogsView(generics.ListAPIView):
    """رویدادها/مکاتبات قابل‌مشاهده برای کارفرما"""
    serializer_class = PortalProjectLogSerializer
    permission_classes = [IsClient]

    def get_queryset(self):
        client = getattr(self.request, '_client', None)
        if client is None:
            return ProjectLog.objects.none()
        code = self.kwargs['code']
        return ProjectLog.objects.filter(
            lead__code=code,
            lead__client=client,
            is_visible_to_client=True,
        ).order_by('-log_date', '-created_at')

from django.db.models import Count


class TenantSerializer(drf_serializers.ModelSerializer):
    users_count = drf_serializers.IntegerField(read_only=True)
    leads_count = drf_serializers.IntegerField(read_only=True)
    clients_count = drf_serializers.IntegerField(read_only=True)

    class Meta:
        model = Tenant
        fields = [
            'id', 'name', 'code',
            'users_count', 'leads_count', 'clients_count',
            'created_at',
        ]
        read_only_fields = fields


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_superuser
        )


class TenantViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TenantSerializer
    permission_classes = [IsSuperAdmin]

    def get_queryset(self):
        return Tenant.objects.annotate(
            users_count=Count('users', distinct=True),
            leads_count=Count('leads', distinct=True),
            clients_count=Count('clients', distinct=True),
        ).order_by('-created_at')

class OnlineUsersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from datetime import timedelta
        from django.utils import timezone
        since = timezone.now() - timedelta(minutes=15)

        tenant_id = getattr(request.user, 'tenant_id', None)
        if not tenant_id:
            return Response({'count': 0, 'emails': []})

        qs = AuditLog.objects.filter(
            created_at__gte=since,
            tenant_id=tenant_id,
        ).exclude(actor_email='')

        emails = list(qs.values_list('actor_email', flat=True).distinct())
        return Response({'count': len(emails), 'emails': emails})

class TeamMemberUpdateSerializer(drf_serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'full_name', 'role', 'is_active', 'tenant']
        read_only_fields = ['id', 'email', 'full_name', 'tenant']

    def validate_role(self, value):
        if value and self.instance and value.tenant_id != self.instance.tenant_id:
            raise drf_serializers.ValidationError('نقش باید متعلق به همان فضای کاری باشد.')
        return value


class TeamMemberDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = TeamMemberUpdateSerializer
    permission_classes = [IsRoleManager]

    def get_queryset(self):
        u = self.request.user
        if u.is_superuser and not u.tenant_id:
            return User.objects.all()
        if u.tenant_id:
            return User.objects.filter(tenant_id=u.tenant_id)
        return User.objects.none()