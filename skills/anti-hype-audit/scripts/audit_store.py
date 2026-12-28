#!/usr/bin/env python3
"""
Lightweight local SQLite store for anti-hype-audit (v2.1).
Persists:
  1. Phase 0 scan snapshots (scans table) — prevents duplicate daily scanning of unchanged repos/commits.
  2. Structured v2 B/C/A + Runnability audit outcomes (audits table) — tracks hype, value lift,
     runnability, grades, and multi-scenario breakdowns over time, and exports JSON for dashboards/Bench sites.
Zero third-party dependencies (Python 3.8+ stdlib sqlite3 only).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any

try:
    import sqlite3
except ModuleNotFoundError:  # e.g., stripped embedded Python (LibreOffice bundle)
    sqlite3 = None  # type: ignore[assignment]

DEFAULT_DB_PATH = Path.home() / ".anti-hype-audit" / "audit.db"

VALID_GRADES = {"S", "A", "B", "C", "D", "F"}
VALID_RUN_STATUSES = {"VERIFIED_PASS", "PARTIAL_BUGS", "BLOCKED_ENV", "BROKEN_OOB"}
VALID_ARCHETYPES = {"research_framework", "tool_or_app", "agent_skill", "wrapper_or_demo"}
VALID_CONFIDENCES = {"High", "Medium", "Low"}

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    target_key TEXT NOT NULL,
    target_raw TEXT NOT NULL,
    source_type TEXT NOT NULL,
    repo_url TEXT,
    commit_sha TEXT NOT NULL DEFAULT '',
    archetype TEXT,
    safety_gate TEXT,
    total_files INTEGER,
    prod_loc INTEGER,
    test_loc INTEGER,
    doc_loc INTEGER,
    inventory_json TEXT NOT NULL,
    static_scan_json TEXT NOT NULL,
    scanned_at TEXT NOT NULL,
    UNIQUE(target_key, commit_sha)
);

CREATE TABLE IF NOT EXISTS audits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    target_key TEXT NOT NULL,
    target_name TEXT NOT NULL,
    repo_url TEXT,
    commit_sha TEXT NOT NULL DEFAULT '',
    archetype TEXT NOT NULL,
    baseline_name TEXT NOT NULL,
    b_score REAL NOT NULL,
    c_score REAL NOT NULL,
    a_oob REAL NOT NULL,
    a_pot REAL,
    delta_v REAL NOT NULL,
    delta_h REAL NOT NULL,
    fulfillment TEXT NOT NULL,
    runnability REAL NOT NULL,
    run_status TEXT NOT NULL,
    grade TEXT NOT NULL,
    confidence TEXT NOT NULL,
    tldr TEXT NOT NULL,
    scenarios_json TEXT NOT NULL DEFAULT '[]',
    report_path TEXT,
    audited_at TEXT NOT NULL,
    UNIQUE(target_key, commit_sha)
);

CREATE INDEX IF NOT EXISTS idx_scans_target_date ON scans(target_key, scanned_at DESC);
CREATE INDEX IF NOT EXISTS idx_audits_target_date ON audits(target_key, audited_at DESC);
CREATE INDEX IF NOT EXISTS idx_audits_grade ON audits(grade, audited_at DESC);
"""


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except Exception:
                pass


def connect_db(db_path: Path) -> Any:
    if sqlite3 is None:
        raise RuntimeError(
            "Python standard library module 'sqlite3' is unavailable in this interpreter "
            f"({sys.executable}). Please run audit_store.py with a standard CPython installation."
        )
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.executescript(SCHEMA_SQL)
    return conn


def _normalize_utc_iso(raw: str | None) -> str:
    if not raw:
        return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    ts = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=dt.timezone.utc)
    return ts.astimezone(dt.timezone.utc).isoformat(timespec="seconds")


def compute_bca_metrics(b: float, c: float, a: float) -> tuple[float, float, str]:
    """Deterministically compute (delta_v, delta_h, fulfillment) per v2 scoring rubric."""
    delta_v = round(a - b, 2)
    delta_h = round(max(0.0, c - a), 2)
    if c <= b:
        fulfillment = "N/A"
    elif a < b:
        fulfillment = "0% (negative)"
    elif a > c:
        fulfillment = ">100%"
    else:
        pct = int(round(((a - b) / (c - b)) * 100))
        fulfillment = f"{pct}%"
    return delta_v, delta_h, fulfillment


def cmd_check(conn: sqlite3.Connection, target_key: str, commit_sha: str, max_age_days: int | None) -> dict[str, Any]:
    now = dt.datetime.now(dt.timezone.utc)
    if commit_sha:
        scan_row = conn.execute(
            "SELECT * FROM scans WHERE target_key = ? AND commit_sha = ? ORDER BY scanned_at DESC LIMIT 1",
            (target_key, commit_sha),
        ).fetchone()
        audit_row = conn.execute(
            "SELECT * FROM audits WHERE target_key = ? AND commit_sha = ? ORDER BY audited_at DESC LIMIT 1",
            (target_key, commit_sha),
        ).fetchone()
    else:
        scan_row = conn.execute(
            "SELECT * FROM scans WHERE target_key = ? ORDER BY scanned_at DESC LIMIT 1",
            (target_key,),
        ).fetchone()
        audit_row = conn.execute(
            "SELECT * FROM audits WHERE target_key = ? ORDER BY audited_at DESC LIMIT 1",
            (target_key,),
        ).fetchone()

    def _is_fresh(iso_ts: str | None) -> bool:
        if not iso_ts:
            return False
        if max_age_days is None:
            return True
        try:
            ts = dt.datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=dt.timezone.utc)
            return (now - ts).total_seconds() <= max_age_days * 86400
        except ValueError:
            return False

    scan_hit = bool(scan_row) and _is_fresh(scan_row["scanned_at"])
    audit_hit = bool(audit_row) and _is_fresh(audit_row["audited_at"])
    same_commit = bool(scan_row and audit_row and scan_row["commit_sha"] == audit_row["commit_sha"])

    return {
        "target_key": target_key,
        "commit_sha": commit_sha,
        "scan_cached": scan_hit,
        "audit_cached": audit_hit,
        "should_skip": scan_hit and audit_hit and same_commit,
        "latest_scan": {
            "commit_sha": scan_row["commit_sha"],
            "archetype": scan_row["archetype"],
            "safety_gate": scan_row["safety_gate"],
            "scanned_at": scan_row["scanned_at"],
        } if scan_row else None,
        "latest_audit": {
            "commit_sha": audit_row["commit_sha"],
            "grade": audit_row["grade"],
            "b_score": audit_row["b_score"],
            "c_score": audit_row["c_score"],
            "a_oob": audit_row["a_oob"],
            "a_pot": audit_row["a_pot"],
            "delta_v": audit_row["delta_v"],
            "delta_h": audit_row["delta_h"],
            "fulfillment": audit_row["fulfillment"],
            "runnability": audit_row["runnability"],
            "run_status": audit_row["run_status"],
            "audited_at": audit_row["audited_at"],
        } if audit_row else None,
    }


def cmd_save_scan(conn: sqlite3.Connection, inv_path: Path, scan_path: Path) -> dict[str, Any]:
    inv = json.loads(inv_path.read_text(encoding="utf-8-sig"))
    scan = json.loads(scan_path.read_text(encoding="utf-8-sig"))
    if not isinstance(inv, dict) or not isinstance(scan, dict):
        raise ValueError("Both inventory JSON and static scan JSON must be JSON objects.")

    target_key = inv.get("target_key") or f"raw:{inv.get('target_raw', 'unknown')}"
    repo_url = (inv.get("github") or {}).get("web_url") or inv.get("target_raw")
    commit_sha = (inv.get("git_meta") or {}).get("commit_sha") or inv.get("content_sha256") or ""
    inv_block = inv.get("inventory") or {}
    archetype = inv_block.get("inferred_archetype") or inv_block.get("inferred_category") or "unknown"
    line_stats = scan.get("line_stats") or {}
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

    conn.execute(
        """
        INSERT INTO scans (
            target_key, target_raw, source_type, repo_url, commit_sha,
            archetype, safety_gate, total_files, prod_loc, test_loc, doc_loc,
            inventory_json, static_scan_json, scanned_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(target_key, commit_sha) DO UPDATE SET
            target_raw=excluded.target_raw,
            source_type=excluded.source_type,
            repo_url=excluded.repo_url,
            archetype=excluded.archetype,
            safety_gate=excluded.safety_gate,
            total_files=excluded.total_files,
            prod_loc=excluded.prod_loc,
            test_loc=excluded.test_loc,
            doc_loc=excluded.doc_loc,
            inventory_json=excluded.inventory_json,
            static_scan_json=excluded.static_scan_json,
            scanned_at=excluded.scanned_at
        """,
        (
            target_key,
            inv.get("target_raw", ""),
            inv.get("source_type", "unknown"),
            repo_url,
            commit_sha,
            archetype,
            scan.get("safety_gate", "UNKNOWN"),
            int(inv_block.get("total_files", 0)),
            int(line_stats.get("code_non_empty", 0)),
            int(line_stats.get("test_non_empty", 0)),
            int(line_stats.get("doc_non_empty", 0)),
            json.dumps(inv, ensure_ascii=False),
            json.dumps(scan, ensure_ascii=False),
            now,
        ),
    )
    conn.commit()
    return {"status": "saved_scan", "target_key": target_key, "commit_sha": commit_sha, "scanned_at": now}


def cmd_save_audit(conn: sqlite3.Connection, audit_path: Path) -> dict[str, Any]:
    data = json.loads(audit_path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("Audit JSON must be an object.")

    required = ["target_key", "target_name", "archetype", "baseline_name", "b_score", "c_score", "a_oob", "runnability", "run_status", "grade", "confidence", "tldr"]
    missing = [k for k in required if k not in data]
    if missing:
        raise ValueError(f"Missing required audit fields: {', '.join(missing)}")

    archetype = str(data["archetype"])
    run_status = str(data["run_status"])
    grade = str(data["grade"])
    confidence = str(data["confidence"])
    if archetype not in VALID_ARCHETYPES:
        raise ValueError(f"Invalid archetype '{archetype}'. Must be one of: {sorted(VALID_ARCHETYPES)}")
    if run_status not in VALID_RUN_STATUSES:
        raise ValueError(f"Invalid run_status '{run_status}'. Must be one of: {sorted(VALID_RUN_STATUSES)}")
    if grade not in VALID_GRADES:
        raise ValueError(f"Invalid grade '{grade}'. Must be one of: {sorted(VALID_GRADES)}")
    if confidence not in VALID_CONFIDENCES:
        raise ValueError(f"Invalid confidence '{confidence}'. Must be one of: {sorted(VALID_CONFIDENCES)}")

    b = float(data["b_score"])
    c = float(data["c_score"])
    a_oob = float(data["a_oob"])
    a_pot = float(data["a_pot"]) if data.get("a_pot") is not None else None
    runnability = float(data["runnability"])
    for label, val in (("b_score", b), ("c_score", c), ("a_oob", a_oob), ("runnability", runnability)):
        if not (0.0 <= val <= 10.0):
            raise ValueError(f"{label} must be in [0, 10], got {val}")
    if a_pot is not None and not (0.0 <= a_pot <= 10.0):
        raise ValueError(f"a_pot must be in [0, 10], got {a_pot}")
    if runnability < 5.0 and grade in {"S", "A"}:
        raise ValueError("Combined grade cannot exceed 'B' when runnability R < 5.0 (per scoring rubric).")

    delta_v, delta_h, fulfillment = compute_bca_metrics(b, c, a_oob)
    commit_sha = str(data.get("commit_sha") or "")
    scenarios = data.get("scenarios") if isinstance(data.get("scenarios"), list) else []
    audited_at = _normalize_utc_iso(str(data["audited_at"]) if data.get("audited_at") else None)

    conn.execute(
        """
        INSERT INTO audits (
            target_key, target_name, repo_url, commit_sha, archetype,
            baseline_name, b_score, c_score, a_oob, a_pot,
            delta_v, delta_h, fulfillment, runnability, run_status,
            grade, confidence, tldr, scenarios_json, report_path, audited_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(target_key, commit_sha) DO UPDATE SET
            target_name=excluded.target_name,
            repo_url=excluded.repo_url,
            archetype=excluded.archetype,
            baseline_name=excluded.baseline_name,
            b_score=excluded.b_score,
            c_score=excluded.c_score,
            a_oob=excluded.a_oob,
            a_pot=excluded.a_pot,
            delta_v=excluded.delta_v,
            delta_h=excluded.delta_h,
            fulfillment=excluded.fulfillment,
            runnability=excluded.runnability,
            run_status=excluded.run_status,
            grade=excluded.grade,
            confidence=excluded.confidence,
            tldr=excluded.tldr,
            scenarios_json=excluded.scenarios_json,
            report_path=excluded.report_path,
            audited_at=excluded.audited_at
        """,
        (
            str(data["target_key"]),
            str(data["target_name"]),
            data.get("repo_url"),
            commit_sha,
            str(data["archetype"]),
            str(data["baseline_name"]),
            b,
            c,
            a_oob,
            a_pot,
            delta_v,
            delta_h,
            fulfillment,
            runnability,
            str(data["run_status"]),
            str(data["grade"]),
            str(data["confidence"]),
            str(data["tldr"]),
            json.dumps(scenarios, ensure_ascii=False),
            data.get("report_path"),
            audited_at,
        ),
    )
    conn.commit()
    return {
        "status": "saved_audit",
        "target_key": data["target_key"],
        "commit_sha": commit_sha,
        "delta_v": delta_v,
        "delta_h": delta_h,
        "fulfillment": fulfillment,
        "grade": data["grade"],
        "audited_at": audited_at,
    }


def _row_to_audit(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "target_key": row["target_key"],
        "target_name": row["target_name"],
        "repo_url": row["repo_url"],
        "commit_sha": row["commit_sha"],
        "archetype": row["archetype"],
        "baseline_name": row["baseline_name"],
        "b_score": row["b_score"],
        "c_score": row["c_score"],
        "a_oob": row["a_oob"],
        "a_pot": row["a_pot"],
        "delta_v": row["delta_v"],
        "delta_h": row["delta_h"],
        "fulfillment": row["fulfillment"],
        "runnability": row["runnability"],
        "run_status": row["run_status"],
        "grade": row["grade"],
        "confidence": row["confidence"],
        "tldr": row["tldr"],
        "scenarios": json.loads(row["scenarios_json"] or "[]"),
        "report_path": row["report_path"],
        "audited_at": row["audited_at"],
    }


def cmd_list(conn: sqlite3.Connection, latest_only: bool, grade: str | None, limit: int) -> dict[str, Any]:
    if latest_only:
        sql = """
            SELECT * FROM (
                SELECT a.*,
                       ROW_NUMBER() OVER (PARTITION BY a.target_key ORDER BY a.audited_at DESC, a.id DESC) AS rn
                FROM audits a
            ) ranked
            WHERE ranked.rn = 1
        """
        alias = "ranked"
    else:
        sql = "SELECT * FROM audits a"
        alias = "a"
    params: list[Any] = []
    if grade:
        sql += f" {'AND' if latest_only else 'WHERE'} {alias}.grade = ?"
        params.append(grade)
    sql += f" ORDER BY {alias}.audited_at DESC, {alias}.id DESC LIMIT ?"
    params.append(limit)
    rows = conn.execute(sql, params).fetchall()
    return {"count": len(rows), "audits": [_row_to_audit(r) for r in rows]}


def cmd_history(conn: sqlite3.Connection, target_key: str) -> dict[str, Any]:
    scans = conn.execute(
        "SELECT commit_sha, archetype, safety_gate, total_files, prod_loc, test_loc, doc_loc, scanned_at "
        "FROM scans WHERE target_key = ? ORDER BY scanned_at DESC",
        (target_key,),
    ).fetchall()
    audits = conn.execute(
        "SELECT * FROM audits WHERE target_key = ? ORDER BY audited_at DESC",
        (target_key,),
    ).fetchall()
    return {
        "target_key": target_key,
        "scans": [dict(r) for r in scans],
        "audits": [_row_to_audit(r) for r in audits],
    }


def main() -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Local SQLite persistence & incremental dedupe store for anti-hype-audit.")
    parser.add_argument("--db", default=str(DEFAULT_DB_PATH), help=f"SQLite DB path (default: {DEFAULT_DB_PATH})")
    sub = parser.add_subparsers(dest="command", required=True)

    p_chk = sub.add_parser("check", help="Check if target/commit was already scanned or audited")
    p_chk.add_argument("--target-key", required=True, help="Canonical key, e.g. github:owner/repo")
    p_chk.add_argument("--commit", default="", help="Optional commit SHA for exact match")
    p_chk.add_argument("--max-age-days", type=int, help="Optional freshness window in days")

    p_scan = sub.add_parser("save-scan", help="Persist Phase 0 inventory.json + static_scan.json")
    p_scan.add_argument("--inventory", required=True, help="Path to inventory.json")
    p_scan.add_argument("--static", "--static-scan", dest="static_scan", required=True, help="Path to static_scan.json")

    p_aud = sub.add_parser("save-audit", help="Persist structured v2 B/C/A + Runnability audit JSON")
    p_aud.add_argument("--json", required=True, dest="audit_json", help="Path to structured audit JSON")

    p_ls = sub.add_parser("list", help="List stored audit results")
    p_ls.add_argument("--all-versions", action="store_true", help="Include historical commits, not only latest per target")
    p_ls.add_argument("--grade", help="Filter by combined grade (S/A/B/C/D/F)")
    p_ls.add_argument("--limit", type=int, default=100, help="Max records to return")

    p_exp = sub.add_parser("export", help="Export latest audit records as JSON (ready for Bench dashboards)")
    p_exp.add_argument("--out", required=True, help="Output JSON file path")
    p_exp.add_argument("--all-versions", action="store_true", help="Export all historical versions")

    p_hist = sub.add_parser("history", help="Show scan and audit evolution history for one target_key")
    p_hist.add_argument("--target-key", required=True, help="Canonical target_key")

    args = parser.parse_args()
    conn = None
    try:
        conn = connect_db(Path(args.db).expanduser().resolve())
        if args.command == "check":
            out = cmd_check(conn, args.target_key, args.commit, args.max_age_days)
        elif args.command == "save-scan":
            out = cmd_save_scan(conn, Path(args.inventory).resolve(), Path(args.static_scan).resolve())
        elif args.command == "save-audit":
            out = cmd_save_audit(conn, Path(args.audit_json).resolve())
        elif args.command == "list":
            out = cmd_list(conn, latest_only=not args.all_versions, grade=args.grade, limit=args.limit)
        elif args.command == "export":
            out = cmd_list(conn, latest_only=not args.all_versions, grade=None, limit=10_000)
            out["exported_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            out_path = Path(args.out).resolve()
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        elif args.command == "history":
            out = cmd_history(conn, args.target_key)
        else:
            raise ValueError(f"Unknown command: {args.command}")
    except Exception as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    finally:
        if conn is not None:
            conn.close()

    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
