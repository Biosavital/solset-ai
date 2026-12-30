"""
Solset-IR Backup Script
========================
Creates timestamped zip backup of critical data.

Usage:
    python _scripts/backup.py
    python _scripts/backup.py --note "before-phase-C"
"""
import os
import sys
import shutil
import sqlite3
import zipfile
from datetime import datetime
from pathlib import Path

# Paths (derived from this script's location so backups work from any checkout)
ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
BACKUPS = ROOT / "_backups"
DB_FILE = BACKEND / "db.sqlite3"

# Parse args
note = ""
if "--note" in sys.argv:
    idx = sys.argv.index("--note")
    if idx + 1 < len(sys.argv):
        note = sys.argv[idx + 1].strip()

# Timestamp
now = datetime.now()
ts = now.strftime("%Y%m%d_%H%M%S")
ts_display = now.strftime("%Y-%m-%d %H:%M:%S")

backup_dir = BACKUPS / ts
backup_dir.mkdir(parents=True, exist_ok=True)

print("=" * 70)
print(f"BACKUP — {ts_display}")
if note:
    print(f"Note: {note}")
print("=" * 70)
print()

# ============================================================
# 1. Database — use SQLite .backup (safe even if server running)
# ============================================================
print("[1/5] Database")
if not DB_FILE.exists():
    print(f"  ERROR: {DB_FILE} not found")
    sys.exit(1)

db_backup = backup_dir / "db.sqlite3"
try:
    src = sqlite3.connect(str(DB_FILE))
    dst = sqlite3.connect(str(db_backup))
    with dst:
        src.backup(dst)
    dst.close()
    src.close()
    size_mb = db_backup.stat().st_size / (1024 * 1024)
    print(f"  ✓ db.sqlite3  ({size_mb:.2f} MB)")
except Exception as e:
    print(f"  ERROR: {e}")
    sys.exit(1)

# ============================================================
# 2. .env file
# ============================================================
print("[2/5] Config files")
env_file = BACKEND / ".env"
if env_file.exists():
    shutil.copy2(env_file, backup_dir / ".env")
    print(f"  ✓ .env")
else:
    print(f"  ⚠ .env not found (skipped)")

# ============================================================
# 3. Media files (uploads)
# ============================================================
print("[3/5] Media files")
media_dir = BACKEND / "media"
if media_dir.exists():
    media_backup = backup_dir / "media"
    shutil.copytree(media_dir, media_backup)
    total_size = sum(f.stat().st_size for f in media_backup.rglob("*") if f.is_file())
    file_count = sum(1 for f in media_backup.rglob("*") if f.is_file())
    print(f"  ✓ media/  ({file_count} files, {total_size / (1024*1024):.2f} MB)")
else:
    print(f"  ⚠ media/ not found (skipped)")

# ============================================================
# 4. Source code (excluding venv, node_modules, __pycache__)
# ============================================================
print("[4/5] Source code (excl. venv, node_modules, __pycache__)")

EXCLUDE_DIRS = {
    "venv", ".venv", "node_modules", "__pycache__", ".git",
    "dist", "build", ".vite", "staticfiles",
    "_backups", "_restore_test",
}

def should_skip(path_parts):
    return any(part in EXCLUDE_DIRS for part in path_parts)

source_backup = backup_dir / "source"
source_backup.mkdir(exist_ok=True)

file_count = 0
total_size = 0

for subdir in ["backend", "frontend", "docs", "templates", "_scripts"]:
    src_sub = ROOT / subdir
    if not src_sub.exists():
        continue
    for src_file in src_sub.rglob("*"):
        if not src_file.is_file():
            continue
        rel = src_file.relative_to(ROOT)
        if should_skip(rel.parts):
            continue
        # Skip db.sqlite3 (already backed up separately)
        if src_file.name == "db.sqlite3":
            continue
        # Skip .env (already backed up)
        if src_file.name == ".env":
            continue
        # Skip files > 5MB (probably binaries)
        try:
            fsize = src_file.stat().st_size
            if fsize > 5 * 1024 * 1024:
                continue
        except OSError:
            continue
        dst_file = source_backup / rel
        dst_file.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.copy2(src_file, dst_file)
            file_count += 1
            total_size += fsize
        except OSError as e:
            print(f"  ⚠ skip {rel}: {e}")

# Also copy progress.js, dashboard.html, .gitignore
for fname in ["progress.js", "dashboard.html", ".gitignore"]:
    src_file = ROOT / fname
    if src_file.exists():
        shutil.copy2(src_file, source_backup / fname)
        file_count += 1
        total_size += src_file.stat().st_size

print(f"  ✓ source/  ({file_count} files, {total_size / (1024*1024):.2f} MB)")

# ============================================================
# 5. Create zip archive
# ============================================================
print("[5/5] Creating zip archive")

zip_path = BACKUPS / f"solset-backup-{ts}.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for file_path in backup_dir.rglob("*"):
        if file_path.is_file():
            arcname = file_path.relative_to(BACKUPS)
            zf.write(file_path, arcname)

zip_size = zip_path.stat().st_size / (1024 * 1024)
print(f"  ✓ {zip_path.name}  ({zip_size:.2f} MB)")

# ============================================================
# Summary
# ============================================================
print()
print("=" * 70)
print("BACKUP COMPLETE")
print("=" * 70)
print(f"  Directory: {backup_dir}")
print(f"  Zip file:  {zip_path}")
print(f"  Size:      {zip_size:.2f} MB")
if note:
    print(f"  Note:      {note}")
print()
print("Next time:")
print(f"  python _scripts\\backup.py --note \"before-something\"")
print("=" * 70)