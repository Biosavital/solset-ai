"""
Test what each API returns for tickets - diagnose UI issue.
Run from: D:\\solset-ir\\source\\backend
    .venv\\Scripts\\python.exe test_ticket_display.py
"""
import urllib.request
import json

BASE = "http://localhost:8000"


def login_user(email, password):
    data = json.dumps({"email": email, "password": password}).encode()
    r = urllib.request.urlopen(urllib.request.Request(
        BASE + "/api/token/", data=data,
        headers={"Content-Type": "application/json"}, method="POST"))
    return json.loads(r.read())["access"]


def login_client(email, password):
    data = json.dumps({"email": email, "password": password}).encode()
    r = urllib.request.urlopen(urllib.request.Request(
        BASE + "/api/client/token/", data=data,
        headers={"Content-Type": "application/json"}, method="POST"))
    return json.loads(r.read())["access"]


def get(path, access):
    r = urllib.request.urlopen(urllib.request.Request(
        BASE + path, headers={"Authorization": "Bearer " + access}))
    return json.loads(r.read())


print("=" * 60)
print("TEST 1: INTERNAL API (as admin)")
print("=" * 60)
admin_t = login_user("admin@solset.local", "admin@1405")
print("  admin login: OK")

proj = get("/api/projects/DSP/", admin_t)
print(f"  /api/projects/DSP/ → tickets_count = {proj.get('tickets_count')}")

tickets = get("/api/projects/DSP/tickets/", admin_t)
print(f"  /api/projects/DSP/tickets/ → {len(tickets)} tickets:")
for t in tickets:
    print(f"    #{t['id']}  source={t['source']}  subject={t['subject'][:40]}")
    print(f"        created_by={t.get('created_by_email','-')} ({t.get('created_by_type','-')})")
print()

print("=" * 60)
print("TEST 2: PORTAL API (as client)")
print("=" * 60)
client_t = login_client("Client@solsel.local", "admin@1405")
print("  client login: OK")

tickets = get("/api/portal/projects/DSP/tickets/", client_t)
print(f"  /api/portal/projects/DSP/tickets/ → {len(tickets)} tickets:")
for t in tickets:
    print(f"    #{t['id']}  source={t['source']}  subject={t['subject'][:40]}")
print()

print("=" * 60)
print("EXPECTED RESULTS")
print("=" * 60)
print()
print("  Internal API: 2 tickets (one source=client, one source=internal)")
print("  Portal API:   1 ticket  (only source=client)")
print()
print("If internal returns 2 → API is OK. UI issue → F5 (hard reload).")
print("If internal returns 0 → backend bug.")
print("If internal returns 1 → tenant/role issue.")