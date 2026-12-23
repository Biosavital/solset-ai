from datetime import timedelta
from django.utils import timezone
from django.db.models import Q
import secrets

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny, BasePermission
from rest_framework import status, generics, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.tokens import RefreshToken

from core.models import User, Tenant, Invitation, CurrencyRate, Role, Client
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
)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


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
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        u = self.request.user
        if u.tenant_id:
            return User.objects.filter(tenant_id=u.tenant_id).order_by('id')
        return User.objects.none()


class InvitationListCreateView(generics.ListCreateAPIView):
    serializer_class = InvitationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        u = self.request.user
        if u.tenant_id:
            return Invitation.objects.filter(tenant_id=u.tenant_id).order_by('-created_at')
        return Invitation.objects.none()

    def perform_create(self, serializer):
        user = self.request.user
        if not user.tenant_id:
            raise ValidationError('شما به هیچ فضای کاری متصل نیستید.')

        email = serializer.validated_data['email'].lower().strip()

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
    permission_classes = [IsAuthenticated]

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
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if not user.tenant:
            return Response(
                {'detail': 'شما به هیچ فضای کاری متصل نیستید.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(TenantBrandingSerializer(user.tenant).data)

    def patch(self, request):
        user = request.user
        if not user.tenant:
            return Response(
                {'detail': 'شما به هیچ فضای کاری متصل نیستید.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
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
        return bool(user.role and user.role.can_manage_roles)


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
        serializer.save(tenant=user.tenant)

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

        return Response({
            'access': tokens['access'],
            'refresh': tokens['refresh'],
            'client': ClientSelfSerializer(client).data,
        })


class PortalMeView(APIView):
    permission_classes = [IsClient]

    def get(self, request):
        return Response(ClientSelfSerializer(request._client).data)