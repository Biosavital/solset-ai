from django.core.management.base import BaseCommand
from core.models import Tenant, Role
from core.signals import DEFAULT_ROLES


class Command(BaseCommand):
    help = 'Create default EPC roles for all tenants'

    def handle(self, *args, **options):
        total = 0
        for tenant in Tenant.objects.all():
            for role_data in DEFAULT_ROLES:
                data = {k: v for k, v in role_data.items() if k != 'code'}
                _, created = Role.objects.get_or_create(
                    tenant=tenant,
                    code=role_data['code'],
                    defaults=data,
                )
                if created:
                    total += 1
            self.stdout.write(
                self.style.SUCCESS(f'✓ {tenant.name}: roles ready')
            )
        self.stdout.write(
            self.style.SUCCESS(f'Done. {total} new roles created.')
        )