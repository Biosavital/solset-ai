"""
Quick backup v2: correct paths — includes backend/data/
Run from: D:\\solset-ir\\source
    backend\\.venv\\Scripts\\python.exe backup_v2.py
"""
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path.cwd()
BACKUP_ROOT = ROOT / "_backups"
STAMP = datetime.now().strftime("%Y-%m-%d_%H%M")
DEST = BACKUP_ROOT / STAMP
DEST.mkdir(parents=True, exist_ok=True)

ITEMS = [
    ("backend/db.sqlite3", "db.sqlite3"),
    ("backend/apps/projects", "apps_projects"),
    ("backend/core", "core"),
    ("backend/config", "config"),
    ("backend/data", "backend_data"),
    ("data", "root_data"),
    ("docs", "docs"),
    ("progress.js", "progress.js"),
    ("frontend/src", "frontend_src"),
]

print("=" * 60)
print(f"BACKUP v2 → {DEST}")
print("=" * 60)
print()

for src_rel, dst_name in ITEMS:
    src = ROOT / src_rel
    dst = DEST / dst_name
    if not src.exists():
        print(f"  skip (missing): {src_rel}")
        continue
    if src.is_file():
        shutil.copy2(src, dst)
        print(f"  copied: {src_rel}  ({src.stat().st_size:,} bytes)")
    else:
        files_list = [f for f in src.rglob("*") if f.is_file()]
        if len(files_list) == 0:
            print(f"  skip (empty dir): {src_rel}")
            continue
        shutil.copytree(src, dst)
        print(f"  copied: {src_rel}/  ({len(files_list)} files)")

manifest = DEST / "_MANIFEST.txt"
with manifest.open("w", encoding="utf-8") as f:
    f.write(f"Backup date: {datetime.now().isoformat()}\n")
    f.write(f"Source: {ROOT}\n\n")
    for src_rel, dst_name in ITEMS:
        src = ROOT / src_rel
        f.write(f"{'OK ' if src.exists() else 'MISS'} {src_rel} -> {dst_name}\n")

print()
print("=" * 60)
print(f"BACKUP DONE: {DEST}")
print("=" * 60)