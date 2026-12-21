"""Canonical fingerprint generation, storage, and verification tests."""

from __future__ import annotations

import json

import numpy as np
import pytest

from fingerprint_ai.dataset import load_reference_dataset
from fingerprint_ai.fingerprint import (
    FingerprintError,
    canonical_json,
    compute_fingerprint,
    fingerprint_hash_from_document,
    load_fingerprint,
    save_fingerprint,
    sha256_hex,
)
from fingerprint_ai.models import BehaviorShiftModel, load_baseline


def _fingerprint(settings, candidate_id: str | None = None):
    reference = load_reference_dataset(settings)
    if candidate_id:
        from fingerprint_ai.models import load_candidate_model

        model, _ = load_candidate_model(settings, candidate_id)
    else:
        model = load_baseline(settings).estimator
    return compute_fingerprint(
        model,
        reference,
        settings,
        model_id=settings.model_id,
        artifact_path=settings.baseline_artifact,
    )


def test_canonical_json_is_order_independent_and_compact() -> None:
    first = canonical_json({"b": 2, "a": 1, "c": [3, 4]})
    second = canonical_json({"c": [3, 4], "a": 1, "b": 2})
    assert first == second == '{"a":1,"b":2,"c":[3,4]}'


def test_canonical_json_rejects_non_finite_values() -> None:
    with pytest.raises(ValueError):
        canonical_json({"value": float("nan")})


def test_sha256_matches_known_vector() -> None:
    assert sha256_hex("abc") == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )
    assert sha256_hex(b"abc") == sha256_hex("abc")


def test_baseline_fingerprint_shape(shared_settings) -> None:
    fingerprint = _fingerprint(shared_settings)
    document = fingerprint.document

    assert document["fingerprint_schema"] == "behavioral-fingerprint/1.0"
    assert document["model_id"] == shared_settings.model_id
    assert len(document["predictions"]) == 45
    assert np.asarray(document["probabilities"]).shape == (45, 3)
    assert np.allclose(np.asarray(document["probabilities"]).sum(axis=1), 1.0)
    assert document["evaluation"]["n_samples"] == 45
    assert document["supports_probabilities"] is True
    assert fingerprint.artifact_sha256 is not None
    assert fingerprint_hash_from_document(document) == fingerprint.fingerprint_hash


def test_identical_behavior_produces_identical_fingerprint(shared_settings) -> None:
    baseline = _fingerprint(shared_settings)
    clone = _fingerprint(shared_settings, "baseline-clone")

    assert clone.fingerprint_hash == baseline.fingerprint_hash
    assert clone.document == baseline.document
    # Artifact bytes are deliberately not part of the behavioural commitment.
    assert clone.artifact_sha256 is not None


def test_save_and_load_round_trip(shared_settings, tmp_path) -> None:
    fingerprint = _fingerprint(shared_settings)
    path = tmp_path / "fingerprint.json"
    save_fingerprint(fingerprint, path)

    loaded = load_fingerprint(path)
    assert loaded.fingerprint_hash == fingerprint.fingerprint_hash
    assert loaded.document == fingerprint.document
    assert loaded.artifact_sha256 == fingerprint.artifact_sha256

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["model_id"] == shared_settings.model_id
    assert payload["canonical_document"]["reference"]["n_samples"] == 45


def test_load_rejects_tampered_document(shared_settings, tmp_path) -> None:
    fingerprint = _fingerprint(shared_settings)
    path = tmp_path / "fingerprint.json"
    save_fingerprint(fingerprint, path)

    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["canonical_document"]["predictions"][0] = 2
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(FingerprintError, match="does not match"):
        load_fingerprint(path)


def test_load_rejects_bad_structure(tmp_path) -> None:
    path = tmp_path / "bad.json"
    path.write_text('{"model_id": "x"}', encoding="utf-8")
    with pytest.raises(FingerprintError, match="invalid structure"):
        load_fingerprint(path)


def test_load_rejects_missing_file(tmp_path) -> None:
    with pytest.raises(FingerprintError, match="not found"):
        load_fingerprint(tmp_path / "absent.json")


class _ProbabilityModel:
    def __init__(self, predictions, probabilities):
        self._predictions = np.asarray(predictions)
        self._probabilities = np.asarray(probabilities, dtype=float)

    def predict(self, X):
        return self._predictions[: len(X)]

    def predict_proba(self, X):
        return self._probabilities[: len(X)]


class _LabelOnlyModel:
    def predict(self, X):
        return np.zeros(len(X), dtype=int)


def test_label_only_model_has_no_probability_section(shared_settings) -> None:
    reference = load_reference_dataset(shared_settings)
    fingerprint = compute_fingerprint(
        _LabelOnlyModel(), reference, shared_settings, model_id=shared_settings.model_id
    )
    assert fingerprint.document["probabilities"] is None
    assert fingerprint.document["supports_probabilities"] is False
    assert fingerprint.document["probability_summary"]["available"] is False


def test_unormalised_probabilities_are_rejected(shared_settings) -> None:
    reference = load_reference_dataset(shared_settings)
    n = len(reference.frame)
    model = _ProbabilityModel(
        np.zeros(n, dtype=int),
        np.full((n, 3), 0.5),  # rows sum to 1.5
    )
    with pytest.raises(FingerprintError, match="sum to approximately 1"):
        compute_fingerprint(
            model, reference, shared_settings, model_id=shared_settings.model_id
        )


def test_non_finite_probabilities_are_rejected(shared_settings) -> None:
    reference = load_reference_dataset(shared_settings)
    n = len(reference.frame)
    probabilities = np.full((n, 3), 1 / 3)
    probabilities[0, 0] = np.nan
    with pytest.raises(FingerprintError, match="non-finite"):
        compute_fingerprint(
            _ProbabilityModel(np.zeros(n), probabilities),
            reference,
            shared_settings,
            model_id=shared_settings.model_id,
        )


def test_behavior_shift_changes_fingerprint(shared_settings) -> None:
    reference = load_reference_dataset(shared_settings)
    baseline = load_baseline(shared_settings).estimator
    shifted = BehaviorShiftModel(baseline, "class_rotation", seed=2026, fraction=0.2)
    original = compute_fingerprint(
        baseline, reference, shared_settings, model_id=shared_settings.model_id
    )
    tampered = compute_fingerprint(
        shifted, reference, shared_settings, model_id=shared_settings.model_id
    )
    assert tampered.fingerprint_hash != original.fingerprint_hash
    assert tampered.document["predictions"] != original.document["predictions"]
