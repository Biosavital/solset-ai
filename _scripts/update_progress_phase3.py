"""
Update progress.js — Phase G Phase 3 complete.
Run from: D:\\solset-ir\\source
    backend\\.venv\\Scripts\\python.exe update_progress_phase3.py
"""
import re
from pathlib import Path

P = Path("progress.js")
src = P.read_text(encoding="utf-8")

print("=" * 60)
print("UPDATE progress.js — Phase G")
print("=" * 60)
print()

# --- 1. overallPercent ---
m = re.search(r"overallPercent:\s*(\d+)", src)
old_pct = m.group(1) if m else "?"
src = re.sub(r"overallPercent:\s*\d+", "overallPercent: 72", src, count=1)
print(f"[1] overallPercent: {old_pct} -> 72")

# --- 2. updated date ---
src = re.sub(r'updated:\s*"\d{4}-\d{2}-\d{2}"', 'updated: "2026-12-25"', src, count=1)
print("[2] updated: 2026-12-25")

# --- 3. Phase G block ---
OLD_PHASE_G = '''    {
      name: "Phase G — Project Management",
      percent: 80,
      status: "in_progress",
      items: [
        { name: "Phase 1: Models + Import + Admin", done: true },
        { name: "Phase 2: Workflow + RBAC + Portal API", done: true },
        { name: "Tests: 16 green", done: true },
        { name: "Phase 3: Frontend pages", done: false },
        { name: "Dashboard integration", done: false },
      ],
      next: "React pages for Projects + ProjectDetail",
    },'''

NEW_PHASE_G = '''    {
      name: "Phase G — Project Management",
      percent: 90,
      status: "in_progress",
      items: [
        { name: "Phase 1: Models + Import + Admin", done: true },
        { name: "Phase 2: Workflow + RBAC + Portal API", done: true },
        { name: "Tests: 16 green", done: true },
        { name: "Phase 3-A/B: Internal UI + Theme alignment", done: true },
        { name: "Phase 3-C: Portal Frontend (Projects)", done: true },
        { name: "Phase 3-D: Dashboard KPI + Tickets + Meetings widget", done: true },
        { name: "Phase 3-E: KPI linking + LeadsPage + ClientsPage + MeetingsPage", done: true },
        { name: "Phase 3-F: Ticket Lifecycle (thread + status + reopen)", done: true },
        { name: "Phase 3-G: Meeting Calendar + Reschedule", done: false },
        { name: "Payments UI (create payment from admin)", done: false },
        { name: "Document file upload (PDF attach)", done: false },
        { name: "Milestone progress inline edit", done: false },
        { name: "Project start_date/end_date from Schedule sheet", done: false },
        { name: "Comments on documents/projects", done: false },
        { name: "Notifications bell (new ticket/meeting)", done: false },
      ],
      next: "Phase 3-G: Meeting Calendar + Payments UI",
    },'''

if OLD_PHASE_G in src:
    src = src.replace(OLD_PHASE_G, NEW_PHASE_G, 1)
    print("[3] Phase G block: replaced (80% -> 90%, 8 done items, 6 pending)")
else:
    m = re.search(r'(name:\s*"Phase G[^"]*",\s*percent:\s*)(\d+)', src)
    if m:
        src = src[:m.start(2)] + "90" + src[m.end(2):]
        print(f"[3] Phase G percent updated (fallback: {m.group(2)} -> 90) — items NOT replaced")
    else:
        print("[3] ! Phase G NOT FOUND")

# --- 4. Client Portal ---
m = re.search(r'(name:\s*"Client Portal[^"]*",\s*percent:\s*)(\d+)', src)
if m:
    src = src[:m.start(2)] + "60" + src[m.end(2):]
    print(f"[4] Client Portal: {m.group(2)} -> 60")

# --- 5. Project / Finance ---
m = re.search(r'(name:\s*"Project / Inventory[^"]*",\s*percent:\s*)(\d+)', src)
if m:
    src = src[:m.start(2)] + "30" + src[m.end(2):]
    print(f"[5] Project / Finance: {m.group(2)} -> 30")

# --- 6. Session entry ---
if '"2026-12-25"' not in src:
    m = re.search(r'(sessions:\s*\[[\s\S]*?)(\n\s*\],)', src)
    if m:
        new_line = '\n    { date: "2026-12-25", summary: "Phase G Phase 3 complete: Frontend (internal + portal), Dashboard KPI + tickets + meetings, Ticket Lifecycle" },'
        src = src[:m.end(1)] + new_line + src[m.end(1):]
        print("[6] session: added 2026-12-25 entry")
    else:
        print("[6] ! session pattern NOT FOUND")
else:
    print("[6] session: 2026-12-25 already present")

P.write_text(src, encoding="utf-8")
print()
print("=" * 60)
print("DONE — progress.js updated")
print("=" * 60)
print()
print("Verify: open http://localhost:5173/ (dashboard) and check:")
print("  - overall %:     72")
print("  - Phase G:       90%")
print("  - Client Portal: 60%")
print("  - Project/Fin:   30%")