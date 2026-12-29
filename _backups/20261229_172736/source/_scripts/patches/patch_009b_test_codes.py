from pathlib import Path

FILES = [
    Path(r"D:\solset-ir\source\backend\apps\projects\tests_ticket_permission.py"),
    Path(r"D:\solset-ir\source\backend\apps\projects\tests_meeting_permission.py"),
]

for path in FILES:
    if not path.exists():
        print(f"SKIP: {path.name} not found")
        continue
    text = path.read_text(encoding="utf-8")
    old = 'code="pm"'
    new = 'code="project_manager"'
    if old not in text:
        if new in text:
            print(f"SKIP: {path.name} already fixed")
        else:
            print(f"MISS: {path.name} no code=\"pm\" pattern")
        continue
    text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")
    print(f"OK: {path.name} — code=\"pm\" -> \"project_manager\"")