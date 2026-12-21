"""Behavioural fingerprint generation and verification.

A fingerprint is a deterministic SHA-256 commitment to a model's observable
behaviour on a fixed reference dataset.  It is *not* a hash of model weights
and it does not uniquely identify a model: two different models that predict
identically on the reference inputs have the same behavioural fingerprint.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from .config import Settings
from .dataset import ReferenceDataset, reference_features
from .evaluation import classification_metrics, probability_metrics

PROBABILITY_DECIMALS = 8


class FingerprintError(RuntimeError):
    """Raised when a fingerprint cannot be generated or validated."""


@dataclass(frozen=True)
class Fingerprint:
    model_id: str
    artifact_sha256: str | None
    document: dict[str, Any]
    fingerprint_hash: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "model_id": self.model_id,
            "artifacts": {"sha256": self.artifact_sha256},
            "fingerprint_hash": self.fingerprint_hash,
            "canonical_document": self.document,
        }

    @property
    def predicted_labels(self) -> list[int]:
        return list(self.document["predictions"])

    @property
    def probabilities(self) -> np.ndarray | None:
        raw = self.document.get("probabilities")
        if raw is None:
            return None
        return np.asarray(raw, dtype=float)

    @property
    def evaluation(self) -> dict:
        return dict(self.document["evaluation"])


def canonical_json(payload: Any) -> str:
    """Canonical JSON: sorted keys, no whitespace, UTF-8, no NaN/Infinity."""
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def sha256_hex(payload: str | bytes) -> str:
    data = payload.encode("utf-8") if isinstance(payload, str) else payload
    return hashlib.sha256(data).hexdigest()


def fingerprint_hash_from_document(document: dict[str, Any]) -> str:
    """Independently reproducible fingerprint hash."""
    return sha256_hex(canonical_json(document))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _clean_float(value: float) -> float:
    value = float(value)
    if not math.isfinite(value):
        raise FingerprintError("Model produced a non-finite probability value")
    return round(value, PROBABILITY_DECIMALS)


def _extract_outputs(model: Any, X: np.ndarray) -> tuple[np.ndarray, np.ndarray | None]:
    if not hasattr(model, "predict"):
        raise FingerprintError("Candidate object does not implement predict()")
    try:
        predictions = np.asarray(model.predict(X))
    except Exception as exc:  # noqa: BLE001 - converted to a safe error
        raise FingerprintError(f"Model prediction failed: {type(exc).__name__}") from exc

    if predictions.ndim != 1 or len(predictions) != len(X):
        raise FingerprintError("Model predict() returned an unexpected shape")

    probabilities = None
    if hasattr(model, "predict_proba"):
        try:
            raw = np.asarray(model.predict_proba(X), dtype=float)
        except Exception as exc:  # noqa: BLE001
            raise FingerprintError(
                f"Model probability prediction failed: {type(exc).__name__}"
            ) from exc
        if raw.ndim != 2 or raw.shape[0] != len(X) or raw.shape[1] < 2:
            raise FingerprintError("Model predict_proba() returned an unexpected shape")
        if not np.all(np.isfinite(raw)):
            raise FingerprintError("Model predict_proba() returned non-finite values")
        row_sums = np.sum(raw, axis=1)
        if not np.allclose(row_sums, 1.0, atol=1e-5):
            raise FingerprintError(
                "Model predict_proba() rows do not sum to approximately 1"
            )
        probabilities = raw

    return predictions, probabilities


def compute_fingerprint(
    model: Any,
    reference: ReferenceDataset,
    settings: Settings,
    *,
    model_id: str | None = None,
    artifact_path: Path | None = None,
) -> Fingerprint:
    """Compute a canonical behavioural fingerprint for a model."""
    X, y = reference_features(reference)
    predictions, probabilities = _extract_outputs(model, X)
    logical_model_id = model_id or settings.model_id

    n_classes = len(reference.metadata["target_names"])
    class_labels = list(range(n_classes))
    eval_metrics = classification_metrics(y, predictions, n_classes=n_classes)
    prob_metrics = probability_metrics(probabilities)

    document: dict[str, Any] = {
        "fingerprint_schema": settings.fingerprint_schema_version,
        "model_id": logical_model_id,
        "reference": {
            "dataset_id": reference.metadata["dataset_id"],
            "sha256": reference.metadata["sha256"],
            "n_samples": int(reference.metadata["n_samples"]),
            "preprocessing_version": settings.preprocessing_version,
            "feature_names": list(reference.metadata["feature_names"]),
        },
        "class_labels": class_labels,
        "predictions": [int(label) for label in predictions.tolist()],
        "probabilities": (
            [[_clean_float(value) for value in row] for row in probabilities.tolist()]
            if probabilities is not None
            else None
        ),
        "supports_probabilities": probabilities is not None,
        "probability_summary": prob_metrics,
        "evaluation": eval_metrics,
    }

    fingerprint_hash = fingerprint_hash_from_document(document)
    artifact_sha = sha256_file(artifact_path) if artifact_path and artifact_path.exists() else None

    fingerprint = Fingerprint(
        model_id=logical_model_id,
        artifact_sha256=artifact_sha,
        document=document,
        fingerprint_hash=fingerprint_hash,
    )
    _validate_fingerprint_shape(fingerprint)
    return fingerprint


def _validate_fingerprint_shape(fingerprint: Fingerprint) -> None:
    document = fingerprint.document
    required = {
        "fingerprint_schema",
        "model_id",
        "reference",
        "class_labels",
        "predictions",
        "probabilities",
        "evaluation",
    }
    missing = required.difference(document)
    if missing:
        raise FingerprintError(f"Fingerprint document is missing: {sorted(missing)}")
    if not document["predictions"]:
        raise FingerprintError("Fingerprint has no predictions")
    if document["probabilities"] is not None:
        if len(document["probabilities"]) != len(document["predictions"]):
            raise FingerprintError("Prediction and probability row counts differ")
        width = len(document["class_labels"])
        if any(len(row) != width for row in document["probabilities"]):
            raise FingerprintError("Probability vectors have the wrong width")
    recomputed = fingerprint_hash_from_document(document)
    if recomputed != fingerprint.fingerprint_hash:
        raise FingerprintError("Fingerprint hash does not match its canonical document")


def load_fingerprint(path: Path) -> Fingerprint:
    """Load a stored fingerprint and verify its embedded SHA-256 commitment."""
    if not path.exists():
        raise FingerprintError(f"Fingerprint file not found: {path.name}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise FingerprintError("Fingerprint file is unreadable or invalid JSON") from exc

    try:
        document = payload["canonical_document"]
        stored_hash = payload["fingerprint_hash"]
        fingerprint = Fingerprint(
            model_id=payload["model_id"],
            artifact_sha256=payload.get("artifacts", {}).get("sha256"),
            document=document,
            fingerprint_hash=stored_hash,
        )
    except (KeyError, TypeError) as exc:
        raise FingerprintError("Fingerprint file has an invalid structure") from exc

    if fingerprint_hash_from_document(document) != stored_hash:
        raise FingerprintError("Stored fingerprint hash does not match its document")
    _validate_fingerprint_shape(fingerprint)
    return fingerprint


def save_fingerprint(fingerprint: Fingerprint, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(fingerprint.to_dict(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path
