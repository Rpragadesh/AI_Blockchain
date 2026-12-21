"""HTTP routes: dashboard, model management, audits, blockchain, reports, API."""

from __future__ import annotations

import io
import json
import logging
from datetime import datetime, timezone

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
from werkzeug.exceptions import RequestEntityTooLarge

from fingerprint_ai import audit as audit_store
from fingerprint_ai.dataset import load_reference_dataset
from fingerprint_ai.models import (
    CandidateError,
    list_candidates,
    load_baseline,
    register_uploaded_candidate,
)
from fingerprint_ai.reports import export_csv, export_json, export_pdf
from fingerprint_ai.services import (
    AnalysisError,
    BaselineIntegrityError,
    analyze_candidate,
    baseline_status,
    blockchain_overview,
    candidate_detail,
    dashboard_context,
    get_audit_report,
    independent_fingerprint_verification,
    register_baseline_on_chain,
    retrain_baseline,
    update_registered_baseline,
)

from .helpers import (
    cached_chain_status,
    get_default_thresholds,
    invalidate_chain_cache,
)

logger = logging.getLogger(__name__)

main_bp = Blueprint("main", __name__)
api_bp = Blueprint("api", __name__)


def _settings():
    return current_app.config["SETTINGS"]


def _load_report_or_404(audit_id: str) -> dict:
    report = get_audit_report(_settings(), audit_id)
    if not report:
        abort(404)
    return report


def _flash_exception(exc: Exception, prefix: str = "Operation failed") -> None:
    logger.warning("%s: %s", prefix, exc)
    flash(f"{prefix}: {exc}", "danger")


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@main_bp.route("/")
def dashboard():
    settings = _settings()
    context = dashboard_context(settings)
    history = list(reversed(context["recent_audits"]))
    chart_data = {
        "labels": [row["created_at"][5:16].replace("T", " ") for row in history],
        "agreement": [row["agreement"] for row in history],
        "assessments": [row["assessment"] for row in history],
        "candidates": [row["candidate_name"] for row in history],
    }
    return render_template(
        "dashboard.html",
        active="dashboard",
        context=context,
        chart_data=chart_data,
        thresholds=get_default_thresholds(settings),
    )


# ---------------------------------------------------------------------------
# Baseline
# ---------------------------------------------------------------------------
@main_bp.route("/baseline")
def baseline():
    settings = _settings()
    status = baseline_status(settings)
    fingerprint = None
    metadata = {}
    reference_meta = {}
    try:
        from fingerprint_ai.services import load_trusted_baseline

        fingerprint, metadata = load_trusted_baseline(settings)
        fingerprint = fingerprint.to_dict()
        reference_meta = load_reference_dataset(settings).metadata
    except Exception as exc:  # noqa: BLE001
        flash(str(exc), "warning")
    chain = blockchain_overview(settings)
    return render_template(
        "baseline.html",
        active="baseline",
        baseline=status,
        fingerprint=fingerprint,
        metadata=metadata,
        reference_meta=reference_meta,
        chain=chain,
        thresholds=get_default_thresholds(settings),
    )


@main_bp.post("/baseline/retrain")
def baseline_retrain():
    try:
        retrain_baseline(_settings())
        invalidate_chain_cache()
        flash(
            "Trusted baseline retrained. If an older fingerprint was anchored on-chain, "
            "the blockchain page will now show a mismatch until an authorized update.",
            "warning",
        )
    except Exception as exc:  # noqa: BLE001
        _flash_exception(exc, "Baseline retraining failed")
    return redirect(url_for("main.baseline"))


@main_bp.post("/baseline/register")
def baseline_register():
    try:
        result = register_baseline_on_chain(_settings())
        invalidate_chain_cache()
        category = "info" if result.get("status") == "already_registered" else "success"
        flash(result.get("message", "Baseline registered."), category)
        if result.get("transaction_hash"):
            flash(f"Registration transaction: {result['transaction_hash']}", "info")
    except Exception as exc:  # noqa: BLE001
        _flash_exception(exc, "Blockchain registration failed")
    return redirect(url_for("main.blockchain"))


@main_bp.post("/baseline/update")
def baseline_update():
    reason = (request.form.get("reason") or "").strip()
    if len(reason) < 3:
        flash("Provide a reason of at least 3 characters for the authorized update.", "danger")
        return redirect(url_for("main.blockchain"))
    try:
        result = update_registered_baseline(_settings(), reason)
        invalidate_chain_cache()
        flash(result.get("message", "Registered fingerprint updated."), "success")
        flash(f"Update transaction: {result['transaction_hash']}", "info")
    except Exception as exc:  # noqa: BLE001
        _flash_exception(exc, "Authorized update failed")
    return redirect(url_for("main.blockchain"))


@main_bp.get("/baseline/fingerprint")
def baseline_fingerprint_download():
    try:
        from fingerprint_ai.services import load_trusted_baseline

        fingerprint, _ = load_trusted_baseline(_settings())
    except Exception as exc:  # noqa: BLE001
        _flash_exception(exc, "Fingerprint unavailable")
        return redirect(url_for("main.baseline"))
    payload = json.dumps(fingerprint.to_dict(), indent=2, sort_keys=True) + "\n"
    return send_file(
        io.BytesIO(payload.encode("utf-8")),
        mimetype="application/json",
        as_attachment=True,
        download_name="baseline_fingerprint.json",
    )


# ---------------------------------------------------------------------------
# Candidates
# ---------------------------------------------------------------------------
@main_bp.route("/candidates")
def candidates():
    settings = _settings()
    entries = list_candidates(settings)
    details = []
    for entry in entries:
        detail = {"entry": entry, "fingerprint": None}
        try:
            detail = candidate_detail(settings, entry["candidate_id"])
        except Exception:  # noqa: BLE001
            pass
        details.append(detail)
    chain = cached_chain_status(settings)
    breakdown = {}
    for d in details:
        k = (d.get("entry") or {}).get("kind", "unknown")
        breakdown[k] = breakdown.get(k, 0) + 1
    return render_template(
        "candidates.html",
        active="candidates",
        candidates=details,
        chain=chain,
        max_upload_bytes=settings.max_upload_bytes,
        kind_breakdown=breakdown,
    )


@main_bp.get("/candidates/<candidate_id>")
def candidate_view(candidate_id: str):
    settings = _settings()
    try:
        detail = candidate_detail(settings, candidate_id)
    except CandidateError as exc:
        _flash_exception(exc, "Candidate not found")
        return redirect(url_for("main.candidates"))
    chain = cached_chain_status(settings)
    return render_template(
        "candidate_detail.html",
        active="candidates",
        candidate=detail["entry"],
        fingerprint=detail["fingerprint"],
        chain=chain,
    )


def _read_descriptor_payload() -> dict:
    settings = _settings()
    uploaded = request.files.get("descriptor_file")
    text_payload = (request.form.get("descriptor_json") or "").strip()

    if uploaded and uploaded.filename:
        filename = uploaded.filename
        if not filename.lower().endswith(".json"):
            raise CandidateError("Only .json candidate descriptor files are supported")
        if text_payload:
            raise CandidateError(
                "Provide either a descriptor file or JSON text, not both"
            )
        raw = uploaded.stream.read(settings.max_upload_bytes + 1)
        if len(raw) > settings.max_upload_bytes:
            raise CandidateError(
                f"Descriptor exceeds the {settings.max_upload_bytes}-byte limit"
            )
        try:
            decoded = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise CandidateError("Descriptor must be UTF-8 encoded JSON") from exc
    elif text_payload:
        if len(text_payload.encode("utf-8")) > settings.max_upload_bytes:
            raise CandidateError(
                f"Descriptor exceeds the {settings.max_upload_bytes}-byte limit"
            )
        decoded = text_payload
    else:
        raise CandidateError("Choose a descriptor file or paste descriptor JSON")

    try:
        payload = json.loads(decoded)
    except json.JSONDecodeError as exc:
        raise CandidateError(f"Descriptor is not valid JSON (line {exc.lineno})") from exc
    return payload


@main_bp.post("/candidates/upload")
def candidate_upload():
    settings = _settings()
    try:
        payload = _read_descriptor_payload()
        baseline = load_baseline(settings)
        entry = register_uploaded_candidate(settings, payload, baseline.estimator)
        flash(
            f"Candidate '{entry['display_name']}' was validated and registered safely.",
            "success",
        )
        return redirect(url_for("main.candidate_view", candidate_id=entry["candidate_id"]))
    except RequestEntityTooLarge:
        # Let the application-level 413 handler render the standard page.
        raise
    except CandidateError as exc:
        _flash_exception(exc, "Candidate upload rejected")
    except Exception as exc:  # noqa: BLE001
        _flash_exception(exc, "Candidate upload failed")
    return redirect(url_for("main.candidates"))


@main_bp.get("/candidates/descriptor-example")
def descriptor_example():
    example = {
        "schema_version": "candidate-spec/1.0",
        "candidate_id": "lab-example-shift",
        "display_name": "Lab example probability shift",
        "description": (
            "Example descriptor. The server builds this candidate from the trusted "
            "baseline using the allow-listed confidence_smoothing behavior."
        ),
        "mode": "confidence_smoothing",
        "params": {"blend": 0.25},
    }
    payload = json.dumps(example, indent=2) + "\n"
    return send_file(
        io.BytesIO(payload.encode("utf-8")),
        mimetype="application/json",
        as_attachment=True,
        download_name="candidate-descriptor-example.json",
    )


@main_bp.post("/analyze")
def analyze():
    candidate_id = (request.form.get("candidate_id") or "").strip()
    if not candidate_id:
        flash("No candidate was selected.", "danger")
        return redirect(url_for("main.candidates"))
    try:
        report = analyze_candidate(_settings(), candidate_id)
        flash(
            f"Analysis complete: {report['final_assessment']['headline']}.",
            "success"
            if report["final_assessment"]["assessment"]
            == "no_significant_behavioral_difference"
            else "warning",
        )
        return redirect(url_for("main.comparison", audit_id=report["audit_id"]))
    except (AnalysisError, BaselineIntegrityError, CandidateError) as exc:
        _flash_exception(exc, "Analysis failed")
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected analysis failure")
        flash(f"Analysis failed unexpectedly: {type(exc).__name__}", "danger")
    return redirect(url_for("main.candidates"))


# ---------------------------------------------------------------------------
# Audits, comparison, reports
# ---------------------------------------------------------------------------
@main_bp.route("/audits")
def audits():
    settings = _settings()
    rows = audit_store.list_audits(settings, limit=100)
    summary = audit_store.audit_summary(settings)
    return render_template(
        "audits.html", active="audits", audits=rows, summary=summary
    )


@main_bp.route("/audits/<audit_id>")
def audit_detail(audit_id: str):
    report = _load_report_or_404(audit_id)
    return render_template(
        "audit_detail.html", active="audits", report=report, audit_id=audit_id
    )


@main_bp.route("/comparison/<audit_id>")
def comparison(audit_id: str):
    report = _load_report_or_404(audit_id)
    comparison_data = report["fingerprint_comparison"]
    baseline_doc = report["fingerprints"]["baseline"]["canonical_document"]
    candidate_doc = report["fingerprints"]["candidate"]["canonical_document"]
    mismatch_rows = []
    candidate_predictions = candidate_doc["predictions"]
    baseline_predictions = baseline_doc["predictions"]
    for index in comparison_data["agreement"]["mismatch_indices"]:
        mismatch_rows.append(
            {
                "index": index,
                "baseline": baseline_predictions[index],
                "candidate": candidate_predictions[index],
                "baseline_confidence": (
                    max(baseline_doc["probabilities"][index])
                    if baseline_doc["probabilities"]
                    else None
                ),
                "candidate_confidence": (
                    max(candidate_doc["probabilities"][index])
                    if candidate_doc["probabilities"]
                    else None
                ),
            }
        )
    chart = {
        "labels": ["Accuracy", "Precision (macro)", "Recall (macro)", "F1 (macro)"],
        "baseline": [
            comparison_data["metrics"]["accuracy"]["baseline"],
            comparison_data["metrics"]["precision_macro"]["baseline"],
            comparison_data["metrics"]["recall_macro"]["baseline"],
            comparison_data["metrics"]["f1_macro"]["baseline"],
        ],
        "candidate": [
            comparison_data["metrics"]["accuracy"]["candidate"],
            comparison_data["metrics"]["precision_macro"]["candidate"],
            comparison_data["metrics"]["recall_macro"]["candidate"],
            comparison_data["metrics"]["f1_macro"]["candidate"],
        ],
    }
    return render_template(
        "comparison.html",
        active="audits",
        report=report,
        audit_id=audit_id,
        comparison=comparison_data,
        mismatch_rows=mismatch_rows,
        chart=chart,
    )


@main_bp.route("/reports")
def reports():
    settings = _settings()
    rows = audit_store.list_audits(settings, limit=100)
    return render_template("reports.html", active="reports", audits=rows)


@main_bp.get("/audits/<audit_id>/export/<format_name>")
def export_audit(audit_id: str, format_name: str):
    report = _load_report_or_404(audit_id)
    if format_name == "json":
        return send_file(
            io.BytesIO(export_json(report)),
            mimetype="application/json",
            as_attachment=True,
            download_name=f"{audit_id}.json",
        )
    if format_name == "csv":
        return send_file(
            io.BytesIO(export_csv(report)),
            mimetype="text/csv",
            as_attachment=True,
            download_name=f"{audit_id}.csv",
        )
    if format_name == "pdf":
        try:
            payload = export_pdf(report)
        except Exception as exc:  # noqa: BLE001
            _flash_exception(exc, "PDF export failed")
            return redirect(url_for("main.audit_detail", audit_id=audit_id))
        return send_file(
            io.BytesIO(payload),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"{audit_id}.pdf",
        )
    abort(404)


# ---------------------------------------------------------------------------
# Blockchain
# ---------------------------------------------------------------------------
@main_bp.route("/blockchain")
def blockchain():
    settings = _settings()
    overview = blockchain_overview(settings)
    audits = audit_store.list_audits(settings, limit=10)
    return render_template(
        "blockchain.html",
        active="blockchain",
        chain=overview,
        audits=audits,
    )


@main_bp.post("/blockchain/refresh")
def blockchain_refresh():
    invalidate_chain_cache()
    flash("Blockchain status refreshed.", "info")
    return redirect(url_for("main.blockchain"))


# ---------------------------------------------------------------------------
# About / documentation
# ---------------------------------------------------------------------------
@main_bp.route("/about")
def about():
    settings = _settings()
    chain = cached_chain_status(settings)
    return render_template(
        "about.html",
        active="about",
        chain=chain,
        thresholds=get_default_thresholds(settings),
    )


FEATURE_PAGES = {
    "behavioral-fingerprinting": {
        "title": "Behavioral Fingerprinting",
        "tag": "Core ML",
        "summary": "Builds a deterministic SHA-256 fingerprint from predictions and probabilities on a fixed reference dataset.",
        "points": [
            "Uses a fixed reference dataset to exercise model behavior consistently.",
            "Captures predictions and confidence/probability outputs in canonical form.",
            "Generates a SHA-256 fingerprint as a compact behavioral commitment.",
            "Supports repeatable comparison instead of trusting model files alone.",
        ],
        "link": ("baseline", "Open Baseline"),
    },
    "blockchain-anchor": {
        "title": "Blockchain Anchor",
        "tag": "Solidity + Web3",
        "summary": "Registers the trusted baseline fingerprint on a local Hardhat smart contract for tamper-evident verification.",
        "points": [
            "Stores the trusted baseline hash on-chain (local Hardhat network).",
            "Enables verification by comparing candidate hash to the registered anchor.",
            "Shows clear chain status (available/unavailable) instead of failing silently.",
            "Keeps local analysis usable even when blockchain is unavailable.",
        ],
        "link": ("blockchain", "Open Blockchain"),
    },
    "drift-anomaly-rules": {
        "title": "Drift & Anomaly Rules",
        "tag": "Explainable",
        "summary": "Transparent thresholds flag prediction disagreement and probability divergence — not a black-box attack label.",
        "points": [
            "Checks prediction agreement against a configurable threshold.",
            "Measures mean/max probability shift and accuracy delta.",
            "Produces human-readable rule flags for each analysis.",
            "Separates anomaly/mismatch signals from attack claims (no false certainty).",
        ],
        "link": ("candidates", "Analyze Candidates"),
    },
    "audit-reports": {
        "title": "Audit Reports",
        "tag": "Reports",
        "summary": "Every analysis is saved as an audit record with exportable JSON, CSV, and PDF evidence.",
        "points": [
            "Stores local audit history for each comparison run.",
            "Includes hashes, metrics, rule flags, and blockchain status.",
            "Exports JSON/CSV/PDF for evidence and review.",
            "Supports re-run and detailed audit inspection.",
        ],
        "link": ("audits", "Open Audits"),
    },
    "safe-candidate-upload": {
        "title": "Safe Candidate Upload",
        "tag": "Security",
        "summary": "Accepts JSON descriptors only (no pickle/joblib uploads). Server builds candidates from allow-listed behaviors.",
        "points": [
            "Rejects executable model uploads (.pkl/.joblib) for safety.",
            "Accepts JSON descriptors with controlled fields only.",
            "Server builds candidate behavior from allow-listed options.",
            "Prevents arbitrary code execution during model ingestion.",
        ],
        "link": ("candidates", "Open Candidates"),
    },
}


@main_bp.route("/features/<slug>")
def feature_detail(slug):
    feature = FEATURE_PAGES.get(slug)
    if not feature:
        abort(404)
    settings = _settings()
    chain = cached_chain_status(settings)
    return render_template(
        "feature_detail.html",
        active="features",
        chain=chain,
        feature=feature,
        slug=slug,
        feature_pages=FEATURE_PAGES,
    )


@main_bp.route("/healthz")
def healthz():
    settings = _settings()
    baseline = baseline_status(settings)
    return jsonify(
        {
            "ok": baseline["ready"],
            "model_id": settings.model_id,
            "baseline_ready": baseline["ready"],
            "bootstrap_error": current_app.extensions.get("bootstrap_error"),
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
    )


# ---------------------------------------------------------------------------
# JSON API
# ---------------------------------------------------------------------------
@api_bp.route("/dashboard")
def api_dashboard():
    settings = _settings()
    context = dashboard_context(settings)
    return jsonify(
        {
            "ok": True,
            "baseline": context["baseline"],
            "candidate_count": context["candidate_count"],
            "audit_summary": context["audit_summary"],
            "latest_audit": context["latest_audit"],
            "blockchain": context["blockchain"],
            "thresholds": context["default_thresholds"],
        }
    )


@api_bp.route("/audits")
def api_audits():
    settings = _settings()
    limit_raw = request.args.get("limit", "20")
    try:
        limit = int(limit_raw)
    except ValueError:
        return jsonify({"ok": False, "error": "limit must be an integer"}), 400
    limit = max(1, min(limit, 100))
    return jsonify({"ok": True, "audits": audit_store.list_audits(settings, limit=limit)})


@api_bp.route("/audits/<audit_id>")
def api_audit(audit_id: str):
    report = get_audit_report(_settings(), audit_id)
    if not report:
        return jsonify({"ok": False, "error": "Audit not found"}), 404
    return jsonify({"ok": True, "report": report})


@api_bp.route("/blockchain/status")
def api_blockchain_status():
    return jsonify({"ok": True, "blockchain": blockchain_overview(_settings())})


@api_bp.post("/fingerprint/verify")
def api_verify_fingerprint():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False, "error": "Expected a JSON object"}), 400
    document = data.get("document")
    claimed_hash = data.get("hash")
    if document is None or not isinstance(claimed_hash, str):
        return (
            jsonify({"ok": False, "error": "Provide 'document' and 'hash'"}),
            400,
        )
    raw = document if isinstance(document, str) else json.dumps(document)
    if len(raw.encode("utf-8")) > 512 * 1024:
        return jsonify({"ok": False, "error": "Fingerprint document is too large"}), 413
    try:
        result = independent_fingerprint_verification(
            _settings(), raw, claimed_hash
        )
    except (ValueError, json.JSONDecodeError) as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    return jsonify({"ok": True, **result})
