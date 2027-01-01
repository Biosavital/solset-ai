from django.core.exceptions import ValidationError
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class Tenant(models.Model):
    name = models.CharField(max_length=200, verbose_name='نام شرکت')
    plan = models.ForeignKey(
        'core.Plan',
        on_delete=models.PROTECT,
        null=True, blank=True,
        related_name='tenants',
        verbose_name='پلن',
    )
    primary_color = models.CharField(
        max_length=7, default='#7F1734', verbose_name='رنگ اصلی'
    )
    logo_url = models.URLField(blank=True, default='', verbose_name='آدرس لوگو')
    tagline = models.CharField(
        max_length=200, blank=True, default='', verbose_name='شعار'
    )
    city = models.CharField(
        max_length=100, blank=True, default='', verbose_name='شهر'
    )
    latitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True,
        verbose_name='عرض جغرافیایی',
    )
    longitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True,
        verbose_name='طول جغرافیایی',
    )
    timezone = models.CharField(
        max_length=64, default='Asia/Tehran', verbose_name='منطقه زمانی',
    )
    code = models.CharField(
        max_length=10, blank=True, default='',
        verbose_name='پیشوند کد',
        help_text='پیشوند کد سرنخ‌ها مثل BRD'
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

    can_view_all_projects = models.BooleanField(default=True)
    can_create_project = models.BooleanField(default=False)
    can_edit_project = models.BooleanField(default=False)
    can_delete_project = models.BooleanField(default=False)
    can_communicate_with_client = models.BooleanField(default=False)
    can_invite_client = models.BooleanField(default=False)
    can_manage_users = models.BooleanField(default=False)
    can_manage_roles = models.BooleanField(default=False)
    can_view_audit_log = models.BooleanField(default=False)
    can_view_all_money = models.BooleanField(default=False)
    can_manage_commercial = models.BooleanField(default=False)

    home_view = models.CharField(
        max_length=32, default='general',
        choices=[
            ('executive', 'نمای مدیریت'),
            ('technical', 'حاکمیت فنی'),
            ('development', 'توسعه و مجوزها'),
            ('portfolio', 'پورتفوی طرح‌ها'),
            ('governance', 'حاکمیت پروژه'),
            ('planning', 'برنامه‌ریزی و کنترل'),
            ('delivery', 'فرماندهی پروژه'),
            ('site', 'نمای کارگاه'),
            ('design', 'میز طراحی'),
            ('procurement', 'قیف تدارکات'),
            ('quality', 'میز کیفیت'),
            ('hse', 'میز HSE'),
            ('finance', 'مالی'),
            ('crm', 'CRM'),
            ('general', 'کارهای من'),
            ('portal', 'پورتال کارفرما'),
        ],
        verbose_name='نمای پیش‌فرض داشبورد',
        help_text='Standard role home view (see core.role_catalog)',
    )

    is_system = models.BooleanField(default=False)
    order = models.IntegerField(default=0)

    class Meta:
        verbose_name = 'نقش'
        verbose_name_plural = 'نقش‌ها'
        unique_together = [('tenant', 'code')]
        ordering = ['order', 'name']

    def __str__(self):
        return f"{self.tenant.name} — {self.name}"


class User(AbstractUser):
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

    def clean(self):
        """Invariant: a user's role must belong to the user's own tenant."""
        super().clean()
        if self.role_id:
            role_tenant_id = getattr(self.role, 'tenant_id', None)
            if role_tenant_id != self.tenant_id:
                raise ValidationError({
                    'role': 'نقش انتخاب‌شده باید متعلق به همان فضای کاری کاربر باشد.',
                })


class Invitation(models.Model):
    tenant = models.ForeignKey(
        Tenant, on_delete=models.CASCADE,
        related_name='invitations',
    )
    email = models.EmailField()
    code = models.CharField(max_length=64, unique=True)
    invited_by = models.ForeignKey(
        User, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='sent_invitations',
    )
    is_accepted = models.BooleanField(default=False)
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
    usd_free = models.PositiveBigIntegerField(verbose_name='دلار بازار آزاد')
    usd_exchange = models.PositiveBigIntegerField(verbose_name='دلار مرکز مبادله')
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
    tenant = models.ForeignKey(
        Tenant, on_delete=models.CASCADE,
        related_name='clients',
    )
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128, blank=True)
    full_name = models.CharField(max_length=200)
    company_name = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    position = models.CharField(max_length=100, blank=True)
    avatar_url = models.URLField(blank=True, default='')
    is_active = models.BooleanField(default=True)
    email_verified = models.BooleanField(default=False)
    setup_token = models.CharField(max_length=64, blank=True, default='')
    setup_token_expires_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='created_clients',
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


class AuditLog(models.Model):
    ACTOR_TYPE_CHOICES = [
        ('user', 'کاربر تیم'),
        ('client', 'کارفرما'),
        ('system', 'سیستم'),
    ]
    ACTION_CHOICES = [
        ('login', 'ورود'),
        ('logout', 'خروج'),
        ('create', 'ساخت'),
        ('update', 'ویرایش'),
        ('delete', 'حذف'),
        ('view', 'مشاهده'),
        ('export', 'خروجی'),
        ('access_denied', 'دسترسی رد شد'),
    ]
    CLASSIFICATION_CHOICES = [
        ('public', 'عمومی'),
        ('internal', 'داخلی'),
        ('confidential', 'محرمانه'),
        ('restricted', 'محدود'),
    ]

    tenant = models.ForeignKey(
        Tenant, on_delete=models.CASCADE,
        null=True, blank=True,
        related_name='audit_logs',
    )
    actor_type = models.CharField(max_length=10, choices=ACTOR_TYPE_CHOICES)
    actor_id = models.IntegerField(null=True, blank=True)
    actor_email = models.CharField(max_length=200, blank=True)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    model_name = models.CharField(max_length=100, blank=True)
    object_id = models.BigIntegerField(null=True, blank=True)
    object_code = models.CharField(max_length=100, blank=True)
    classification = models.CharField(
        max_length=20, choices=CLASSIFICATION_CHOICES,
        default='internal',
    )
    changes = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'لاگ سیستم'
        verbose_name_plural = 'لاگ‌های سیستم'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['tenant', '-created_at']),
            models.Index(fields=['model_name', 'object_id']),
            models.Index(fields=['actor_type', 'actor_id']),
        ]

    def __str__(self):
        return f"{self.action} {self.model_name}#{self.object_id} by {self.actor_email}"



class Plan(models.Model):
    """پلن اشتراک — محدودیت‌های هر Tenant"""
    slug = models.SlugField(max_length=50, unique=True)
    name = models.CharField(max_length=100, verbose_name='نام پلن')
    description = models.TextField(blank=True, verbose_name='توضیحات')
    price_irr = models.BigIntegerField(default=0, verbose_name='قیمت (ریال/ماه)')
    is_active = models.BooleanField(default=True, verbose_name='فعال')
    sort_order = models.IntegerField(default=0, verbose_name='ترتیب نمایش')

    # محدودیت‌ها (None = نامحدود)
    max_users = models.IntegerField(null=True, blank=True, verbose_name='حداکثر کاربر')
    max_leads = models.IntegerField(null=True, blank=True, verbose_name='حداکثر سرنخ')
    max_quotes_per_month = models.IntegerField(null=True, blank=True, verbose_name='حداکثر پیش‌فاکتور/ماه')
    max_storage_mb = models.IntegerField(null=True, blank=True, verbose_name='حداکثر فضا (مگابایت)')

    # قابلیت‌ها
    features = models.JSONField(default=dict, blank=True, verbose_name='قابلیت‌ها')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sort_order', 'price_irr']
        verbose_name = 'پلن'
        verbose_name_plural = 'پلن‌ها'

    def __str__(self):
        return self.name