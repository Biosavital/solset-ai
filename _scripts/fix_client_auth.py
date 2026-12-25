"""
Set password + email on Client(id=2, PetroTechSan) for portal login.
Run from: D:\\solset-ir\\source\\backend
    .venv\\Scripts\\python.exe fix_client_auth.py
"""
import os
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import django
django.setup()

from django.contrib.auth.hashers import make_password, check_password
from core.models import Client

PASSWORD = "admin@1405"
EMAIL = "Client@solsel.local"

c = Client.objects.filter(company_name__icontains="PetroTechSan").first()
if not c:
    raise SystemExit("PetroTechSan client not found")

print("BEFORE:")
print("  id:        ", c.id)
print("  email:     ", c.email)
print("  company:   ", c.company_name)
print("  is_active: ", c.is_active)
print("  password:  ", "SET" if c.password else "EMPTY")
print()

# Update email
c.email = EMAIL

# Set password
if hasattr(c, "set_password"):
    c.set_password(PASSWORD)
    print("password: via set_password()")
else:
    c.password = make_password(PASSWORD)
    print("password: via make_password()")

# Activate
if not c.is_active:
    c.is_active = True
    print("activated")

if hasattr(c, "email_verified"):
    c.email_verified = True

c.save()

# Verify
if hasattr(c, "check_password"):
    ok = c.check_password(PASSWORD)
else:
    ok = check_password(PASSWORD, c.password)

print()
print("AFTER:")
print("  id:        ", c.id)
print("  email:     ", c.email)
print("  is_active: ", c.is_active)
print("  check_password:", ok)
print()
print("=" * 55)
print("NEXT: test endpoint (urllib)")
print("=" * 55)

import urllib.request
import urllib.error
import json

data = json.dumps({"email": EMAIL, "password": PASSWORD}).encode()
req = urllib.request.Request(
    "http://localhost:8000/api/client/token/",
    data=data,
    headers={"Content-Type": "application/json"},
    method="POST",
)

try:
    r = urllib.request.urlopen(req)
    print("status:", r.status)
    body = r.read().decode()
    print("body:", body[:300])
except urllib.error.HTTPError as e:
    print("status:", e.code)
    print("body:", e.read().decode()[:300])
except Exception as e:
    print("ERROR:", type(e).__name__, e)