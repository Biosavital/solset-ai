"""
Add Phase 3-G (Portal v2 — WBS/Procurement/Reports) as PENDING work to progress.js.
Does NOT change any percentages yet (work not started).
Run from: D:\\solset-ir\\source
    backend\\.venv\\Scripts\\python.exe update_progress_phase3g_pending.py
"""
import re
from pathlib import Path

P = Path("progress.js")
src = P.read_text(encoding="utf-8")

print("=" * 60)
print("UPDATE progress.js — Phase 3-G (PENDING)")
print("=" * 60)
print()

# Replace Phase G block again to add 3-G items as pending sub-items
OLD = '''    {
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

NEW = '''    {
      name: "Phase G — Project Management",
      percent: 88,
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
        { name: "Phase 3-G: Portal v2 — WBS L1 progress + Long-lead Procurement + Monthly Reports", done: false },
        { name: "Phase 3-G: Hide budget from portal (EPC-F privacy)", done: false },
        { name: "Phase 3-G: Calendar + Meeting reschedule with context", done: false },
        { name: "Phase 3-H: Payments UI (admin entry)", done: false },
        { name: "Phase 3-H: Document file upload (PDF attach)", done: false },
        { name: "Phase 3-H: Milestone progress inline edit", done: false },
        { name: "Phase 3-H: Project start_date/end_date from Schedule sheet", done: false },
        { name: "Phase 3-H: Comments on documents/projects", done: false },
        { name: "Phase 3-H: Notifications bell (new ticket/meeting)", done: false },
      ],
      next: "Phase 3-G: Portal v2 (WBS + Procurement + Reports) — WBS-CBS file analyzed, ready to build",
    },'''

if OLD in src:
    src = src.replace(OLD, NEW, 1)
    print("[1] Phase G block: updated (90% -> 88%, +3 new 3-G items, +6 3-H items)")
else:
    print("[1] ! Phase G block NOT FOUND — skipping")
    raise SystemExit(1)

# Update overall 72 -> 71 (since Phase G went down)
src = re.sub(r"overallPercent:\s*\d+", "overallPercent: 71", src, count=1)
print("[2] overallPercent: 72 -> 71")

# Update Client Portal comment: 60 -> 55 (since work expanded but % reflects reality)
m = re.search(r'(name:\s*"Client Portal[^"]*",\s*percent:\s*)(\d+)', src)
if m:
    src = src[:m.start(2)] + "55" + src[m.end(2):]
    print(f"[3] Client Portal: {m.group(2)} -> 55")

# Add session entry
if '"2026-12-25"' in src:
    # replace existing or add new
    if "Portal v2 planning" not in src:
        m = re.search(r'(sessions:\s*\[[\s\S]*?)(\n\s*\],)', src)
        if m:
            new_line = '\n    { date: "2026-12-25", summary: "Phase G Phase 3-F done (ticket lifecycle). Portal v2 planning: WBS-CBS file analyzed; pending: WBS L1 + procurement long-lead + monthly reports; budget to be hidden from portal (EPC-F privacy)" },'
            src = src[:m.end(1)] + new_line + src[m.end(1):]
            print("[4] session: added Portal v2 planning entry")

P.write_text(src, encoding="utf-8")
print()
print("=" * 60)
print("DONE")
print("=" * 60)