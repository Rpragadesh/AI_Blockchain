"""Local SQLite audit-history tests."""

from __future__ import annotations

from fingerprint_ai import audit
from fingerprint_ai.services import analyze_candidate


def _analyze(settings, candidate_id: str) -> dict:
    return analyze_candidate(settings, candidate_id, verify_on_chain=False)


def test_init_db_is_idempotent(settings) -> None:
    audit.init_db(settings)
    audit.init_db(settings)
    assert settings.audit_db_path.exists()
    assert audit.list_audits(settings) == []


def test_save_and_read_round_trip(settings) -> None:
    report = _analyze(settings, "baseline-clone")
    stored = audit.get_audit(settings, report["audit_id"])

    assert stored is not None
    assert stored["audit_id"] == report["audit_id"]
    assert stored["candidate_id"] == "baseline-clone"
    assert stored["candidate_name"] == "Identical baseline clone"
    assert stored["baseline_hash"] == report["baseline"]["fingerprint_hash"]
    assert stored["candidate_hash"] == report["candidate"]["fingerprint_hash"]
    assert stored["agreement"] == 100.0
    assert stored["assessment"] == "no_significant_behavioral_difference"
    assert stored["blockchain_status"] == "not_requested"
    assert stored["report"]["report_schema"] == "model-integrity-audit/1.0"


def test_save_is_idempotent_for_same_audit_id(settings) -> None:
    report = _analyze(settings, "baseline-clone")
    audit.save_audit(settings, report)
    rows = audit.list_audits(settings)
    assert len(rows) == 1


def test_summary_counts(settings) -> None:
    _analyze(settings, "baseline-clone")
    _analyze(settings, "tampered-label-shift")
    summary = audit.audit_summary(settings)

    assert summary["total"] == 2
    assert summary["suspicious"] == 1
    assert summary["failed"] == 0  # chain was not consulted
    assert summary["verified"] == 0


def test_newest_first_and_limit(settings) -> None:
    first = _analyze(settings, "baseline-clone")
    second = _analyze(settings, "tampered-label-shift")

    rows = audit.list_audits(settings, limit=10)
    assert rows[0]["audit_id"] == second["audit_id"]
    # limit is clamped to a minimum of one
    assert len(audit.list_audits(settings, limit=0)) == 1
    assert audit.latest_audit(settings)["audit_id"] == second["audit_id"]
    assert first["audit_id"] in {row["audit_id"] for row in rows}
    assert all("report_json" not in row for row in rows)


def test_get_missing_audit_returns_none(settings) -> None:
    audit.init_db(settings)
    assert audit.get_audit(settings, "audit-missing") is None


def test_recent_history_matches_list(settings) -> None:
    _analyze(settings, "baseline-clone")
    assert audit.recent_history(settings, limit=5) == audit.list_audits(settings, limit=5)
