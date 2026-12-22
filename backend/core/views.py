from core.models import User, Invitation
from datetime import timedelta
from django.utils import timezone
from django.db.models import Q
import secrets

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import status, generics
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.tokens import RefreshToken

from core.serializers import (
    UserSerializer,
    RegisterSerializer,
    InvitationSerializer,
    ProfileUpdateSerializer,
    ChangePasswordSerializer,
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