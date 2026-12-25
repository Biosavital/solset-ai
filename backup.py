"""
Quick backup: DB + data + docs → _backups/<date-time>/
Run from: D:\\solset-ir\\source
    backend\\.venv\\Scripts\\python.exe backup.py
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
    ("data", "data"),
    ("docs", "docs"),
    ("progress.js", "progress.js"),
    ("frontend/src", "frontend_src"),
]

print("=" * 60)
print(f"BACKUP → {DEST}")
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
        size = src.stat().st_size
        print(f"  copied: {src_rel}  ({size:,} bytes)")
    else:
        shutil.copytree(src, dst)
        count = sum(1 for _ in dst.rglob("*") if _.is_file())
        print(f"  copied: {src_rel}/  ({count} files)")

# Write a manifest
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
print(f"Manifest:     {manifest.name}")
print("=" * 60)
print()
print("Optional — zip it:")
print(f'  powershell "Compress-Archive -Path \'{DEST}\\*\' -DestinationPath \'{DEST}.zip\'"')