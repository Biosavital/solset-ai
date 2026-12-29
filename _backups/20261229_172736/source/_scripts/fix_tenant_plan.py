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

tenant = Tenant.objects.get(code="BRD")
pro_plan = Plan.objects.get(slug="pro")
tenant.plan = pro_plan
tenant.save(update_fields=["plan"])
print(f"✓ BRD -> {pro_plan.name} (max_leads={pro_plan.max_leads})")