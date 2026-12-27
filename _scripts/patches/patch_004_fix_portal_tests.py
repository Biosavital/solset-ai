"""
PATCH 004 — Fix 6 failing portal tests (Client JWT migration)

- 4 tests in test_api.py → use Client JWT via project.client
- 2 tests in test_patch_regressions.py → convert to negative tests
  (verify User with role=client is REJECTED per Option B)
"""
from pathlib import Path
import re

BASE = Path(r"D:\solset-ir\source\backend")

# ============================================================
# PART 1: test_api.py — 4 tests to Client JWT
# ============================================================
print("=" * 60)
print("PART 1: test_api.py")
print("=" * 60)

api_path = BASE / "apps" / "projects" / "tests" / "test_api.py"
content = api_path.read_text(encoding="utf-8")

# 1. Add import
if "from core.client_auth import create_client_tokens" not in content:
    if "from rest_framework.test import APIClient" in content:
        content = content.replace(
            "from rest_framework.test import APIClient",
            "from rest_framework.test import APIClient\n"
            "from core.client_auth import create_client_tokens",
            1,
        )
        print("  ✓ Added create_client_tokens import")

# 2. Add api_client helper after api() method
if "def api_client(self" not in content:
    pattern = r"(    def api\(self, user\):\n(?:        [^\n]+\n)+)"
    match = re.search(pattern, content)
    if match:
        original = match.group(1)
        new_method = (
            "\n    def api_client(self, client):\n"
            "        c = APIClient()\n"
            "        tokens = create_client_tokens(client)\n"
            "        c.credentials(HTTP_AUTHORIZATION=f\"Bearer {tokens['access']}\")\n"
            "        return c\n"
        )
        content = content.replace(original, original + new_method, 1)
        print("  ✓ Added api_client helper")
    else:
        print("  ⚠ Could not find api() method to insert after")

# 3. Replace in the 4 failing tests (precise, per-test)
replacements = [
    (
        'def test_client_can_access_portal_only_for_published(self):\n'
        '        self.project.status = "published"\n'
        '        self.project.save()\n'
        '        c = self.api(self.user_client)',
        'def test_client_can_access_portal_only_for_published(self):\n'
        '        self.project.status = "published"\n'
        '        self.project.save()\n'
        '        c = self.api_client(self.project.client)',
    ),
    (
        'def test_client_cannot_see_draft_in_portal(self):\n'
        '        c = self.api(self.user_client)',
        'def test_client_cannot_see_draft_in_portal(self):\n'
        '        c = self.api_client(self.project.client)',
    ),
    (
        'def test_portal_sees_only_client_docs(self):\n'
        '        self.project.status = "published"\n'
        '        self.project.save()\n'
        '        Document.objects.create(project=self.project, name="int-doc", visibility="internal")\n'
        '        Document.objects.create(project=self.project, name="cli-doc", visibility="client")\n'
        '        c = self.api(self.user_client)',
        'def test_portal_sees_only_client_docs(self):\n'
        '        self.project.status = "published"\n'
        '        self.project.save()\n'
        '        Document.objects.create(project=self.project, name="int-doc", visibility="internal")\n'
        '        Document.objects.create(project=self.project, name="cli-doc", visibility="client")\n'
        '        c = self.api_client(self.project.client)',
    ),
    (
        'def test_client_creates_ticket(self):\n'
        '        self.project.status = "published"\n'
        '        self.project.save()\n'
        '        c = self.api(self.user_client)',
        'def test_client_creates_ticket(self):\n'
        '        self.project.status = "published"\n'
        '        self.project.save()\n'
        '        c = self.api_client(self.project.client)',
    ),
]

for old, new in replacements:
    label = old.splitlines()[0].strip()
    if new in content:
        print(f"  already updated: {label}")
    elif old in content:
        content = content.replace(old, new, 1)
        print(f"  ✓ updated: {label}")
    else:
        print(f"  ⚠ pattern not found: {label}")

api_path.write_text(content, encoding="utf-8")

# ============================================================
# PART 2: test_patch_regressions.py — 2 tests converted to negative
# ============================================================
print()
print("=" * 60)
print("PART 2: test_patch_regressions.py")
print("=" * 60)

reg_path = BASE / "apps" / "projects" / "tests" / "test_patch_regressions.py"
reg = reg_path.read_text(encoding="utf-8")

# Test 1
old1 = (
    '    def test_portal_role_client_sees_published_only(self):\n'
    '        r = self.api(self.client_user).get("/api/portal/projects/")\n'
    '        self.assertEqual(r.status_code, 200, r.content)\n'
    '        codes = [p["code"] for p in r.json()["results"]]\n'
    '        self.assertIn("REG-PUB1", codes)\n'
    '        self.assertNotIn("REG-DRAFT", codes)'
)

new1 = (
    '    def test_user_with_role_client_cannot_access_portal(self):\n'
    '        """Option B: User with role=client is REJECTED from portal.\n'
    '        Portal requires Client JWT, not User JWT."""\n'
    '        r = self.api(self.client_user).get("/api/portal/projects/")\n'
    '        self.assertEqual(r.status_code, 403, r.content)'
)

if new1 in reg:
    print("  already converted: test_portal_role_client_sees_published_only")
elif old1 in reg:
    reg = reg.replace(old1, new1, 1)
    print("  ✓ converted: test_portal_role_client_sees_published_only → negative")
else:
    print("  ⚠ test 1 pattern not found")

# Test 2
old2 = (
    '    def test_portal_role_client_ticket_creator_is_user(self):\n'
    '        r = self.api(self.client_user).post("/api/portal/projects/REG-PUB1/tickets/", {"subject": "Q", "body": "B"}, format="json")\n'
    '        self.assertEqual(r.status_code, 201, r.content)\n'
    '        t = Ticket.objects.get(id=r.json()["id"])\n'
    '        self.assertEqual(t.created_by_id, self.client_user.id)\n'
    '        self.assertIsNone(t.created_by_client_id)'
)

new2 = (
    '    def test_user_with_role_client_cannot_create_portal_ticket(self):\n'
    '        """Option B: User with role=client cannot create portal tickets."""\n'
    '        r = self.api(self.client_user).post(\n'
    '            "/api/portal/projects/REG-PUB1/tickets/",\n'
    '            {"subject": "Q", "body": "B"},\n'
    '            format="json",\n'
    '        )\n'
    '        self.assertEqual(r.status_code, 403, r.content)'
)

if new2 in reg:
    print("  already converted: test_portal_role_client_ticket_creator_is_user")
elif old2 in reg:
    reg = reg.replace(old2, new2, 1)
    print("  ✓ converted: test_portal_role_client_ticket_creator_is_user → negative")
else:
    print("  ⚠ test 2 pattern not found")

reg_path.write_text(reg, encoding="utf-8")

print()
print("=" * 60)
print("DONE — now run:")
print("  cd D:\\solset-ir\\source\\backend")
print("  python manage.py test apps.projects.tests --verbosity=0")
print("=" * 60)