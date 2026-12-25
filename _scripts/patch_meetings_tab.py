"""
Quick fix: add meetings tab to ProjectDetail TABS array.
Uses flexible line-based matching (no exact string match required).
Run from: D:\\solset-ir\\source\\frontend
    ..\\backend\\.venv\\Scripts\\python.exe patch_meetings_tab.py
"""
from pathlib import Path

P = Path("src/pages/ProjectDetail.jsx")
src = P.read_text(encoding="utf-8")

print("=" * 55)
print("PATCH: add meetings tab to TABS array")
print("=" * 55)
print()

if "key: 'meetings'" in src:
    print("already has 'meetings' key in TABS — nothing to do")
    raise SystemExit(0)

lines = src.split('\n')
inserted_at = None
for i, line in enumerate(lines):
    if "key: 'tickets'" in line and "label:" in line:
        indent = line[:len(line) - len(line.lstrip())]
        meetings_line = (
            indent
            + "{ key: 'meetings', label: `درخواست جلسه (${project.meeting_requests_count || 0})` },"
        )
        lines.insert(i + 1, meetings_line)
        inserted_at = i + 1
        print(f"  + inserted after line {i + 1}")
        print(f"    {meetings_line}")
        break

if inserted_at is None:
    print("  ! could not find 'tickets' line in TABS")
    print()
    print("  Lines containing 'key:' + 'label' (for debugging):")
    for i, line in enumerate(lines, 1):
        if "key:" in line and "label" in line:
            print(f"    line {i}: {line.strip()[:120]}")
    raise SystemExit(1)

new_src = '\n'.join(lines)
P.write_text(new_src, encoding="utf-8")
print()
print("DONE — write:", P)
print()
print("Verify:")
print("  findstr /n \"meetings\" src\\pages\\ProjectDetail.jsx")
print("  (should show 3 matches: TABS key + render + component function)")