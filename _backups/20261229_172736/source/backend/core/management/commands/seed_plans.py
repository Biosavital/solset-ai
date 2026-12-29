from django.core.management.base import BaseCommand
from core.models import Plan


class Command(BaseCommand):
    help = 'ایجاد پلن‌های پیش‌فرض Solset-IR'

    def handle(self, *args, **options):
        plans = [
            {
                'slug': 'free',
                'name': 'رایگان',
                'description': 'برای شروع و تست',
                'price_irr': 0,
                'sort_order': 1,
                'max_users': 1,
                'max_leads': 10,
                'max_quotes_per_month': 5,
                'max_storage_mb': 100,
                'features': {
                    'design_2d': False,
                    'bom': False,
                    'pdf_export': False,
                    'client_portal': False,
                },
            },
            {
                'slug': 'starter',
                'name': 'شروع',
                'description': 'برای شرکت‌های کوچک',
                'price_irr': 5_000_000,
                'sort_order': 2,
                'max_users': 5,
                'max_leads': None,
                'max_quotes_per_month': 50,
                'max_storage_mb': 1000,
                'features': {
                    'design_2d': True,
                    'bom': True,
                    'pdf_export': True,
                    'client_portal': False,
                },
            },
            {
                'slug': 'pro',
                'name': 'حرفه‌ای',
                'description': 'برای شرکت‌های EPC',
                'price_irr': 15_000_000,
                'sort_order': 3,
                'max_users': 25,
                'max_leads': None,
                'max_quotes_per_month': None,
                'max_storage_mb': 10_000,
                'features': {
                    'design_2d': True,
                    'design_3d': True,
                    'bom': True,
                    'pdf_export': True,
                    'client_portal': True,
                },
            },
            {
                'slug': 'enterprise',
                'name': 'سازمانی',
                'description': 'برای شرکت‌های بزرگ — نصب On-Prem',
                'price_irr': 0,
                'sort_order': 4,
                'max_users': None,
                'max_leads': None,
                'max_quotes_per_month': None,
                'max_storage_mb': None,
                'features': {
                    'design_2d': True,
                    'design_3d': True,
                    'bom': True,
                    'pdf_export': True,
                    'client_portal': True,
                    'on_prem': True,
                },
            },
        ]

        for p in plans:
            obj, created = Plan.objects.update_or_create(
                slug=p['slug'], defaults=p
            )
            status = 'ایجاد' if created else 'به‌روزرسانی'
            self.stdout.write(f"{status}: {obj.name} ({obj.slug})")

        self.stdout.write(self.style.SUCCESS('✅ پلن‌ها آماده شدند'))