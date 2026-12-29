import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

import django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.conf import settings
from django.contrib.auth import authenticate
from django.db.models.signals import post_save, pre_save
from core.models import User

print("=" * 70)
print("AUTHENTICATION BACKENDS")
print("=" * 70)
backends = getattr(settings, "AUTHENTICATION_BACKENDS", ["django.contrib.auth.backends.ModelBackend"])
for b in backends:
    print(f"  - {b}")

print()
print("=" * 70)
print("USER DIAGNOSTIC — detail per user")
print("=" * 70)
for u in User.objects.all():
    check_pw = u.check_password("Solset@12345")
    auth = authenticate(email=u.email, password="Solset@12345")
    print(f"  {u.email}")
    print(f"    is_active:      {u.is_active}")
    print(f"    is_superuser:   {u.is_superuser}")
    print(f"    role:           {u.role.code if u.role else '-'}")
    print(f"    password_hash:  {u.password[:30]}...")
    print(f"    check_password: {check_pw}")
    print(f"    authenticate:   {'OK' if auth else 'FAIL'}")

print()
print("=" * 70)
print("POST_SAVE SIGNALS on User")
print("=" * 70)
try:
    signals = post_save._live_receivers(User)
    for receiver, _ in signals:
        print(f"  - {receiver}")
except Exception as e:
    print(f"  error: {e}")

print()
print("=" * 70)
print("PRE_SAVE SIGNALS on User")
print("=" * 70)
try:
    signals = pre_save._live_receivers(User)
    for receiver, _ in signals:
        print(f"  - {receiver}")
except Exception as e:
    print(f"  error: {e}")

print()
print("=" * 70)
print("FRESH RESET TEST — admin@solset.local")
print("=" * 70)
u = User.objects.get(email="admin@solset.local")
print(f"  BEFORE: check={u.check_password('Solset@12345')}")
u.set_password("Solset@12345")
u.is_active = True
u.save()
u.refresh_from_db()
print(f"  AFTER save: check={u.check_password('Solset@12345')}")
print(f"  AFTER save: is_active={u.is_active}")
auth = authenticate(email=u.email, password="Solset@12345")
print(f"  AFTER save: authenticate={'OK' if auth else 'FAIL'}")