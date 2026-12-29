import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from core.models import Tenant, Plan
from apps.crm.models import Lead

print("=" * 70)
print("TENANTS AND PLANS")
print("=" * 70)
for t in Tenant.objects.all():
    plan_name = t.plan.name if t.plan else "(none)"
    max_leads = t.plan.max_leads if t.plan else "unlimited"
    lead_count = Lead.objects.filter(tenant=t).count()
    if t.plan and t.plan.max_leads is not None:
        remaining = t.plan.max_leads - lead_count
    else:
        remaining = "unlimited"
    print(f"  Tenant: {t.code} ({t.name})")
    print(f"    Plan:       {plan_name}")
    print(f"    max_leads:  {max_leads}")
    print(f"    Current:    {lead_count}")
    print(f"    Remaining:  {remaining}")
    print()

print("=" * 70)
print("AVAILABLE PLANS")
print("=" * 70)
for p in Plan.objects.all():
    print(f"  {p.slug:12s} | {p.name:15s} | max_leads={p.max_leads} | max_users={p.max_users}")