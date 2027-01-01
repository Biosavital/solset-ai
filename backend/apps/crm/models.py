from decimal import Decimal

from django.db import models
from django.conf import settings
import secrets
import uuid

CODE_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'

QUALIFICATION_STATUS_CHOICES = [
    ("unassessed", "ارزیابی‌نشده"),
    ("eligible", "واجد شرایط"),
    ("ineligible", "غیرواجد شرایط"),
    ("needs_information", "نیازمند اطلاعات"),
]
PRIORITY_TIER_CHOICES = [
    ("high", "زیاد"),
    ("medium", "متوسط"),
    ("low", "کم"),
]
COMPLEXITY_TIER_CHOICES = [
    ("high", "زیاد"),
    ("medium", "متوسط"),
    ("low", "کم"),
]
TRACK_CHOICES = [
    ("fast", "مسیر سریع"),
    ("detailed", "مسیر تفصیلی"),
]


def generate_inquiry_reference():
    return f"INQ-{uuid.uuid4().hex[:8].upper()}"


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

    @property
    def reference_code(self):
        """BR-08-01: read-only alias for the persistent business reference."""
        return self.code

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


class PublicInquiry(models.Model):
    """Public opportunity intake, independent from Lead until conversion."""

    class IntakeMode(models.TextChoices):
        AGGREGATE = "aggregate", "تجمیعی"
        DETAILED = "detailed", "تفصیلی"

    class InstallationType(models.TextChoices):
        GROUND = "ground", "زمینی"
        ROOF = "roof", "پشت‌بام"
        OTHER = "other", "سایر"

    class ContractType(models.TextChoices):
        EPC = "epc", "EPC"
        EPC_F = "epc_f", "EPC-F"
        TURNKEY = "turnkey", "Turnkey"

    class FinancingType(models.TextChoices):
        SELF = "self", "خودتأمین"
        CROWD = "crowd", "جمع‌سپاری"
        LOAN = "loan", "تسهیلات"
        OTHER = "other", "سایر"

    class Status(models.TextChoices):
        NEW = "new", "جدید"
        TRIAGED = "triaged", "بررسی‌شده"
        AWAITING_INFO = "awaiting_info", "در انتظار اطلاعات"
        CONVERTED = "converted", "تبدیل‌شده"
        REJECTED = "rejected", "ردشده"
        SPAM = "spam", "اسپم"

    class Source(models.TextChoices):
        PUBLIC_FORM = "public_form", "فرم عمومی"
        REFERRAL = "referral", "معرفی"
        EVENT = "event", "رویداد"

    reference = models.CharField(
        max_length=20, unique=True, editable=False, blank=True, default="",
        verbose_name="کد پیگیری",
    )
    tenant = models.ForeignKey(
        "core.Tenant", on_delete=models.CASCADE,
        related_name="public_inquiries",
        verbose_name="فضای کاری",
    )
    intake_mode = models.CharField(
        max_length=16, choices=IntakeMode.choices, default=IntakeMode.AGGREGATE,
        verbose_name="حالت ورودی",
    )

    full_name = models.CharField(max_length=200, verbose_name="نام کامل")
    email = models.EmailField(verbose_name="ایمیل")
    phone = models.CharField(max_length=20, verbose_name="موبایل")
    company = models.CharField(max_length=200, blank=True, default="", verbose_name="شرکت")

    title = models.CharField(max_length=200, verbose_name="عنوان درخواست")
    description = models.TextField(blank=True, default="", verbose_name="توضیحات")
    capacity_per_unit_kw = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        verbose_name="ظرفیت هر واحد (kW)",
    )
    unit_count = models.PositiveIntegerField(verbose_name="تعداد واحد")
    total_capacity_kw = models.DecimalField(
        max_digits=14, decimal_places=2, verbose_name="ظرفیت کل (kW)",
    )
    site_count = models.PositiveIntegerField(verbose_name="تعداد سایت")
    province = models.CharField(max_length=100, blank=True, default="", verbose_name="استان")
    city = models.CharField(max_length=100, blank=True, default="", verbose_name="شهر")
    province_distribution = models.JSONField(
        default=dict, blank=True, verbose_name="پراکندگی استانی",
    )

    installation_type = models.CharField(
        max_length=16, choices=InstallationType.choices,
        verbose_name="نوع نصب",
    )
    contract_type = models.CharField(
        max_length=16, choices=ContractType.choices,
        verbose_name="نوع قرارداد",
    )
    financing_type = models.CharField(
        max_length=16, choices=FinancingType.choices,
        verbose_name="نوع تأمین مالی",
    )

    consent_given = models.BooleanField(default=False, verbose_name="رضایت داده شده")
    consent_version = models.CharField(
        max_length=50, blank=True, default="", verbose_name="نسخه رضایت‌نامه",
    )
    consent_at = models.DateTimeField(null=True, blank=True, verbose_name="زمان رضایت")
    consent_policy_url = models.CharField(
        max_length=255, blank=True, default="", verbose_name="نشانی سیاست حریم خصوصی",
    )

    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.NEW,
        db_index=True, verbose_name="وضعیت",
    )
    source = models.CharField(
        max_length=20, choices=Source.choices, default=Source.PUBLIC_FORM,
        db_index=True, verbose_name="منبع",
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="assigned_inquiries",
        verbose_name="مسئول پیگیری",
    )
    admin_notes = models.TextField(blank=True, default="", verbose_name="یادداشت داخلی")

    # DEV-06: latest qualification snapshot (history lives in QualificationAssessment)
    qualification_status = models.CharField(
        max_length=24, choices=QUALIFICATION_STATUS_CHOICES,
        default="unassessed", db_index=True, verbose_name="وضعیت ارزیابی",
    )
    priority_score = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("0.00"),
        verbose_name="امتیاز اولویت",
    )
    priority_tier = models.CharField(
        max_length=10, choices=PRIORITY_TIER_CHOICES, blank=True, default="",
        db_index=True, verbose_name="سطح اولویت",
    )
    complexity_score = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("0.00"),
        verbose_name="امتیاز پیچیدگی",
    )
    complexity_tier = models.CharField(
        max_length=10, choices=COMPLEXITY_TIER_CHOICES, blank=True, default="",
        db_index=True, verbose_name="سطح پیچیدگی",
    )
    track = models.CharField(
        max_length=10, choices=TRACK_CHOICES, blank=True, default="",
        db_index=True, verbose_name="مسیر ارزیابی",
    )
    ruleset_version = models.PositiveIntegerField(
        null=True, blank=True, verbose_name="نسخه قواعد",
    )
    assessed_at = models.DateTimeField(null=True, blank=True, verbose_name="زمان ارزیابی")
    assessed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="assessed_inquiries",
        verbose_name="ارزیاب",
    )
    assigned_at = models.DateTimeField(null=True, blank=True, verbose_name="زمان تخصیص")
    sla_due_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name="موعد SLA")
    awaiting_info_at = models.DateTimeField(null=True, blank=True, verbose_name="زمان انتظار اطلاعات")
    info_request_note = models.TextField(blank=True, default="", verbose_name="یادداشت درخواست اطلاعات")
    info_requested_fields = models.JSONField(
        default=list, blank=True, verbose_name="فیلدهای درخواست اطلاعات",
    )

    converted_lead = models.ForeignKey(
        "crm.Lead", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="source_inquiries",
        verbose_name="سرنخ تبدیل‌شده",
    )
    converted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="converted_inquiries",
        verbose_name="تبدیل‌کننده",
    )
    converted_at = models.DateTimeField(null=True, blank=True, verbose_name="زمان تبدیل")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "درخواست عمومی"
        verbose_name_plural = "درخواست‌های عمومی"
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["tenant", "status"],
                name="crm_pubin_tnt_status_idx",
            ),
            models.Index(
                fields=["tenant", "created_at"],
                name="crm_pubin_tnt_created_idx",
            ),
        ]

    def __str__(self):
        return f"{self.reference} — {self.title}"

    def save(self, *args, **kwargs):
        if not self.reference:
            for _ in range(10):
                reference = generate_inquiry_reference()
                if not PublicInquiry.objects.filter(reference=reference).exists():
                    self.reference = reference
                    break
        super().save(*args, **kwargs)


class InquirySite(models.Model):
    """One physical site for a detailed-mode PublicInquiry."""

    inquiry = models.ForeignKey(
        PublicInquiry, on_delete=models.CASCADE,
        related_name="sites", verbose_name="درخواست",
    )
    name = models.CharField(max_length=200, blank=True, default="", verbose_name="نام سایت")
    province = models.CharField(max_length=100, verbose_name="استان")
    city = models.CharField(max_length=100, verbose_name="شهر")
    address = models.CharField(max_length=300, blank=True, default="", verbose_name="نشانی")
    latitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True,
        verbose_name="عرض جغرافیایی",
    )
    longitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True,
        verbose_name="طول جغرافیایی",
    )
    unit_count = models.PositiveIntegerField(default=1, verbose_name="تعداد واحد")
    capacity_per_unit_kw = models.DecimalField(
        max_digits=12, decimal_places=2, verbose_name="ظرفیت هر واحد (kW)",
    )
    installation_type = models.CharField(
        max_length=16, choices=PublicInquiry.InstallationType.choices,
        blank=True, default="", verbose_name="نوع نصب",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "سایت درخواست"
        verbose_name_plural = "سایت‌های درخواست"
        ordering = ["id"]

    def __str__(self):
        return f"{self.inquiry.reference} — {self.province}/{self.city}"

    @property
    def total_capacity_kw(self):
        return self.capacity_per_unit_kw * self.unit_count


class QualificationRuleSet(models.Model):
    """Global, versioned qualification rules. Rows are immutable snapshots."""

    version = models.PositiveIntegerField(unique=True, verbose_name="نسخه")
    name = models.CharField(max_length=100, blank=True, default="", verbose_name="نام")
    config = models.JSONField(default=dict, verbose_name="پیکربندی")
    is_active = models.BooleanField(default=True, db_index=True, verbose_name="فعال")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="qualification_rulesets",
        verbose_name="ثبت‌کننده",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "مجموعه قواعد ارزیابی"
        verbose_name_plural = "مجموعه‌های قواعد ارزیابی"
        ordering = ["-version"]
        constraints = [
            models.UniqueConstraint(
                fields=["is_active"],
                condition=models.Q(is_active=True),
                name="crm_one_active_qual_ruleset",
            ),
        ]

    def __str__(self):
        return f"v{self.version}" + (" (active)" if self.is_active else "")


class QualificationAssessment(models.Model):
    """Immutable result of one qualification evaluation run."""

    class EligibilityStatus(models.TextChoices):
        ELIGIBLE = "eligible", "واجد شرایط"
        INELIGIBLE = "ineligible", "غیرواجد شرایط"
        NEEDS_INFORMATION = "needs_information", "نیازمند اطلاعات"

    inquiry = models.ForeignKey(
        PublicInquiry, on_delete=models.CASCADE,
        related_name="assessments", verbose_name="درخواست",
    )
    ruleset = models.ForeignKey(
        QualificationRuleSet, on_delete=models.PROTECT,
        related_name="assessments", verbose_name="مجموعه قواعد",
    )
    ruleset_version = models.PositiveIntegerField(verbose_name="نسخه قواعد")
    eligibility_status = models.CharField(
        max_length=24, choices=EligibilityStatus.choices,
        verbose_name="وضعیت صلاحیت",
    )
    eligible = models.BooleanField(default=False, verbose_name="واجد شرایط")
    gates = models.JSONField(default=list, verbose_name="نتیجه گیت‌ها")
    missing_fields = models.JSONField(default=list, verbose_name="فیلدهای ناقص")
    priority_score = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("0.00"),
        verbose_name="امتیاز اولویت",
    )
    priority_tier = models.CharField(
        max_length=10, choices=PRIORITY_TIER_CHOICES, blank=True, default="",
        verbose_name="سطح اولویت",
    )
    priority_breakdown = models.JSONField(default=dict, verbose_name="جزئیات اولویت")
    complexity_score = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("0.00"),
        verbose_name="امتیاز پیچیدگی",
    )
    complexity_tier = models.CharField(
        max_length=10, choices=COMPLEXITY_TIER_CHOICES, blank=True, default="",
        verbose_name="سطح پیچیدگی",
    )
    complexity_breakdown = models.JSONField(default=dict, verbose_name="جزئیات پیچیدگی")
    track = models.CharField(
        max_length=10, choices=TRACK_CHOICES, blank=True, default="",
        verbose_name="مسیر",
    )
    track_auto = models.CharField(
        max_length=10, choices=TRACK_CHOICES, blank=True, default="",
        verbose_name="مسیر خودکار",
    )
    track_reason = models.CharField(
        max_length=24, blank=True, default="", verbose_name="دلیل مسیر",
    )
    requires_human_review = models.BooleanField(
        default=False, verbose_name="نیازمند بررسی انسانی",
    )
    notes = models.TextField(blank=True, default="", verbose_name="یادداشت ارزیاب")
    assessed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="qualification_assessments",
        verbose_name="ارزیاب",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "ارزیابی صلاحیت"
        verbose_name_plural = "ارزیابی‌های صلاحیت"
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(
                fields=["inquiry", "-created_at"],
                name="crm_qual_assess_inq_idx",
            ),
        ]

    def __str__(self):
        return f"{self.inquiry.reference} v{self.ruleset_version} — {self.eligibility_status}"