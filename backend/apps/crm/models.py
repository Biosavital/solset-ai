from django.db import models
from django.conf import settings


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