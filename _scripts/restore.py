"""
Solset-IR Restore Script (R0-15)
================================
Validates a backup produced by ``backup.py`` and restores it into a
**non-production** rehearsal directory (default: ``_restore_test/``).
It NEVER writes to ``backend/db.sqlite3``.

Usage:
    python _scripts/restore.py _backups/20261229_173429
    python _scripts/restore.py _backups/20261229_173429 --target-dir _restore_test
"""
import argparse
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
BACKUPS = ROOT / "_backups"
LIVE_DB = BACKEND / "db.sqlite3"
DEFAULT_TARGET = ROOT / "_restore_test"

REQUIRED_TABLES = ("core_user", "projects_project", "workflow_workflow")
SQLITE_MAGIC = b"SQLite format 3\x00"


class RestoreError(Exception):
    """Raised when the backup or target is invalid."""


def count_files(directory):
    return sum(1 for p in Path(directory).rglob("*") if p.is_file())


def human_size(num_bytes):
    return f"{num_bytes} bytes ({num_bytes / (1024 * 1024):.2f} MB)"


def _resolve_target(target_dir, backup_dir):
    target = Path(target_dir) if target_dir else DEFAULT_TARGET
    if not target.is_absolute():
        target = ROOT / target
    target = target.resolve()
    root = ROOT.resolve()
    backend = BACKEND.resolve()
    backups = BACKUPS.resolve()
    backup_resolved = backup_dir.resolve()

    if target == root:
        raise RestoreError("refusing to use the project root as restore target")
    if target in root.parents:
        raise RestoreError("restore target must not be an ancestor of the project root")
    if target == backend or backend in target.parents:
        raise RestoreError("refusing to restore inside backend/ (production database directory)")
    if target == backup_resolved or backup_resolved in target.parents:
        raise RestoreError("restore target must not be the backup directory or inside it")
    if target == backups or backups in target.parents:
        raise RestoreError("restore target must not be inside _backups/")
    if (target / "db.sqlite3").resolve() == LIVE_DB.resolve():
        raise RestoreError("refusing to overwrite the live database")
    return target


def validate_backup(backup_dir):
    backup_dir = Path(backup_dir)
    if not backup_dir.is_absolute():
        backup_dir = ROOT / backup_dir
    backup_dir = backup_dir.resolve()

    if not backup_dir.is_dir():
        raise RestoreError(f"backup directory not found: {backup_dir}")

    db_file = backup_dir / "db.sqlite3"
    source_dir = backup_dir / "source"

    if not db_file.is_file():
        raise RestoreError(f"invalid backup: missing db.sqlite3 in {backup_dir}")
    if db_file.stat().st_size == 0:
        raise RestoreError(f"invalid backup: db.sqlite3 is empty in {backup_dir}")
    with open(db_file, "rb") as fh:
        if fh.read(len(SQLITE_MAGIC)) != SQLITE_MAGIC:
            raise RestoreError(
                f"invalid backup: db.sqlite3 is not a SQLite database in {backup_dir}"
            )

    if not source_dir.is_dir():
        raise RestoreError(f"invalid backup: missing source/ in {backup_dir}")
    source_files = count_files(source_dir)
    if source_files == 0:
        raise RestoreError(f"invalid backup: source/ is empty in {backup_dir}")

    return backup_dir, db_file, source_dir, source_files


def verify_db(db_path):
    """Open a SQLite database and check integrity + required tables."""
    db_path = Path(db_path)
    if not db_path.is_file():
        raise RestoreError(f"database not found: {db_path}")
    conn = sqlite3.connect(str(db_path))
    try:
        integrity_row = conn.execute("PRAGMA integrity_check").fetchone()
        integrity = integrity_row[0] if integrity_row else "unknown"
        tables = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
        ]
    finally:
        conn.close()
    missing = [t for t in REQUIRED_TABLES if t not in tables]
    return {
        "integrity": integrity,
        "tables": tables,
        "table_count": len(tables),
        "missing": missing,
    }


def restore_backup(backup_dir, target_dir=None):
    """Restore ``backup_dir`` into ``target_dir`` and verify the result.

    Returns a summary dict. Raises RestoreError on any validation failure.
    """
    backup_dir, db_file, source_dir, source_files = validate_backup(backup_dir)
    target = _resolve_target(target_dir, backup_dir)

    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True, exist_ok=True)

    try:
        target_db = target / "db.sqlite3"
        src_conn = sqlite3.connect(str(db_file))
        dst_conn = sqlite3.connect(str(target_db))
        try:
            with dst_conn:
                src_conn.backup(dst_conn)
        finally:
            dst_conn.close()
            src_conn.close()

        shutil.copytree(source_dir, target / "source")

        env_file = backup_dir / ".env"
        if env_file.is_file():
            shutil.copy2(env_file, target / ".env")
        media_dir = backup_dir / "media"
        if media_dir.is_dir():
            shutil.copytree(media_dir, target / "media")

        verification = verify_db(target_db)
        if verification["integrity"] != "ok":
            raise RestoreError(
                f"restored DB failed integrity_check: {verification['integrity']}"
            )
        if verification["missing"]:
            raise RestoreError(
                "restored DB is missing required tables: "
                + ", ".join(verification["missing"])
            )
    except Exception:
        shutil.rmtree(target, ignore_errors=True)
        raise

    restored_files = count_files(target / "source")
    if restored_files != source_files:
        raise RestoreError(
            f"source file count mismatch: backup={source_files}, restored={restored_files}"
        )

    return {
        "backup_dir": backup_dir,
        "target_dir": target,
        "db_source": db_file,
        "db_target": target / "db.sqlite3",
        "db_size_before": db_file.stat().st_size,
        "db_size_after": (target / "db.sqlite3").stat().st_size,
        "integrity": verification["integrity"],
        "table_count": verification["table_count"],
        "missing_tables": verification["missing"],
        "source_files_backup": source_files,
        "source_files_restored": restored_files,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Validate a Solset-IR backup and restore it to a rehearsal target."
    )
    parser.add_argument(
        "backup_dir", help="Backup directory, e.g. _backups/20261229_173429"
    )
    parser.add_argument(
        "--target-dir",
        default=None,
        help="Restore target directory (default: _restore_test; relative to project root)",
    )
    args = parser.parse_args(argv)

    print("=" * 70)
    print(f"RESTORE (rehearsal) — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    print()

    try:
        result = restore_backup(args.backup_dir, args.target_dir)
    except (RestoreError, OSError, sqlite3.Error) as exc:
        print(f"RESTORE FAILED: {exc}")
        return 1

    print("[1/3] Backup validated: db.sqlite3 + source/ present")
    print("[2/3] Restored DB + source tree to target")
    print("[3/3] Restored DB verified with sqlite3")
    print()
    print("=" * 70)
    print("RESTORE COMPLETE")
    print("=" * 70)
    print(f"  Source path:        {result['backup_dir']}")
    print(f"  Target path:        {result['target_dir']}")
    print(f"  DB source:          {result['db_source']} ({human_size(result['db_size_before'])})")
    print(f"  DB restored:        {result['db_target']} ({human_size(result['db_size_after'])})")
    print(f"  Integrity check:    {result['integrity']}")
    print(f"  Table count:        {result['table_count']}")
    print(f"  Required tables:    {', '.join(REQUIRED_TABLES)} (OK)")
    print(f"  Source files:       {result['source_files_restored']} restored "
          f"(backup had {result['source_files_backup']})")
    print(f"  Live DB untouched:  {LIVE_DB}")
    print("=" * 70)
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    sys.exit(main())
