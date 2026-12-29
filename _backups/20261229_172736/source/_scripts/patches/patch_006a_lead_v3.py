from pathlib import Path

VIEWS = Path(r"D:\solset-ir\source\backend\apps\crm\views.py")
lines = VIEWS.read_text(encoding="utf-8").splitlines()

# Find LeadViewSet
class_start = -1
for i, line in enumerate(lines):
    if line.strip().startswith("class LeadViewSet"):
        class_start = i
        break
if class_start == -1:
    print("ERROR: class LeadViewSet not found")
    raise SystemExit(1)

# Find if user.is_superuser inside get_queryset of LeadViewSet
if_line = -1
for i in range(class_start, min(class_start + 80, len(lines))):
    if "if user.is_superuser:" in lines[i]:
        if_line = i
        break
if if_line == -1:
    print("ERROR: if user.is_superuser not found")
    raise SystemExit(1)

# Find return Lead.objects.none() after if_line
else_end = -1
for i in range(if_line, min(if_line + 15, len(lines))):
    if "return Lead.objects.none()" in lines[i]:
        else_end = i + 1
        break
if else_end == -1:
    print("ERROR: return Lead.objects.none() not found")
    raise SystemExit(1)

print(f"Found if/elif/else: lines {if_line+1}..{else_end}")
print()
print("OLD:")
for i in range(if_line, else_end):
    print(f"  {i+1}: {lines[i]}")

# Detect indentation
indent = len(lines[if_line]) - len(lines[if_line].lstrip())
sp = " " * indent

# Build new block
new = []
new.append(sp + "if user.is_superuser:")
new.append(sp + "    qs = Lead.objects.all()")
new.append(sp + "elif user.tenant_id:")
new.append(sp + "    role = getattr(user, 'role', None)")
new.append(sp + "    can_view_all = bool(role and (role.can_create_project or role.can_edit_project))")
new.append(sp + "    if can_view_all:")
new.append(sp + "        qs = Lead.objects.filter(tenant_id=user.tenant_id)")
new.append(sp + "    else:")
new.append(sp + "        qs = Lead.objects.filter(tenant_id=user.tenant_id, owner=user)")
new.append(sp + "else:")
new.append(sp + "    return Lead.objects.none()")

lines[if_line:else_end] = new

VIEWS.write_text("\n".join(lines) + "\n", encoding="utf-8")
print()
print("DONE - patched")