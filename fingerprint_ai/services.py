"""Application services: bootstrap, analysis orchestration, chain anchoring."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import audit
from .blockchain import BlockchainError, BlockchainRegistry
from .comparator import compare_fingerprints, finalize_assessment
from .config import Settings, thresholds_from_settings
from .dataset import create_reference_dataset, load_reference_dataset
from .fingerprint import (
    Fingerprint,
    compute_fingerprint,
    load_fingerprint,
    save_fingerprint,
    sha256_file,
)
from .models import (
    CandidateError,
    generate_sample_candidates,
    get_candidate_entry,
    list_candidates,
    load_baseline,
    load_candidate_model,
    sha256_file as model_sha256,
    train_baseline_estimator,
)
from .reports import build_report, new_audit_id, save_report

logger = logging.getLogger(__name__)


class BaselineIntegrityError(RuntimeError):
    """The trusted baseline cannot be established or validated."""


class AnalysisError(RuntimeError):
    """A candidate analysis could not be completed."""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _candidate_fingerprint_path(settings: Settings, candidate_id: str) -> Path:
    from .models import CANDIDATE_ID_PATTERN

    if not CANDIDATE_ID_PATTERN.match(candidate_id):
        raise CandidateError("Invalid candidate identifier")
    return settings.fingerprints_dir / "candidates" / f"{candidate_id}.json"


def _baseline_fingerprint_meta(
    fingerprint: Fingerprint, reference_metadata: dict
) -> dict:
    return {
        "fingerprint_hash": fingerprint.fingerprint_hash,
        "schema": fingerprint.document["fingerprint_schema"],
        "file": "baseline_fingerprint.json",
        "reference_dataset_sha256": reference_metadata["sha256"],
        "generated_at": _now_iso(),
        "model_id": fingerprint.model_id,
    }


def ensure_bootstrap(
    settings: Settings, force: bool = False, regenerate_candidates: bool = False
) -> dict:
    """Create reference data, trusted baseline, fingerprint, and demo candidates."""
    settings.ensure_directories()
    audit.init_db(settings)
    create_reference_dataset(settings, force=False)
    reference = load_reference_dataset(settings)

    baseline_ready = _baseline_files_ready(settings)
    if force or not baseline_ready:
        logger.info("Training trusted baseline model")
        estimator, metadata = train_baseline_estimator(settings, reference)
        fingerprint = compute_fingerprint(
            estimator,
            reference,
            settings,
            model_id=settings.model_id,
            artifact_path=settings.baseline_artifact,
        )
        save_fingerprint(fingerprint, settings.baseline_fingerprint_file)
        metadata["fingerprint"] = _baseline_fingerprint_meta(
            fingerprint, reference.metadata
        )
        metadata["reference_dataset"] = {
            "dataset_id": reference.metadata["dataset_id"],
            "n_samples": reference.metadata["n_samples"],
            "sha256": reference.metadata["sha256"],
        }
        settings.baseline_metadata.write_text(
            json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        baseline_ready = True
        regenerate_candidates = True

    # Validate the stored trusted fingerprint on every bootstrap.
    load_trusted_baseline(settings)

    registry = settings.candidate_registry_file
    if regenerate_candidates or not registry.exists():
        logger.info("Generating demonstration candidate models")
        loaded = load_baseline(settings)
        generate_sample_candidates(settings, reference, loaded.estimator)

    # Seed a couple of demo audit records when none exist (useful for fresh/serverless deploys).
    try:
        if not audit.list_audits(settings, limit=1):
            for candidate in list_candidates(settings)[:2]:
                try:
                    analyze_candidate(settings, candidate["candidate_id"], verify_on_chain=False)
                except Exception:
                    logger.warning("Could not seed demo audit for %s", candidate.get("candidate_id"))
    except Exception:
        logger.warning("Could not seed demo audit records")

    return baseline_status(settings)


def _baseline_files_ready(settings: Settings) -> bool:
    return (
        settings.baseline_artifact.exists()
        and settings.baseline_metadata.exists()
        and settings.baseline_fingerprint_file.exists()
    )


def load_trusted_baseline(settings: Settings) -> tuple[Fingerprint, dict]:
    """Load and cross-check the trusted baseline fingerprint and artifact.

    The stored fingerprint is not silently recomputed: fingerprints must remain
    stable across library upgrades so the on-chain anchor stays meaningful.
    Instead, its embedded SHA-256, artifact hash, reference dataset hash and
    logical model id are all verified.
    """
    if not _baseline_files_ready(settings):
        raise BaselineIntegrityError(
            "Trusted baseline is not initialized. Run the bootstrap step."
        )
    try:
        metadata = json.loads(settings.baseline_metadata.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BaselineIntegrityError("Baseline metadata is unreadable") from exc

    if metadata.get("model_id") != settings.model_id:
        raise BaselineIntegrityError(
            "Baseline metadata model id does not match MODEL_ID configuration"
        )

    actual_artifact_hash = model_sha256(settings.baseline_artifact)
    if actual_artifact_hash != metadata.get("artifact_sha256"):
        raise BaselineIntegrityError(
            "Trusted baseline artifact has changed on disk and no longer matches "
            "the recorded artifact hash. Refusing to treat it as trusted."
        )

    try:
        fingerprint = load_fingerprint(settings.baseline_fingerprint_file)
    except Exception as exc:  # noqa: BLE001
        raise BaselineIntegrityError(str(exc)) from exc

    if fingerprint.model_id != settings.model_id:
        raise BaselineIntegrityError("Baseline fingerprint belongs to a different model id")
    if fingerprint.artifact_sha256 != metadata.get("artifact_sha256"):
        raise BaselineIntegrityError(
            "Baseline fingerprint was generated from a different artifact"
        )
    reference_meta = json.loads(settings.reference_meta.read_text(encoding="utf-8"))
    if fingerprint.document["reference"]["sha256"] != reference_meta.get("sha256"):
        raise BaselineIntegrityError(
            "Baseline fingerprint references a different reference dataset"
        )
    return fingerprint, metadata


def baseline_status(settings: Settings) -> dict:
    """Dashboard-safe baseline status (never raises)."""
    result = {
        "ready": False,
        "model_id": settings.model_id,
        "display_name": settings.display_name,
        "artifact_exists": settings.baseline_artifact.exists(),
        "artifact_sha256": None,
        "fingerprint_hash": None,
        "trained_at": None,
        "algorithm": None,
        "reference": None,
        "candidate_count": 0,
        "error": None,
        "registration": None,
    }
    try:
        fingerprint, metadata = load_trusted_baseline(settings)
        result.update(
            {
                "ready": True,
                "artifact_sha256": metadata.get("artifact_sha256"),
                "fingerprint_hash": fingerprint.fingerprint_hash,
                "trained_at": metadata.get("trained_at"),
                "algorithm": metadata.get("algorithm"),
                "reference": metadata.get("reference_dataset"),
                "registration": metadata.get("blockchain_registration"),
            }
        )
    except (BaselineIntegrityError, OSError, json.JSONDecodeError) as exc:
        result["error"] = str(exc)
    try:
        result["candidate_count"] = len(list_candidates(settings))
    except (CandidateError, OSError, json.JSONDecodeError):
        result["candidate_count"] = 0
    return result


def retrain_baseline(settings: Settings) -> dict:
    """Explicit trusted-baseline replacement initiated by an operator.

    This does not overwrite an on-chain record. If the old fingerprint was
    registered, the blockchain page will show a mismatch until an authorized
    owner update is performed.
    """
    ensure_bootstrap(settings, force=True)
    return baseline_status(settings)


def analyze_candidate(
    settings: Settings, candidate_id: str, *, verify_on_chain: bool = True
) -> dict:
    """Full baseline-vs-candidate analysis with audit persistence."""
    baseline, baseline_metadata = load_trusted_baseline(settings)
    reference = load_reference_dataset(settings)
    try:
        model, candidate_entry = load_candidate_model(settings, candidate_id)
    except CandidateError as exc:
        raise AnalysisError(str(exc)) from exc

    try:
        candidate_fingerprint = compute_fingerprint(
            model,
            reference,
            settings,
            model_id=settings.model_id,
            artifact_path=settings.candidates_dir / candidate_entry["artifact_file"],
        )
    except Exception as exc:  # noqa: BLE001
        raise AnalysisError(f"Could not fingerprint candidate: {exc}") from exc

    save_fingerprint(
        candidate_fingerprint,
        _candidate_fingerprint_path(settings, candidate_id),
    )
    thresholds = thresholds_from_settings(settings)
    try:
        comparison = compare_fingerprints(baseline, candidate_fingerprint, thresholds)
    except Exception as exc:  # noqa: BLE001
        raise AnalysisError(f"Fingerprints could not be compared: {exc}") from exc

    registry = BlockchainRegistry(settings)
    if verify_on_chain:
        try:
            blockchain = registry.verify_fingerprint(
                settings.model_id, baseline.fingerprint_hash, candidate_fingerprint.fingerprint_hash
            )
        except Exception as exc:  # noqa: BLE001
            blockchain = {
                "status": "unavailable",
                "verified": False,
                "registered": False,
                "registered_hash": None,
                "candidate_hash": candidate_fingerprint.fingerprint_hash,
                "baseline_anchor_match": None,
                "error": f"Blockchain verification failed: {type(exc).__name__}",
                "record": {},
            }
    else:
        blockchain = {
            "status": "not_requested",
            "verified": False,
            "registered": False,
            "registered_hash": None,
            "candidate_hash": candidate_fingerprint.fingerprint_hash,
            "baseline_anchor_match": None,
            "error": "Blockchain verification was not requested.",
            "record": {},
        }

    registration = baseline_metadata.get("blockchain_registration") or {}
    blockchain["registration_transaction_hash"] = registration.get("transaction_hash")
    blockchain["transaction_hash"] = registration.get("transaction_hash")
    blockchain["transaction_note"] = (
        "This is the transaction that registered the trusted baseline; fingerprint "
        "verification is a read-only contract call and creates no transaction."
    )

    assessment = finalize_assessment(comparison, blockchain)
    audit_id = new_audit_id()
    report = build_report(
        settings,
        audit_id=audit_id,
        baseline=baseline,
        candidate=candidate_fingerprint,
        candidate_entry=candidate_entry,
        comparison=comparison,
        blockchain_result=blockchain,
        baseline_metadata=baseline_metadata,
        reference_metadata=reference.metadata,
        assessment=assessment,
    )
    save_report(settings, report)
    audit.save_audit(settings, report)
    logger.info(
        "Audit %s completed for candidate %s: %s",
        audit_id,
        candidate_id,
        assessment["assessment"],
    )
    return report


def register_baseline_on_chain(settings: Settings) -> dict:
    baseline, metadata = load_trusted_baseline(settings)
    registry = BlockchainRegistry(settings)
    record = registry.get_record(settings.model_id)
    if record["status"] == "registered":
        if record["fingerprint_hash"] == "0x" + baseline.fingerprint_hash:
            return {
                "status": "already_registered",
                "message": "This baseline fingerprint is already registered on-chain.",
                "record": record,
                "transaction_hash": (metadata.get("blockchain_registration") or {}).get(
                    "transaction_hash"
                ),
            }
        raise BaselineIntegrityError(
            "A different fingerprint is already registered for this model. Use the "
            "authorized owner-update operation instead of overwriting it."
        )

    metadata_uri = (
        f"reference:{metadata.get('reference_dataset', {}).get('dataset_id', 'unknown')}"
    )
    try:
        result = registry.register_baseline(
            settings.model_id, baseline.fingerprint_hash, metadata_uri
        )
    except BlockchainError as exc:
        raise BaselineIntegrityError(str(exc)) from exc

    metadata["blockchain_registration"] = {
        "transaction_hash": result["transaction_hash"],
        "block_number": result["block_number"],
        "contract_address": registry.status().get("contract_address"),
        "chain_id": result["chain_id"],
        "registered_at": _now_iso(),
        "fingerprint_hash": baseline.fingerprint_hash,
        "metadata_uri": metadata_uri,
    }
    settings.baseline_metadata.write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    result["status"] = "registered"
    result["message"] = "Trusted baseline fingerprint registered on-chain."
    return result


def update_registered_baseline(settings: Settings, reason: str) -> dict:
    baseline, metadata = load_trusted_baseline(settings)
    registry = BlockchainRegistry(settings)
    try:
        result = registry.update_baseline(
            settings.model_id, baseline.fingerprint_hash, reason, reason[:200]
        )
    except BlockchainError as exc:
        raise BaselineIntegrityError(str(exc)) from exc
    metadata.setdefault("blockchain_updates", []).append(
        {
            "transaction_hash": result["transaction_hash"],
            "block_number": result["block_number"],
            "updated_at": _now_iso(),
            "reason": reason,
            "fingerprint_hash": baseline.fingerprint_hash,
        }
    )
    settings.baseline_metadata.write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    result["status"] = "updated"
    result["message"] = "Registered fingerprint updated with owner authorization."
    return result


def blockchain_overview(settings: Settings) -> dict:
    registry = BlockchainRegistry(settings)
    status = registry.status()
    record = registry.get_record(settings.model_id) if status["available"] else None
    baseline_hash = None
    anchor_match = None
    registration = None
    updates: list[dict] = []
    try:
        baseline, metadata = load_trusted_baseline(settings)
        baseline_hash = baseline.fingerprint_hash
        registration = metadata.get("blockchain_registration")
        updates = metadata.get("blockchain_updates", [])
        if record and record.get("exists"):
            anchor_match = record.get("fingerprint_hash") == "0x" + baseline_hash
    except Exception:  # noqa: BLE001
        baseline_hash = None
    return {
        "status": status,
        "record": record,
        "model_id": settings.model_id,
        "baseline_fingerprint_hash": baseline_hash,
        "anchor_matches_baseline": anchor_match,
        "registration": registration,
        "updates": updates,
        "deployment": registry.deployment_info(),
        "rpc_url": settings.rpc_url,
        "write_key_configured": bool(settings.blockchain_private_key),
        "ownership_note": (
            "The registry has an owner and authorized registrars. Only the owner can "
            "update an existing trusted fingerprint; duplicate registration is rejected."
        ),
    }


def dashboard_context(settings: Settings) -> dict:
    baseline = baseline_status(settings)
    summary = audit.audit_summary(settings)
    latest = audit.latest_audit(settings)
    latest_report = None
    if latest:
        stored = audit.get_audit(settings, latest["audit_id"])
        if stored:
            latest_report = stored.get("report")
    chain = BlockchainRegistry(settings).status()
    candidates = list_candidates(settings)
    for candidate in candidates:
        try:
            fingerprint_file = _candidate_fingerprint_path(
                settings, candidate.get("candidate_id", "")
            )
        except CandidateError:
            candidate["fingerprint"] = False
        else:
            candidate["fingerprint"] = fingerprint_file.exists()
    return {
        "baseline": baseline,
        "candidate_count": len(candidates),
        "candidates": candidates,
        "audit_summary": summary,
        "latest_audit": latest,
        "latest_report": latest_report,
        "recent_audits": audit.recent_history(settings, limit=8),
        "blockchain": chain,
        "default_thresholds": thresholds_from_settings(settings),
        "chain_anchor": (
            latest_report.get("blockchain_verification", {}) if latest_report else None
        ),
    }


def get_audit_report(settings: Settings, audit_id: str) -> dict | None:
    row = audit.get_audit(settings, audit_id)
    if row and row.get("report"):
        return row["report"]
    return None


def candidate_detail(settings: Settings, candidate_id: str) -> dict:
    entry = get_candidate_entry(settings, candidate_id)
    fingerprint_path = _candidate_fingerprint_path(settings, candidate_id)
    fingerprint = None
    if fingerprint_path.exists():
        try:
            fingerprint = load_fingerprint(fingerprint_path).to_dict()
        except Exception:  # noqa: BLE001
            fingerprint = None
    return {"entry": entry, "fingerprint": fingerprint}


def independent_fingerprint_verification(
    settings: Settings, fingerprint_document: str, claimed_hash: str
) -> dict:
    """Recompute SHA-256 from canonical JSON supplied by a user (verification tool)."""
    from .fingerprint import canonical_json, fingerprint_hash_from_document

    try:
        document = json.loads(fingerprint_document)
    except json.JSONDecodeError as exc:
        raise ValueError("Fingerprint document is not valid JSON") from exc
    if not isinstance(document, dict):
        raise ValueError("Fingerprint document must be a JSON object")
    recomputed = fingerprint_hash_from_document(document)
    claimed = claimed_hash.strip().lower().removeprefix("0x")
    return {
        "recomputed_hash": recomputed,
        "claimed_hash": claimed,
        "match": recomputed == claimed,
        "canonical_json": canonical_json(document),
    }
