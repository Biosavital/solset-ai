"""
PATCH 005 — Client.is_active default=True

Fixes the 4 failing portal tests caused by Client.is_active default=False.
"""
from pathlib import Path
import re

BACKEND = Path(r"D:\solset-ir\source\backend")
MODELS_PATH = BACKEND / "core" / "models.py"

print("=" * 60)
print("PATCH 005 — Client.is_active default=True")
print("=" * 60)

content = MODELS_PATH.read_text(encoding="utf-8")

# Locate Client class
client_class_start = content.find("class Client(")
if client_class_start == -1:
    print("ERROR: Client class not found in models.py")
    raise SystemExit(1)

# Find end of class (next class or EOF)
next_class = content.find("\nclass ", client_class_start + 10)
if next_class == -1:
    client_block = content[client_class_start:]
    next_class = len(content)
else:
    client_block = content[client_class_start:next_class]

# Check current is_active
is_active_pattern = re.compile(
    r"(    is_active\s*=\s*models\.BooleanField\()([^)]+)(\))"
)
match = is_active_pattern.search(client_block)

if not match:
    print("⚠ is_active field not found in Client class")
    print("  Check manually:  grep 'is_active' core/models.py")
    raise SystemExit(1)

current_args = match.group(2)

if "default=True" in current_args:
    print("✓ is_active already default=True — nothing to do")
else:
    # Replace default=False → default=True
    new_args = re.sub(
        r"default\s*=\s*False",
        "default=True",
        current_args,
    )
    if new_args == current_args:
        # No default arg at all — add one
        new_args = current_args.rstrip() + ", default=True"
        print("  → added default=True (was absent)")

    new_field = match.group(1) + new_args + match.group(3)
    client_block_new = (
        client_block[:match.start()] + new_field + client_block[match.end():]
    )

    content = (
        content[:client_class_start]
        + client_block_new
        + content[next_class:]
    )

    MODELS_PATH.write_text(content, encoding="utf-8")
    print(f"✓ Updated Client.is_active: {current_args.strip()} → {new_args.strip()}")

print()
print("=" * 60)
print("NEXT STEPS:")
print("=" * 60)
print()
print("1. Create migration:")
print("   cd D:\\solset-ir\\source\\backend")
print("   .venv\\Scripts\\activate")
print("   python manage.py makemigrations core")
print()
print("2. Apply migration:")
print("   python manage.py migrate")
print()
print("3. Fix existing inactive clients:")
print("   python manage.py shell -c \"from core.models import Client; print(Client.objects.filter(is_active=False).update(is_active=True))\"")
print()
print("4. Run tests:")
print("   python manage.py test apps.projects.tests --verbosity=0")
print()