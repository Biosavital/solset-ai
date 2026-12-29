from django.db import models
from django.conf import settings
import secrets

CODE_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'


class Lead(models.Model):
    STATUS_CHOICES = [
        ('new', 'جدید'),
        ('contacted', 'تماس گرفته'),
        ('qualified', 'واجد شرایط'),
        ('lost', 'از دست رفته'),
    ]

    tenant = models.ForeignKey(
        'core.Tenant', on_delete=models.CASCADE,
        null=True, blank=True,
        related_name='leads',
        verbose_name='فضای کاری',
    )
    code = models.CharField(
        max_length=40, blank=True, default='', db_index=True,
        verbose_name='کد سرنخ',
    )
    title = models.CharField(max_length=200, verbose_name='عنوان')
    contact_name = models.CharField(max_length=200, verbose_name='نام تماس')
    phone = models.CharField(max_length=20, verbose_name='موبایل')
    source = models.CharField(max_length=100, blank=True, verbose_name='منبع')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    notes = models.TextField(blank=True, verbose_name='یادداشت')
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='leads',
    )
    client = models.ForeignKey(
        'core.Client', on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='leads',
        verbose_name='کارفرما',
    )
    contract_number = models.CharField(
        max_length=100, blank=True, verbose_name='شماره قرارداد'
    )
    progress_percent = models.PositiveSmallIntegerField(
        default=0, verbose_name='درصد پیشرفت'
    )
    start_date = models.DateField(
        null=True, blank=True, verbose_name='تاریخ شروع'
    )
    end_date = models.DateField(
        null=True, blank=True, verbose_name='تاریخ پایان'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'سرنخ'
        verbose_name_plural = 'سرنخ‌ها'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.contact_name}"

    def save(self, *args, **kwargs):
        if not self.code:
            tenant_code = 'BRD'
            if self.tenant_id:
                from core.models import Tenant
                tc = Tenant.objects.filter(pk=self.tenant_id).values_list('code', flat=True).first()
                if tc:
                    tenant_code = tc
            for _ in range(10):
                suffix = ''.join(secrets.choice(CODE_ALPHABET) for _ in range(8))
                new_code = f"{tenant_code}-LD-{suffix}"
                if not Lead.objects.filter(code=new_code).exists():
                    self.code = new_code
                    break
        super().save(*args, **kwargs)


class Activity(models.Model):
    TYPE_CHOICES = [
        ('call', 'تماس تلفنی'),
        ('note', 'یادداشت'),
        ('meeting', 'جلسه'),
        ('email', 'ایمیل'),
        ('followup', 'پیگیری'),
    ]

    lead = models.ForeignKey(
        Lead, on_delete=models.CASCADE,
        related_name='activities',
        verbose_name='سرنخ',
    )
    activity_type = models.CharField(
        max_length=20, choices=TYPE_CHOICES, default='note',
        verbose_name='نوع فعالیت',
    )
    description = models.TextField(verbose_name='توضیحات')
    due_date = models.DateTimeField(
        null=True, blank=True,
        verbose_name='تاریخ سررسید',
    )
    is_done = models.BooleanField(default=False, verbose_name='انجام شده')
    is_visible_to_client = models.BooleanField(
        default=False, verbose_name='قابل مشاهده برای کارفرما'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='activities',
        verbose_name='ثبت‌کننده',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='زمان ثبت')

    class Meta:
        verbose_name = 'فعالیت'
        verbose_name_plural = 'فعالیت‌ها'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_activity_type_display()} - {self.lead.title}"


class ProjectLog(models.Model):
    LOG_TYPE_CHOICES = [
        ('correspondence', 'مکاتبه'),
        ('daily_report', 'گزارش روزانه'),
        ('event', 'رویداد'),
        ('meeting', 'جلسه'),
        ('decision', 'تصمیم'),
    ]

    lead = models.ForeignKey(
        Lead, on_delete=models.CASCADE,
        related_name='logs',
        verbose_name='پروژه',
    )
    log_type = models.CharField(
        max_length=20, choices=LOG_TYPE_CHOICES, default='event',
        verbose_name='نوع رویداد',
    )
    title = models.CharField(max_length=200, verbose_name='عنوان')
    description = models.TextField(verbose_name='توضیحات')
    log_date = models.DateField(verbose_name='تاریخ رویداد')
    file_url = models.URLField(
        blank=True, default='',
        verbose_name='لینک فایل (اختیاری)',
    )
    is_visible_to_client = models.BooleanField(
        default=True, verbose_name='قابل مشاهده برای کارفرما'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='project_logs',
        verbose_name='ثبت‌کننده',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'رویداد پروژه'
        verbose_name_plural = 'رویدادهای پروژه'
        ordering = ['-log_date', '-created_at']

    def __str__(self):
        return f"{self.get_log_type_display()} - {self.title}"