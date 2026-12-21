"""Evaluation metrics used for model comparison and fingerprint metadata."""

from __future__ import annotations

import math

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)


def _round(value: float, digits: int = 10) -> float:
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("Metric is not finite")
    return round(value, digits)


def classification_metrics(
    y_true: np.ndarray, y_pred: np.ndarray, n_classes: int = 3
) -> dict:
    """Return a compact, JSON-safe metric dictionary.

    Macro-averaged precision/recall/F1 are used because the reference set is
    balanced but the metric remains meaningful if the split changes.
    """
    y_true = np.asarray(y_true, dtype=int)
    y_pred = np.asarray(y_pred, dtype=int)
    if y_true.shape != y_pred.shape:
        raise ValueError("y_true and y_pred must have the same shape")

    labels = list(range(n_classes))
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, average=None, zero_division=0
    )
    precision_macro, recall_macro, f1_macro, _ = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, average="macro", zero_division=0
    )
    matrix = confusion_matrix(y_true, y_pred, labels=labels)
    return {
        "n_samples": int(len(y_true)),
        "n_correct": int(np.sum(y_true == y_pred)),
        "accuracy": _round(accuracy_score(y_true, y_pred)),
        "precision_macro": _round(precision_macro),
        "recall_macro": _round(recall_macro),
        "f1_macro": _round(f1_macro),
        "per_class": [
            {
                "label": int(label),
                "precision": _round(precision[index]),
                "recall": _round(recall[index]),
                "f1": _round(f1[index]),
                "support": int(support[index]),
            }
            for index, label in enumerate(labels)
        ],
        "confusion_matrix": matrix.astype(int).tolist(),
    }


def probability_metrics(probabilities: np.ndarray | None) -> dict:
    """Summarise a probability matrix (rows are samples)."""
    if probabilities is None:
        return {
            "available": False,
            "mean_max_confidence": None,
            "min_max_confidence": None,
            "mean_entropy_bits": None,
        }

    probs = np.asarray(probabilities, dtype=float)
    if probs.ndim != 2 or probs.shape[0] == 0:
        raise ValueError("Probability matrix must be a non-empty 2-D array")
    clipped = np.clip(probs, 1e-12, 1.0)
    entropy = -np.sum(clipped * np.log2(clipped), axis=1)
    max_confidence = np.max(probs, axis=1)
    return {
        "available": True,
        "mean_max_confidence": _round(np.mean(max_confidence)),
        "min_max_confidence": _round(np.min(max_confidence)),
        "mean_entropy_bits": _round(np.mean(entropy)),
    }
