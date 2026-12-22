from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class Tenant(models.Model):
    """فضای کاری — ساده در این مرحله"""
    name = models.CharField(max_length=200, verbose_name='نام شرکت')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'فضای کاری'
        verbose_name_plural = 'فضاهای کاری'

    def __str__(self):
        return self.name


class User(AbstractUser):
    """کاربر سفارشی — ایمیل به‌جای username"""
    email = models.EmailField(unique=True, verbose_name='ایمیل')
    phone = models.CharField(max_length=20, blank=True, verbose_name='موبایل')
    full_name = models.CharField(max_length=200, blank=True, verbose_name='نام کامل')
    tenant = models.ForeignKey(
        Tenant, on_delete=models.CASCADE,
        null=True, blank=True,
        related_name='users',
        verbose_name='فضای کاری',
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        verbose_name = 'کاربر'
        verbose_name_plural = 'کاربران'

    def __str__(self):
        return self.email
class Invitation(models.Model):
    tenant = models.ForeignKey(
        Tenant, on_delete=models.CASCADE,
        related_name='invitations',
        verbose_name='فضای کاری',
    )
    email = models.EmailField(verbose_name='ایمیل')
    code = models.CharField(max_length=64, unique=True, verbose_name='کد دعوت')
    invited_by = models.ForeignKey(
        User, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='sent_invitations',
    )
    is_accepted = models.BooleanField(default=False, verbose_name='پذیرفته شده')
    accepted_by = models.ForeignKey(
        User, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='accepted_invitation',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'دعوت‌نامه'
        verbose_name_plural = 'دعوت‌نامه‌ها'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.email} → {self.tenant.name}"

    @property
    def is_valid(self):
        if self.is_accepted:
            return False
        if self.expires_at and timezone.now() > self.expires_at:
            return False
        return True