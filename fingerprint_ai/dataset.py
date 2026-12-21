"""Deterministic reference dataset management.

The behavioural fingerprint is only meaningful if the reference inputs are
fixed.  This module creates the reference split once, records its SHA-256 hash
and refuses to use a reference CSV whose bytes no longer match the recorded
hash.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split

from .config import Settings

FEATURE_COLUMNS = [
    "sepal_length_cm",
    "sepal_width_cm",
    "petal_length_cm",
    "petal_width_cm",
]
TARGET_COLUMN = "target"
SAMPLE_ID_COLUMN = "reference_sample_id"
DATASET_ID = "iris-fixed-reference-v1"
REFERENCE_TEST_SIZE = 0.30
REFERENCE_RANDOM_STATE = 42


class DatasetIntegrityError(RuntimeError):
    """Raised when the on-disk reference data does not match its metadata."""


@dataclass(frozen=True)
class ReferenceDataset:
    frame: pd.DataFrame
    metadata: dict


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_dataframe_bytes(frame: pd.DataFrame) -> bytes:
    """Serialize a frame deterministically for hashing/storage."""
    return frame.to_csv(index=False, lineterminator="\n").encode("utf-8")


def _iris_frame() -> tuple[pd.DataFrame, np.ndarray, list[str]]:
    iris = load_iris(as_frame=True)
    features = iris.data.copy()
    features.columns = FEATURE_COLUMNS
    target = iris.target.to_numpy(dtype=int)
    target_names = [str(name) for name in iris.target_names]
    return features, target, target_names


def build_reference_dataset() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Create the fixed reference and training splits.

    The same random seed and stratified split are used every time, so the
    reference rows are reproducible on a machine with the same Iris data.
    """
    features, target, target_names = _iris_frame()
    indices = np.arange(len(target))
    train_indices, reference_indices = train_test_split(
        indices,
        test_size=REFERENCE_TEST_SIZE,
        random_state=REFERENCE_RANDOM_STATE,
        stratify=target,
    )
    train_indices = np.sort(train_indices)
    reference_indices = np.sort(reference_indices)

    reference = features.iloc[reference_indices].reset_index(drop=True)
    reference.insert(0, SAMPLE_ID_COLUMN, reference_indices)
    reference[TARGET_COLUMN] = target[reference_indices]

    training = features.iloc[train_indices].reset_index(drop=True)
    training.insert(0, "training_index", train_indices)
    training[TARGET_COLUMN] = target[train_indices]

    reference_hash = hashlib.sha256(canonical_dataframe_bytes(reference)).hexdigest()
    training_hash = hashlib.sha256(canonical_dataframe_bytes(training)).hexdigest()

    metadata = {
        "dataset_id": DATASET_ID,
        "source": "scikit-learn Iris (public dataset)",
        "random_state": REFERENCE_RANDOM_STATE,
        "test_size": REFERENCE_TEST_SIZE,
        "stratified": True,
        "n_samples": int(len(reference)),
        "n_training_samples": int(len(training)),
        "n_features": len(FEATURE_COLUMNS),
        "feature_names": FEATURE_COLUMNS,
        "target_column": TARGET_COLUMN,
        "target_names": target_names,
        "sha256": reference_hash,
        "training_sha256": training_hash,
        "reference_indices": [int(i) for i in reference_indices],
        "training_indices": [int(i) for i in train_indices],
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "notes": (
            "Fixed 45-row reference split used for all behavioural fingerprints. "
            "The metadata hash covers the CSV bytes only; created_at is not hashed."
        ),
    }
    return reference, training, metadata


def create_reference_dataset(settings: Settings, force: bool = False) -> dict:
    """Create and persist the reference data, or reuse a verified existing copy."""
    settings.ensure_directories()

    if settings.reference_csv.exists() and settings.reference_meta.exists() and not force:
        meta = json.loads(settings.reference_meta.read_text(encoding="utf-8"))
        actual = sha256_file(settings.reference_csv)
        if actual != meta.get("sha256"):
            raise DatasetIntegrityError(
                "Reference dataset hash does not match metadata. "
                "The file may have been altered. Use force=True (or delete the "
                "reference directory) to regenerate a trusted dataset."
            )
        return meta

    reference, training, metadata = build_reference_dataset()
    settings.reference_csv.write_bytes(canonical_dataframe_bytes(reference))
    settings.training_csv.write_bytes(canonical_dataframe_bytes(training))
    settings.reference_meta.write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return metadata


def load_reference_dataset(settings: Settings) -> ReferenceDataset:
    """Load the reference split and verify it against its recorded SHA-256."""
    if not settings.reference_csv.exists() or not settings.reference_meta.exists():
        create_reference_dataset(settings)

    metadata = json.loads(settings.reference_meta.read_text(encoding="utf-8"))
    actual = sha256_file(settings.reference_csv)
    if actual != metadata.get("sha256"):
        raise DatasetIntegrityError(
            "Reference dataset integrity check failed: recorded SHA-256 does not "
            "match the CSV on disk."
        )

    frame = pd.read_csv(settings.reference_csv)
    expected_columns = [SAMPLE_ID_COLUMN, *FEATURE_COLUMNS, TARGET_COLUMN]
    if list(frame.columns) != expected_columns:
        raise DatasetIntegrityError(
            f"Unexpected reference CSV columns: {list(frame.columns)}"
        )
    if len(frame) != metadata.get("n_samples"):
        raise DatasetIntegrityError("Reference row count does not match metadata.")
    return ReferenceDataset(frame=frame, metadata=metadata)


def load_training_frame(settings: Settings) -> pd.DataFrame:
    """Load the deterministic training split used to fit trusted models."""
    if not settings.training_csv.exists():
        create_reference_dataset(settings)
    frame = pd.read_csv(settings.training_csv)
    expected = ["training_index", *FEATURE_COLUMNS, TARGET_COLUMN]
    if list(frame.columns) != expected:
        raise DatasetIntegrityError(
            f"Unexpected training CSV columns: {list(frame.columns)}"
        )
    return frame


def reference_features(reference: ReferenceDataset) -> tuple[np.ndarray, np.ndarray]:
    frame = reference.frame
    X = frame[FEATURE_COLUMNS].to_numpy(dtype=float)
    y = frame[TARGET_COLUMN].to_numpy(dtype=int)
    return X, y
