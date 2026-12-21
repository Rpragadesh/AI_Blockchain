"""Flask route, security, upload, and API tests."""

from __future__ import annotations

import io
import json
import re
import uuid

import pytest

from fingerprint_ai import audit
from fingerprint_ai.fingerprint import load_fingerprint
from webapp import create_app


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/baseline",
        "/candidates",
        "/candidates/baseline-clone",
        "/audits",
        "/blockchain",
        "/reports",
        "/about",
        "/healthz",
        "/api/dashboard",
        "/api/audits",
        "/api/blockchain/status",
    ],
)
def test_pages_and_read_apis_render(client, path) -> None:
    response = client.get(path)
    assert response.status_code == 200
    assert response.data


def test_unknown_page_and_api_return_404(client) -> None:
    page = client.get("/no-such-page")
    assert page.status_code == 404
    assert b"Page not found" in page.data

    api = client.get("/api/no-such-endpoint")
    assert api.status_code == 404
    assert api.get_json()["ok"] is False


def test_security_headers(client) -> None:
    response = client.get("/")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
    assert "geolocation=()" in response.headers["Permissions-Policy"]


def test_healthz_reports_ready_baseline(client) -> None:
    payload = client.get("/healthz").get_json()
    assert payload["ok"] is True
    assert payload["baseline_ready"] is True
    assert payload["bootstrap_error"] is None
    assert payload["model_id"] == "iris-behavioral-classifier"


def test_dashboard_api_exposes_thresholds_and_chain_state(client) -> None:
    payload = client.get("/api/dashboard").get_json()
    assert payload["ok"] is True
    assert payload["baseline"]["ready"] is True
    assert payload["candidate_count"] >= 5
    assert payload["thresholds"]["min_prediction_agreement"] == 95.0
    assert payload["blockchain"]["status"] == "unavailable"


def test_audit_api_limit_validation(client) -> None:
    response = client.get("/api/audits?limit=not-a-number")
    assert response.status_code == 400
    assert response.get_json()["ok"] is False

    payload = client.get("/api/audits?limit=1000").get_json()
    assert payload["ok"] is True
    assert len(payload["audits"]) <= 100


def test_missing_audit_api_and_page(client) -> None:
    assert client.get("/api/audits/audit-missing").status_code == 404
    assert client.get("/audits/audit-missing").status_code == 404
    assert client.get("/comparison/audit-missing").status_code == 404


def test_analysis_route_creates_report(client, shared_settings) -> None:
    response = client.post("/analyze", data={"candidate_id": "baseline-clone"})
    assert response.status_code == 302
    assert "/comparison/audit-" in response.headers["Location"]

    location = response.headers["Location"]
    page = client.get(location)
    assert page.status_code == 200
    assert b"Behavioral comparison" in page.data

    audit_id = location.rsplit("/", 1)[-1]
    report = audit.get_audit(shared_settings, audit_id)
    assert report is not None
    assert report["candidate_id"] == "baseline-clone"


def test_analysis_route_rejects_unknown_candidate(client) -> None:
    response = client.post(
        "/analyze", data={"candidate_id": "missing"}, follow_redirects=True
    )
    assert response.status_code == 200
    assert b"Analysis failed" in response.data


def test_csrf_is_enforced_when_testing_is_disabled(shared_settings) -> None:
    app = create_app(shared_settings, initialize=False, testing=False)
    client = app.test_client()

    page = client.get("/candidates")
    token_match = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)
    assert token_match is not None

    rejected = client.post("/analyze", data={"candidate_id": "baseline-clone"})
    assert rejected.status_code == 400
    assert b"CSRF" in rejected.data

    token = token_match.group(1).decode()
    accepted = client.post(
        "/analyze",
        data={"candidate_id": "baseline-clone", "csrf_token": token},
    )
    assert accepted.status_code == 302


def test_api_csrf_is_enforced_on_post(shared_settings) -> None:
    app = create_app(shared_settings, initialize=False, testing=False)
    client = app.test_client()
    response = client.post(
        "/api/fingerprint/verify", json={"document": "{}", "hash": "0" * 64}
    )
    assert response.status_code == 400
    assert response.get_json()["ok"] is False


def test_fingerprint_verification_api(client, shared_settings) -> None:
    fingerprint = load_fingerprint(shared_settings.baseline_fingerprint_file)

    match = client.post(
        "/api/fingerprint/verify",
        json={
            "document": json.dumps(fingerprint.document),
            "hash": fingerprint.fingerprint_hash,
        },
    )
    assert match.status_code == 200
    assert match.get_json()["match"] is True

    mismatch = client.post(
        "/api/fingerprint/verify",
        json={"document": fingerprint.document, "hash": "0" * 64},
    )
    assert mismatch.status_code == 200
    assert mismatch.get_json()["match"] is False

    missing = client.post("/api/fingerprint/verify", json={"document": {}})
    assert missing.status_code == 400

    invalid = client.post(
        "/api/fingerprint/verify", json={"document": "{", "hash": "0" * 64}
    )
    assert invalid.status_code == 400

    wrong_type = client.post("/api/fingerprint/verify", json=[])
    assert wrong_type.status_code == 400


def test_export_routes(client, shared_settings) -> None:
    report = client.post(
        "/analyze", data={"candidate_id": "baseline-clone"}
    )
    audit_id = report.headers["Location"].rsplit("/", 1)[-1]

    json_export = client.get(f"/audits/{audit_id}/export/json")
    assert json_export.status_code == 200
    assert json_export.mimetype == "application/json"
    assert json.loads(json_export.data)["audit_id"] == audit_id

    csv_export = client.get(f"/audits/{audit_id}/export/csv")
    assert csv_export.status_code == 200
    assert csv_export.mimetype == "text/csv"
    assert csv_export.data.startswith(b"\xef\xbb\xbf")

    pdf_export = client.get(f"/audits/{audit_id}/export/pdf")
    assert pdf_export.status_code == 200
    assert pdf_export.mimetype == "application/pdf"
    assert pdf_export.data.startswith(b"%PDF-")

    assert client.get(f"/audits/{audit_id}/export/xml").status_code == 404


def test_downloadable_examples(client) -> None:
    descriptor = client.get("/candidates/descriptor-example")
    assert descriptor.status_code == 200
    parsed = json.loads(descriptor.data)
    assert parsed["schema_version"] == "candidate-spec/1.0"
    assert parsed["mode"] == "confidence_smoothing"
    assert "blend" in parsed["params"]

    fingerprint = client.get("/baseline/fingerprint")
    assert fingerprint.status_code == 200
    payload = json.loads(fingerprint.data)
    assert payload["fingerprint_hash"]


def _descriptor(candidate_id: str, **overrides) -> dict:
    payload = {
        "schema_version": "candidate-spec/1.0",
        "candidate_id": candidate_id,
        "display_name": "Web upload test",
        "description": "Descriptor submitted by the pytest web suite.",
        "mode": "class_rotation",
        "params": {"seed": 3, "fraction": 0.2, "class_shift": 1},
    }
    payload.update(overrides)
    return payload


def test_upload_descriptor_as_json_text(client, shared_settings) -> None:
    candidate_id = f"web-up-{uuid.uuid4().hex[:8]}"
    response = client.post(
        "/candidates/upload",
        data={"descriptor_json": json.dumps(_descriptor(candidate_id))},
    )
    assert response.status_code == 302
    assert candidate_id in response.headers["Location"]

    page = client.get(response.headers["Location"])
    assert page.status_code == 200
    assert candidate_id.encode() in page.data
    assert (shared_settings.candidates_dir / f"{candidate_id}.joblib").exists()


def test_upload_descriptor_as_file(client, shared_settings) -> None:
    candidate_id = f"web-file-{uuid.uuid4().hex[:8]}"
    payload = json.dumps(_descriptor(candidate_id)).encode()
    response = client.post(
        "/candidates/upload",
        data={"descriptor_file": (io.BytesIO(payload), "candidate.json")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 302
    assert candidate_id in response.headers["Location"]


def test_upload_ignores_client_filename_for_paths(client, shared_settings) -> None:
    candidate_id = f"web-safe-{uuid.uuid4().hex[:8]}"
    payload = json.dumps(_descriptor(candidate_id)).encode()
    response = client.post(
        "/candidates/upload",
        data={"descriptor_file": (io.BytesIO(payload), "../../evil.json")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 302
    assert candidate_id in response.headers["Location"]
    assert not (shared_settings.project_root / "evil.joblib").exists()
    assert not (shared_settings.data_dir / "evil.joblib").exists()
    assert (shared_settings.candidates_dir / f"{candidate_id}.joblib").exists()


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ({"descriptor_file": (io.BytesIO(b"python"), "model.py")}, b"Only .json"),
        ({"descriptor_json": "{not json"}, b"not valid JSON"),
        (
            {
                "descriptor_json": json.dumps(
                    _descriptor("web-bad", unexpected="field")
                )
            },
            b"unsupported fields",
        ),
        (
            {
                "descriptor_json": json.dumps(
                    _descriptor("web-bad", mode="execute_python")
                )
            },
            b"mode must be one of",
        ),
        (
            {
                "descriptor_json": json.dumps(_descriptor("web-bad")),
                "descriptor_file": (
                    io.BytesIO(json.dumps(_descriptor("web-bad-file")).encode()),
                    "candidate.json",
                ),
            },
            b"either a descriptor file or JSON text",
        ),
        ({}, b"Choose a descriptor file"),
    ],
)
def test_invalid_uploads_are_rejected(client, data, expected) -> None:
    response = client.post(
        "/candidates/upload",
        data=data,
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert expected in response.data


def test_duplicate_upload_is_rejected(client) -> None:
    candidate_id = f"web-dupe-{uuid.uuid4().hex[:8]}"
    payload = json.dumps(_descriptor(candidate_id))
    first = client.post("/candidates/upload", data={"descriptor_json": payload})
    assert first.status_code == 302

    second = client.post(
        "/candidates/upload",
        data={"descriptor_json": payload},
        follow_redirects=True,
    )
    assert b"already exists" in second.data


def test_oversized_text_upload_is_rejected(client) -> None:
    response = client.post(
        "/candidates/upload",
        data={"descriptor_json": "x" * 20_000},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"exceeds the 16384-byte limit" in response.data


def test_request_larger_than_max_content_length_returns_413(client) -> None:
    response = client.post(
        "/candidates/upload",
        data={"descriptor_json": "x" * 200_000},
    )
    assert response.status_code == 413
    assert b"Upload too large" in response.data


def test_baseline_and_blockchain_actions_degrade_gracefully(client) -> None:
    register = client.post("/baseline/register", follow_redirects=True)
    assert register.status_code == 200
    assert b"Blockchain registration failed" in register.data

    short_reason = client.post(
        "/baseline/update", data={"reason": "x"}, follow_redirects=True
    )
    assert b"at least 3 characters" in short_reason.data

    update = client.post(
        "/baseline/update",
        data={"reason": "Legitimate retraining"},
        follow_redirects=True,
    )
    assert update.status_code == 200
    assert b"Authorized update failed" in update.data

    refresh = client.post("/blockchain/refresh", follow_redirects=True)
    assert b"Blockchain status refreshed" in refresh.data


def test_invalid_candidate_id_redirects(client) -> None:
    response = client.get("/candidates/INVALID_ID", follow_redirects=True)
    assert response.status_code == 200
    assert b"Candidate not found" in response.data


def test_bootstrap_error_is_reported_on_dashboard(shared_settings, monkeypatch) -> None:
    def broken_bootstrap(*args, **kwargs):
        raise RuntimeError("simulated bootstrap failure")

    monkeypatch.setattr("webapp.ensure_bootstrap", broken_bootstrap)

    app = create_app(shared_settings, initialize=True, testing=True)
    page = app.test_client().get("/")
    assert b"Bootstrap problem" in page.data
    assert b"simulated bootstrap failure" in page.data
