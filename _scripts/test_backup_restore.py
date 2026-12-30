"""
Solset-IR Backup & Restore Rehearsal (R0-15)
============================================
Runs the real ``backup.py``, restores the fresh backup into ``_restore_test/``
with ``restore.py``, independently verifies the restored database and source
tree, cleans ``_restore_test/`` up and records evidence in
``_baseline/restore-rehearsal.txt``.

Usage:
    python _scripts/test_backup_restore.py
    python _scripts/test_backup_restore.py --report _baseline/restore-rehearsal.txt
    python _scripts/test_backup_restore.py --keep --no-report
"""
import argparse
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "_scripts"
BACKUPS = ROOT / "_backups"
RESTORE_DIR = ROOT / "_restore_test"
DEFAULT_REPORT = ROOT / "_baseline" / "restore-rehearsal.txt"
REQUIRED_TABLES = ("core_user", "projects_project", "workflow_workflow")


class StepFailure(Exception):
    """Raised inside a rehearsal step to record a FAIL with a reason."""


def _count_files(directory):
    return sum(1 for p in Path(directory).rglob("*") if p.is_file())


def _tail(text, limit=800):
    text = (text or "").strip()
    return text[-limit:] if len(text) > limit else text


def _run_script(script_path, args, timeout=300):
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(script_path), *args],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def _find_backup_dir_from_output(stdout):
    for line in reversed((stdout or "").splitlines()):
        stripped = line.strip()
        if stripped.startswith("Directory:"):
            raw = stripped[len("Directory:"):].strip()
            if raw:
                path = Path(raw)
                return path if path.is_absolute() else ROOT / path
    return None


def _latest_backup_dir():
    if not BACKUPS.is_dir():
        return None
    dirs = [p for p in BACKUPS.iterdir() if p.is_dir()]
    if not dirs:
        return None
    return max(dirs, key=lambda p: p.stat().st_mtime)


def _verify_db(db_path):
    """Independent sqlite3 verification (does not import restore.py)."""
    db_path = Path(db_path)
    if not db_path.is_file():
        return {
            "integrity": "missing",
            "table_count": 0,
            "missing": list(REQUIRED_TABLES),
        }
    conn = sqlite3.connect(str(db_path))
    try:
        row = conn.execute("PRAGMA integrity_check").fetchone()
        integrity = row[0] if row else "unknown"
        tables = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
        ]
    finally:
        conn.close()
    return {
        "integrity": integrity,
        "table_count": len(tables),
        "missing": [t for t in REQUIRED_TABLES if t not in tables],
    }


def _timed_step(name, steps, fn):
    t0 = time.perf_counter()
    try:
        detail = fn() or ""
        steps.append((name, True, time.perf_counter() - t0, detail))
        return True
    except Exception as exc:  # noqa: BLE001 - record every failure as a step FAIL
        steps.append((name, False, time.perf_counter() - t0, str(exc)))
        return False


def run_rehearsal(report_path=DEFAULT_REPORT, keep=False, note="restore-rehearsal"):
    started = time.perf_counter()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    steps = []
    info = {
        "timestamp": timestamp,
        "backup_path": "",
        "restore_path": str(RESTORE_DIR),
        "db_size_before": None,
        "db_size_after": None,
        "integrity": "",
        "table_count": None,
        "missing_tables": [],
        "source_files_backup": None,
        "source_files_restored": None,
        "restore_stdout": "",
    }
    state = {"backup_dir": None}

    def do_backup():
        res = _run_script(SCRIPTS / "backup.py", ["--note", note])
        if res.returncode != 0:
            raise StepFailure(
                f"backup.py exited {res.returncode}: "
                f"{_tail(res.stderr) or _tail(res.stdout)}"
            )
        backup_dir = _find_backup_dir_from_output(res.stdout) or _latest_backup_dir()
        if backup_dir is None or not backup_dir.is_dir():
            raise StepFailure("could not locate backup directory")
        backup_db = backup_dir / "db.sqlite3"
        backup_src = backup_dir / "source"
        if not backup_db.is_file() or not backup_src.is_dir():
            raise StepFailure(f"backup incomplete: {backup_dir}")
        state["backup_dir"] = backup_dir
        info["backup_path"] = str(backup_dir)
        info["db_size_before"] = backup_db.stat().st_size
        info["source_files_backup"] = _count_files(backup_src)
        return (
            f"{backup_dir.name}: DB {info['db_size_before']} bytes, "
            f"source files {info['source_files_backup']}"
        )

    def do_restore():
        backup_dir = state["backup_dir"]
        if not (RESTORE_DIR.parent == ROOT and RESTORE_DIR.name == "_restore_test"):
            raise StepFailure(f"unexpected rehearsal target: {RESTORE_DIR}")
        res = _run_script(
            SCRIPTS / "restore.py",
            [str(backup_dir), "--target-dir", str(RESTORE_DIR)],
        )
        info["restore_stdout"] = res.stdout
        if res.returncode != 0:
            raise StepFailure(
                f"restore.py exited {res.returncode}: "
                f"{_tail(res.stderr) or _tail(res.stdout)}"
            )
        restored_db = RESTORE_DIR / "db.sqlite3"
        if not restored_db.is_file():
            raise StepFailure(f"restored DB missing at {restored_db}")
        info["db_size_after"] = restored_db.stat().st_size
        return f"restored DB {info['db_size_after']} bytes to {RESTORE_DIR}"

    def do_verify_db():
        restored_db = RESTORE_DIR / "db.sqlite3"
        result = _verify_db(restored_db)
        info["integrity"] = result["integrity"]
        info["table_count"] = result["table_count"]
        info["missing_tables"] = result["missing"]
        if result["integrity"] != "ok":
            raise StepFailure(f"integrity_check={result['integrity']}")
        if result["missing"]:
            raise StepFailure("missing tables: " + ", ".join(result["missing"]))
        return (
            f"integrity=ok, table count={result['table_count']}, "
            f"required tables={', '.join(REQUIRED_TABLES)} OK"
        )

    def do_verify_sources():
        backup_src = state["backup_dir"] / "source"
        restored_src = RESTORE_DIR / "source"
        if not restored_src.is_dir():
            raise StepFailure(f"restored source/ missing at {restored_src}")
        before = _count_files(backup_src)
        after = _count_files(restored_src)
        info["source_files_backup"] = before
        info["source_files_restored"] = after
        if after == 0 or before != after:
            raise StepFailure(
                f"source file count mismatch: backup={before}, restored={after}"
            )
        return f"source files: backup={before} restored={after} (match)"

    try:
        ok = _timed_step("backup.py (fresh backup)", steps, do_backup)
        if ok:
            ok = _timed_step("restore.py (restore into _restore_test)", steps, do_restore)
        if ok:
            ok = _timed_step("verify restored DB (sqlite3 integrity + tables)", steps, do_verify_db)
        if ok:
            ok = _timed_step("verify source file count matches backup", steps, do_verify_sources)
    finally:
        if not keep:
            shutil.rmtree(RESTORE_DIR, ignore_errors=True)
    cleaned_up = not RESTORE_DIR.exists()
    total = time.perf_counter() - started
    passed = len(steps) == 4 and all(step[1] for step in steps)
    exit_code = 0 if passed else 1

    required_status = []
    for table in REQUIRED_TABLES:
        status = "MISSING" if table in (info["missing_tables"] or []) else "OK"
        required_status.append(f"{table}={status}")

    def fmt_size(value):
        if value is None:
            return "n/a"
        return f"{value} bytes ({value / (1024 * 1024):.2f} MB)"

    report_lines = [
        "BACKUP & RESTORE REHEARSAL — R0-15",
        "=" * 70,
        f"Timestamp: {timestamp}",
        f"Result: {'PASS' if passed else 'FAIL'}",
        f"Exit code: {exit_code}",
        "",
        f"Backup path: {info['backup_path'] or 'n/a'}",
        f"Restore path: {info['restore_path']}",
        f"Restore cleaned up: {'yes' if cleaned_up else 'no (kept)'}",
        "",
        f"DB size before: {fmt_size(info['db_size_before'])}",
        f"DB size after: {fmt_size(info['db_size_after'])}",
        f"Integrity check: {info['integrity'] or 'n/a'}",
        f"Table count after restore: {info['table_count'] if info['table_count'] is not None else 'n/a'}",
        f"Required tables: {', '.join(required_status)}",
        f"Source file count: backup={info['source_files_backup']} "
        f"restored={info['source_files_restored']}",
        "",
        "Timings:",
    ]
    for name, _ok, secs, _detail in steps:
        report_lines.append(f"  {name}: {secs:.2f}s")
    report_lines.append(f"  total: {total:.2f}s")
    report_lines.append("")
    report_lines.append("Step results:")
    for idx, (name, ok, secs, detail) in enumerate(steps, 1):
        report_lines.append(
            f"  [{idx}/{len(steps)}] {'PASS' if ok else 'FAIL'}  {name}  ({secs:.2f}s)"
        )
        if detail:
            report_lines.append(f"          {detail}")
    if info["restore_stdout"]:
        report_lines.append("")
        report_lines.append("--- restore.py output ---")
        report_lines.extend("  " + line for line in info["restore_stdout"].strip().splitlines())
    report_lines.append("")
    report = "\n".join(report_lines)

    print(report)
    print()
    print(f"RESULT: {'PASS' if passed else 'FAIL'} (total {total:.2f}s, exit code {exit_code})")

    if report_path is not None:
        report_path = Path(report_path)
        if not report_path.is_absolute():
            report_path = ROOT / report_path
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report + "\n", encoding="utf-8")
        print(f"Report written: {report_path}")

    return exit_code


def main(argv=None):
    parser = argparse.ArgumentParser(description="Backup & restore rehearsal (R0-15).")
    parser.add_argument(
        "--report",
        default=str(DEFAULT_REPORT),
        help="Evidence file path (default: _baseline/restore-rehearsal.txt)",
    )
    parser.add_argument("--no-report", action="store_true", help="Do not write evidence file")
    parser.add_argument("--keep", action="store_true", help="Keep _restore_test/ after rehearsal")
    parser.add_argument("--note", default="restore-rehearsal")
    args = parser.parse_args(argv)

    report_path = None if args.no_report else Path(args.report)
    return run_rehearsal(report_path=report_path, keep=args.keep, note=args.note)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    sys.exit(main())
