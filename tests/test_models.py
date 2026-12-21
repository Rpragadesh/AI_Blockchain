"""Model validation, behavior simulation, and safe candidate handling tests."""

from __future__ import annotations

import json

import numpy as np
import pytest

from fingerprint_ai.models import (
    BehaviorShiftModel,
    CandidateError,
    build_baseline_pipeline,
    get_candidate_entry,
    list_candidates,
    load_baseline,
    load_candidate_model,
    load_candidate_registry,
    register_uploaded_candidate,
    save_candidate_registry,
    validate_candidate_descriptor,
    validate_estimator,
)


class _Base:
    classes_ = np.array([0, 1, 2])

    def predict_proba(self, X):
        return np.tile(np.array([0.7, 0.2, 0.1]), (len(X), 1))

    def predict(self, X):
        return np.zeros(len(X), dtype=int)


class _TwoClasses(_Base):
    classes_ = np.array([0, 1])


class _NoPredict:
    classes_ = np.array([0, 1, 2])


class _BadProbabilities(_Base):
    def predict_proba(self, X):
        return np.tile(np.array([0.5, 0.5, 0.5]), (len(X), 1))


class _BadPredictions(_Base):
    def predict(self, X):
        return np.full(len(X), 9)


def test_validate_estimator_accepts_expected_interface() -> None:
    validate_estimator(_Base())


@pytest.mark.parametrize(
    ("model", "message"),
    [
        (_NoPredict(), "predict"),
        (_TwoClasses(), "classes must be exactly"),
        (_BadProbabilities(), "sum to 1"),
        (_BadPredictions(), "invalid predictions"),
    ],
)
def test_validate_estimator_rejects_bad_models(model, message) -> None:
    with pytest.raises(CandidateError, match=message):
        validate_estimator(model)


def test_baseline_pipeline_has_expected_classes() -> None:
    X = np.array(
        [
            [5.1, 3.5, 1.4, 0.2],
            [6.0, 2.9, 4.5, 1.5],
            [6.7, 3.0, 5.2, 2.3],
            [5.9, 3.0, 4.2, 1.5],
            [6.3, 2.5, 5.0, 1.9],
            [5.0, 3.4, 1.6, 0.4],
        ]
    )
    y = np.array([0, 1, 2, 1, 2, 0])
    model = build_baseline_pipeline(42).fit(X, y)
    validate_estimator(model)
    assert np.array_equal(model.classes_, np.array([0, 1, 2]))


def test_class_rotation_is_deterministic_and_moves_mass() -> None:
    base = _Base()
    shifted = BehaviorShiftModel(
        base, "class_rotation", seed=7, fraction=1.0, class_shift=1
    )
    X = np.array([[1.0, 2.0, 3.0, 4.0]] * 3)

    first = shifted.predict_proba(X)
    second = shifted.predict_proba(X)
    expected = np.roll(np.tile(np.array([0.7, 0.2, 0.1]), (3, 1)), 1, axis=1)

    assert np.allclose(first, second)
    assert np.allclose(first, expected)
    assert np.allclose(first.sum(axis=1), 1.0)
    assert np.array_equal(shifted.predict(X), np.argmax(first, axis=1))


def test_confidence_smoothing_lowers_confidence() -> None:
    base = _Base()
    shifted = BehaviorShiftModel(base, "confidence_smoothing", blend=0.30)
    X = np.array([[1.0, 2.0, 3.0, 4.0]] * 2)

    probabilities = shifted.predict_proba(X)
    expected = 0.70 * np.tile(np.array([0.7, 0.2, 0.1]), (2, 1)) + 0.30 / 3

    assert np.allclose(probabilities, expected)
    assert np.allclose(probabilities.sum(axis=1), 1.0)
    assert probabilities.max(axis=1).max() < 0.70


@pytest.mark.parametrize(
    "kwargs",
    [
        {"mode": "unknown"},
        {"mode": "class_rotation", "fraction": 0.0},
        {"mode": "class_rotation", "fraction": 1.5},
        {"mode": "class_rotation", "class_shift": 0},
        {"mode": "class_rotation", "class_shift": 3},
        {"mode": "confidence_smoothing", "blend": 0.0},
        {"mode": "confidence_smoothing", "blend": 1.0},
    ],
)
def test_behavior_shift_rejects_invalid_parameters(kwargs) -> None:
    with pytest.raises(CandidateError):
        BehaviorShiftModel(_Base(), **kwargs)


def _descriptor(**overrides) -> dict:
    payload = {
        "schema_version": "candidate-spec/1.0",
        "candidate_id": "valid-candidate",
        "display_name": "Valid candidate",
        "description": "A descriptor used by the test suite.",
        "mode": "class_rotation",
        "params": {"seed": 1, "fraction": 0.25, "class_shift": 2},
    }
    payload.update(overrides)
    return payload


def test_valid_descriptor_is_normalised() -> None:
    clean = validate_candidate_descriptor(_descriptor())
    assert clean == {
        "candidate_id": "valid-candidate",
        "display_name": "Valid candidate",
        "description": "A descriptor used by the test suite.",
        "mode": "class_rotation",
        "params": {"seed": 1, "fraction": 0.25, "class_shift": 2},
    }

    smoothing = validate_candidate_descriptor(
        _descriptor(
            candidate_id="smooth-1",
            mode="confidence_smoothing",
            params={"blend": 0.4},
        )
    )
    assert smoothing["params"] == {"blend": 0.4}


def test_descriptor_defaults_are_applied() -> None:
    clean = validate_candidate_descriptor(
        _descriptor(
            candidate_id="defaults-1",
            mode="confidence_smoothing",
            params={},
        )
    )
    assert clean["params"] == {"blend": 0.35}


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ([], "JSON object"),
        (_descriptor(schema_version="candidate-spec/2.0"), "schema_version"),
        (_descriptor(candidate_id="A"), "candidate_id"),
        (_descriptor(candidate_id="ab"), "candidate_id"),
        (_descriptor(display_name="x"), "display_name"),
        (_descriptor(description="x" * 301), "description"),
        (_descriptor(mode="pickle"), "mode"),
        (_descriptor(params=[]), "params must be a JSON object"),
        (_descriptor(params={"unknown": 1}), "Unsupported params"),
        (_descriptor(params={"fraction": True}), "fraction"),
        (_descriptor(params={"fraction": 0.0}), "fraction"),
        (_descriptor(params={"seed": 1.5}), "seed"),
        (
            _descriptor(mode="confidence_smoothing", params={"fraction": 0.2}),
            "Unsupported params",
        ),
        (_descriptor(unexpected="field"), "unsupported fields"),
    ],
)
def test_invalid_descriptors_are_rejected(payload, message) -> None:
    with pytest.raises(CandidateError, match=message):
        validate_candidate_descriptor(payload)


def test_register_uploaded_candidate_creates_artifact(settings) -> None:
    baseline = load_baseline(settings).estimator
    entry = register_uploaded_candidate(
        settings,
        _descriptor(candidate_id="uploaded-test", display_name="Uploaded test"),
        baseline,
    )

    assert entry["candidate_id"] == "uploaded-test"
    assert entry["kind"] == "uploaded_descriptor"
    assert entry["mode"] == "class_rotation"
    assert (settings.candidates_dir / entry["artifact_file"]).exists()
    assert get_candidate_entry(settings, "uploaded-test")["sha256"] == entry["sha256"]

    model, loaded_entry = load_candidate_model(settings, "uploaded-test")
    assert loaded_entry["candidate_id"] == "uploaded-test"
    validate_estimator(model)


def test_duplicate_candidate_id_is_rejected(settings) -> None:
    baseline = load_baseline(settings).estimator
    register_uploaded_candidate(settings, _descriptor(candidate_id="dupe-test"), baseline)
    with pytest.raises(CandidateError, match="already exists"):
        register_uploaded_candidate(
            settings,
            _descriptor(candidate_id="dupe-test", display_name="Duplicate"),
            baseline,
        )


def test_tampered_candidate_artifact_is_rejected(settings) -> None:
    path = settings.candidates_dir / get_candidate_entry(settings, "baseline-clone")[
        "artifact_file"
    ]
    with path.open("ab") as handle:
        handle.write(b"tampered")
    with pytest.raises(CandidateError, match="hash does not match"):
        load_candidate_model(settings, "baseline-clone")


def test_candidate_artifact_path_traversal_is_rejected(settings) -> None:
    registry = load_candidate_registry(settings)
    for entry in registry["candidates"]:
        if entry["candidate_id"] == "baseline-clone":
            entry["artifact_file"] = "../../outside.joblib"
    save_candidate_registry(settings, registry)

    with pytest.raises(CandidateError, match="filename is invalid"):
        load_candidate_model(settings, "baseline-clone")


def test_unknown_and_malformed_candidate_ids_are_rejected(settings) -> None:
    with pytest.raises(CandidateError, match="not registered"):
        get_candidate_entry(settings, "does-not-exist")
    for bad in ("../etc/passwd", "UPPER", "a", ""):
        with pytest.raises(CandidateError):
            get_candidate_entry(settings, bad)


def test_candidate_registry_contains_demonstration_set(shared_settings) -> None:
    ids = {entry["candidate_id"] for entry in list_candidates(shared_settings)}
    assert {
        "baseline-clone",
        "retrained-c100",
        "retrained-tree",
        "tampered-label-shift",
        "tampered-confidence",
    } <= ids


def test_candidate_registry_invalid_json_is_rejected(settings) -> None:
    settings.candidate_registry_file.parent.mkdir(parents=True, exist_ok=True)
    settings.candidate_registry_file.write_text("{not json", encoding="utf-8")
    with pytest.raises(CandidateError, match="unreadable"):
        load_candidate_registry(settings)


def test_candidate_registry_bad_shape_is_rejected(settings) -> None:
    settings.candidate_registry_file.write_text(
        json.dumps({"candidates": "not-a-list"}), encoding="utf-8"
    )
    with pytest.raises(CandidateError, match="invalid structure"):
        load_candidate_registry(settings)
