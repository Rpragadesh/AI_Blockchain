"""Reference-dataset reproducibility and integrity tests."""

from __future__ import annotations

import json

import pytest

from fingerprint_ai.dataset import (
    FEATURE_COLUMNS,
    DatasetIntegrityError,
    ReferenceDataset,
    build_reference_dataset,
    create_reference_dataset,
    load_reference_dataset,
    load_training_frame,
    reference_features,
)


def test_build_reference_dataset_is_deterministic() -> None:
    first, first_training, first_meta = build_reference_dataset()
    second, second_training, second_meta = build_reference_dataset()

    assert len(first) == 45
    assert len(first_training) == 105
    assert first_meta["sha256"] == second_meta["sha256"]
    assert first_meta["training_sha256"] == second_meta["training_sha256"]
    assert first.equals(second)
    assert first_training.equals(second_training)
    assert first_meta["reference_indices"] == second_meta["reference_indices"]


def test_reference_dataset_is_stratified() -> None:
    reference, training, metadata = build_reference_dataset()

    assert reference["target"].value_counts().sort_index().tolist() == [15, 15, 15]
    assert training["target"].value_counts().sort_index().tolist() == [35, 35, 35]
    assert metadata["n_samples"] == len(reference)
    assert metadata["n_training_samples"] == len(training)
    assert metadata["target_names"] == ["setosa", "versicolor", "virginica"]
    assert metadata["feature_names"] == FEATURE_COLUMNS


def test_reference_columns_and_feature_shape() -> None:
    reference, _, _ = build_reference_dataset()
    assert list(reference.columns) == [
        "reference_sample_id",
        *FEATURE_COLUMNS,
        "target",
    ]

    X, y = reference_features(ReferenceDataset(frame=reference, metadata={}))
    assert X.shape == (45, 4)
    assert y.shape == (45,)
    assert set(y.tolist()) == {0, 1, 2}


def test_create_reference_dataset_reuses_verified_copy(settings) -> None:
    metadata = create_reference_dataset(settings)
    first_bytes = settings.reference_csv.read_bytes()
    again = create_reference_dataset(settings)

    assert again["sha256"] == metadata["sha256"]
    assert settings.reference_csv.read_bytes() == first_bytes
    assert json.loads(settings.reference_meta.read_text(encoding="utf-8"))["sha256"] == (
        metadata["sha256"]
    )


def test_load_reference_dataset_detects_tampering(settings) -> None:
    load_reference_dataset(settings)
    original = settings.reference_csv.read_text(encoding="utf-8")
    settings.reference_csv.write_text(
        original.replace("5.1,3.5,1.4,0.2", "9.9,9.9,9.9,9.9", 1),
        encoding="utf-8",
    )

    with pytest.raises(DatasetIntegrityError, match="integrity check failed"):
        load_reference_dataset(settings)


def test_load_reference_dataset_regenerates_when_missing(tmp_path, monkeypatch) -> None:
    from fingerprint_ai.config import load_settings

    monkeypatch.setenv("FINGERPRINT_DATA_DIR", str(tmp_path / "fresh-data"))
    fresh = load_settings()
    fresh.ensure_directories()
    dataset = load_reference_dataset(fresh)

    assert len(dataset.frame) == 45
    assert dataset.metadata["dataset_id"] == "iris-fixed-reference-v1"


def test_training_frame_columns(settings) -> None:
    training = load_training_frame(settings)
    assert list(training.columns) == ["training_index", *FEATURE_COLUMNS, "target"]
    assert len(training) == 105
