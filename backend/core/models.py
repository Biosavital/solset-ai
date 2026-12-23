from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class Tenant(models.Model):
    name = models.CharField(max_length=200, verbose_name='نام شرکت')
    primary_color = models.CharField(
        max_length=7, default='#7F1734', verbose_name='رنگ اصلی'
    )
    logo_url = models.URLField(blank=True, default='', verbose_name='آدرس لوگو')
    tagline = models.CharField(
        max_length=200, blank=True, default='', verbose_name='شعار'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'فضای کاری'
        verbose_name_plural = 'فضاهای کاری'

    def __str__(self):
        return self.name


class Role(models.Model):
    tenant = models.ForeignKey(
        Tenant, on_delete=models.CASCADE,
        related_name='roles',
        verbose_name='فضای کاری',
    )
    name = models.CharField(max_length=100, verbose_name='نام نقش')
    code = models.SlugField(max_length=50, verbose_name='کد')
    description = models.TextField(blank=True, verbose_name='توضیحات')

    can_view_all_projects = models.BooleanField(
        default=True, verbose_name='مشاهده همه پروژه‌ها'
    )
    can_create_project = models.BooleanField(
        default=False, verbose_name='ساخت پروژه'
    )
    can_edit_project = models.BooleanField(
        default=False, verbose_name='ویرایش پروژه'
    )
    can_delete_project = models.BooleanField(
        default=False, verbose_name='حذف پروژه'
    )
    can_communicate_with_client = models.BooleanField(
        default=False, verbose_name='ارتباط با کارفرما'
    )
    can_invite_client = models.BooleanField(
        default=False, verbose_name='دعوت کارفرما'
    )
    can_manage_users = models.BooleanField(
        default=False, verbose_name='مدیریت کاربران'
    )
    can_manage_roles = models.BooleanField(
        default=False, verbose_name='مدیریت نقش‌ها'
    )
    can_view_audit_log = models.BooleanField(
        default=False, verbose_name='مشاهده لاگ'
    )
    can_view_all_money = models.BooleanField(
        default=False, verbose_name='مشاهده اطلاعات مالی'
    )

    is_system = models.BooleanField(default=False, verbose_name='سیستمی')
    order = models.IntegerField(default=0, verbose_name='ترتیب')

    class Meta:
        verbose_name = 'نقش'
        verbose_name_plural = 'نقش‌ها'
        unique_together = [('tenant', 'code')]
        ordering = ['order', 'name']

    def __str__(self):
        return f"{self.tenant.name} — {self.name}"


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
    role = models.ForeignKey(
        Role, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='users',
        verbose_name='نقش',
    )
    dashboard_widgets = models.JSONField(
        default=dict, blank=True,
        verbose_name='ویجت‌های داشبورد',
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


class CurrencyRate(models.Model):
    tenant = models.OneToOneField(
        Tenant, on_delete=models.CASCADE, related_name='currency_rate'
    )
    usd_free = models.PositiveBigIntegerField(
        verbose_name='دلار بازار آزاد (تومان)'
    )
    usd_exchange = models.PositiveBigIntegerField(
        verbose_name='دلار مرکز مبادله (تومان)'
    )
    updated_by = models.ForeignKey(
        User, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='currency_updates',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'نرخ ارز'
        verbose_name_plural = 'نرخ‌های ارز'

    def __str__(self):
        return f"{self.tenant.name} — {self.usd_free} / {self.usd_exchange}"

class Client(models.Model):
    """کارفرما — جدا از User (تیم)"""
    tenant = models.ForeignKey(
        Tenant, on_delete=models.CASCADE,
        related_name='clients',
        verbose_name='فضای کاری',
    )
    email = models.EmailField(unique=True, verbose_name='ایمیل')
    password = models.CharField(max_length=128, blank=True, verbose_name='رمز عبور')
    full_name = models.CharField(max_length=200, verbose_name='نام کامل')
    company_name = models.CharField(
        max_length=200, blank=True, verbose_name='نام شرکت'
    )
    phone = models.CharField(max_length=20, blank=True, verbose_name='موبایل')
    position = models.CharField(
        max_length=100, blank=True, verbose_name='سمت در شرکت کارفرما'
    )
    avatar_url = models.URLField(
        blank=True, default='', verbose_name='آدرس آواتار'
    )
    is_active = models.BooleanField(default=False, verbose_name='فعال')
    email_verified = models.BooleanField(default=False, verbose_name='ایمیل تأیید شده')
    setup_token = models.CharField(
        max_length=64, blank=True, default='',
        verbose_name='کد راه‌اندازی',
    )
    setup_token_expires_at = models.DateTimeField(
        null=True, blank=True, verbose_name='انقضای کد راه‌اندازی'
    )
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='created_clients',
        verbose_name='ساخته شده توسط',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    last_login_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'کارفرما'
        verbose_name_plural = 'کارفرماها'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.full_name} — {self.email}"

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False