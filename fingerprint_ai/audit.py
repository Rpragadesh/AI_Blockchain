"""SQLite-backed local audit history.

This database is a convenient local history, not an independently tamper-proof
ledger.  Only fingerprint hashes and verification metadata are anchored
on-chain; full reports live off-chain.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import Settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS audits (
    audit_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    model_id TEXT NOT NULL,
    candidate_id TEXT NOT NULL,
    candidate_name TEXT NOT NULL,
    baseline_hash TEXT NOT NULL,
    candidate_hash TEXT NOT NULL,
    agreement REAL,
    anomaly_count INTEGER,
    assessment TEXT NOT NULL,
    blockchain_status TEXT NOT NULL,
    transaction_hash TEXT,
    report_path TEXT,
    report_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audits_created_at ON audits(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audits_candidate_id ON audits(candidate_id);
"""


def _connect(settings: Settings) -> sqlite3.Connection:
    settings.audit_db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(settings.audit_db_path, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def init_db(settings: Settings) -> None:
    with _connect(settings) as connection:
        connection.executescript(SCHEMA)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save_audit(settings: Settings, report: dict) -> str:
    """Persist a report summary plus the full JSON document."""
    init_db(settings)
    blockchain = report.get("blockchain_verification", {})
    agreement = (
        report.get("fingerprint_comparison", {}).get("agreement", {}).get(
            "agreement_percentage"
        )
    )
    anomaly_count = report.get("fingerprint_comparison", {}).get("anomaly_count", 0)
    assessment = report.get("final_assessment", {}).get("assessment", "inconclusive")
    with _connect(settings) as connection:
        connection.execute(
            """
            INSERT OR REPLACE INTO audits (
                audit_id, created_at, model_id, candidate_id, candidate_name,
                baseline_hash, candidate_hash, agreement, anomaly_count,
                assessment, blockchain_status, transaction_hash, report_path,
                report_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report["audit_id"],
                report["created_at"],
                report["model_id"],
                report["candidate"]["candidate_id"],
                report["candidate"]["display_name"],
                report["baseline"]["fingerprint_hash"],
                report["candidate"]["fingerprint_hash"],
                float(agreement) if agreement is not None else None,
                int(anomaly_count),
                assessment,
                blockchain.get("status", "unavailable"),
                blockchain.get("transaction_hash"),
                report.get("report_path"),
                json.dumps(report, sort_keys=True),
            ),
        )
        connection.commit()
    return report["audit_id"]


def list_audits(settings: Settings, limit: int = 50) -> list[dict]:
    init_db(settings)
    limit = max(1, min(int(limit), 200))
    with _connect(settings) as connection:
        rows = connection.execute(
            """
            SELECT audit_id, created_at, model_id, candidate_id, candidate_name,
                   baseline_hash, candidate_hash, agreement, anomaly_count,
                   assessment, blockchain_status, transaction_hash, report_path
            FROM audits ORDER BY created_at DESC, rowid DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_audit(settings: Settings, audit_id: str) -> dict | None:
    init_db(settings)
    with _connect(settings) as connection:
        row = connection.execute(
            "SELECT * FROM audits WHERE audit_id = ?", (audit_id,)
        ).fetchone()
    if row is None:
        return None
    payload = dict(row)
    try:
        payload["report"] = json.loads(payload.pop("report_json"))
    except json.JSONDecodeError:
        payload["report"] = None
    return payload


def latest_audit(settings: Settings) -> dict | None:
    audits = list_audits(settings, limit=1)
    return audits[0] if audits else None


def audit_summary(settings: Settings) -> dict:
    init_db(settings)
    with _connect(settings) as connection:
        row = connection.execute(
            """
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN assessment = 'verification_failed' THEN 1 ELSE 0 END)
                       AS failed,
                   SUM(CASE WHEN assessment = 'suspicious_behavioral_change' THEN 1 ELSE 0 END)
                       AS suspicious,
                   SUM(CASE WHEN blockchain_status = 'verified' THEN 1 ELSE 0 END)
                       AS verified
            FROM audits
            """
        ).fetchone()
    return {
        "total": int(row["total"] or 0),
        "failed": int(row["failed"] or 0),
        "suspicious": int(row["suspicious"] or 0),
        "verified": int(row["verified"] or 0),
    }


def recent_history(settings: Settings, limit: int = 8) -> list[dict]:
    return list_audits(settings, limit=limit)
