import os
import sys
from pathlib import Path

# Add backend dir to sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from core.models import User, Client
from django.contrib.auth import authenticate

print("=" * 70)
print("USER AUTH TEST — password='Solset@12345'")
print("=" * 70)
for u in User.objects.all():
    ok = authenticate(email=u.email, password="Solset@12345")
    mark = "OK " if ok else "FAIL"
    role_code = u.role.code if u.role else "-"
    print(f"  [{mark}] {u.email:40s} | role={role_code:18s} | super={u.is_superuser}")

print()
print("=" * 70)
print("CLIENT (Portal) — models separate from User")
print("=" * 70)
for c in Client.objects.all():
    token = c.setup_token[:40] if c.setup_token else "(none)"
    print(f"  [{c.id}] {c.company_name}")
    print(f"       email: {c.email}")
    print(f"       is_active: {c.is_active}")
    print(f"       setup_token: {token}")
    print(f"       setup_token_expires_at: {c.setup_token_expires_at}")

print()
print("=" * 70)
print("NEXT: Which login are you trying?")
print("=" * 70)
print("  /login         -> User JWT -> use admin@solset.local / Solset@12345")
print("  /portal/login  -> Client JWT -> needs setup_token (NOT password)")