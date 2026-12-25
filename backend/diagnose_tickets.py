"""
Diagnose tickets — where they are, why they don't show.
Run from: D:\\solset-ir\\source\\backend
    .venv\\Scripts\\python.exe diagnose_tickets.py
"""
import os
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import django
django.setup()

from apps.projects.models import Ticket, Project
from core.models import Client

print("=" * 60)
print("TICKET DIAGNOSTIC")
print("=" * 60)
print()

print("1) Ticket count in DB:", Ticket.objects.count())
print()

print("2) All tickets:")
if Ticket.objects.count() == 0:
    print("   (NONE — ticket POST from portal failed, or user didn't submit)")
else:
    for t in Ticket.objects.all().order_by("-id")[:20]:
        print(f"   #{t.id}")
        print(f"     source:           {t.source}")
        print(f"     project:          {t.project.code}")
        print(f"     subject:          {t.subject[:60]}")
        print(f"     body:             {(t.body[:40] + '...') if t.body else '(empty)'}")
        print(f"     created_by (User): {t.created_by_id} ({t.created_by.email if t.created_by_id else '-'})")
        print(f"     created_by_client: {t.created_by_client_id} ({t.created_by_client.email if t.created_by_client_id else '-'})")
        print(f"     status:           {t.status}")
        print(f"     created_at:       {t.created_at}")
        print()

print("3) Client count:", Client.objects.count())
for c in Client.objects.all()[:5]:
    print(f"   #{c.id}  {c.email}  |  {c.company_name}  |  is_active={c.is_active}")
print()

p = Project.objects.get(code="DSP")
print("4) Project DSP — tickets total:", p.tickets.count())
print("   (internal view uses project.tickets.all())")
print()

print("5) Project DSP — client-source tickets:")
client_tickets = p.tickets.filter(source="client")
print(f"   count={client_tickets.count()}")
print("   (portal view filters source=client)")
for t in client_tickets:
    print(f"   #{t.id}  {t.subject[:60]}")
print()

print("=" * 60)
print("WHERE TO LOOK")
print("=" * 60)
print()
print("A) Django Admin (raw table):")
print("   http://localhost:8000/admin/projects/ticket/")
print("   -> should show ALL tickets (client + internal)")
print()
print("B) Internal UI (admin login):")
print("   http://localhost:5173/projects/DSP")
print("   -> tab 'تیکت‌ها (N)' where N = total tickets")
print()
print("C) Portal UI (client login):")
print("   http://localhost:5173/portal/projects/DSP")
print("   -> tab 'تیکت‌ها' -> shows only source=client")
print()

print("=" * 60)
print("ADMIN REGISTRATION CHECK")
print("=" * 60)
try:
    from django.contrib import admin as dj_admin
    from apps.projects.models import Ticket as T
    if T in dj_admin.site._registry:
        print("  TicketAdmin is REGISTERED in Django admin ✓")
    else:
        print("  ✗ TicketAdmin is NOT registered — admin.py patch didn't take effect")
        print("    Fix: check apps/projects/admin.py for '@admin.register(models.Ticket)'")
except Exception as e:
    print(f"  ERROR checking admin: {e}")