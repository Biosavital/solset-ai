from django.core.management.base import BaseCommand
from core.models import Tenant
from core.role_catalog import ensure_standard_roles


class Command(BaseCommand):
    help = 'Create/update the standard role catalog for all tenants'

    def handle(self, *args, **options):
        for tenant in Tenant.objects.all():
            ensure_standard_roles(tenant)
            self.stdout.write(self.style.SUCCESS(f'OK {tenant.name}: standard roles ready'))
        self.stdout.write(self.style.SUCCESS('Done.'))
