"""Shared pytest fixtures.

Every fixture that touches storage is isolated in pytest's temporary
directory. The live blockchain is never contacted by the unit-test fixtures:
the RPC URL points at a closed local port and the deployment file is absent.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import pytest

from fingerprint_ai.config import Settings, load_settings
from fingerprint_ai.services import analyze_candidate, ensure_bootstrap


@contextmanager
def _isolated_environment(root: Path) -> Iterator[None]:
    """Temporarily point all configurable paths at ``root``."""
    values = {
        "FINGERPRINT_DATA_DIR": str(root / "data"),
        "REFERENCE_DIR": str(root / "data" / "reference"),
        "MODELS_DIR": str(root / "data" / "models"),
        "BASELINE_DIR": str(root / "data" / "models" / "baseline"),
        "CANDIDATES_DIR": str(root / "data" / "models" / "candidates"),
        "UPLOADS_DIR": str(root / "data" / "uploads"),
        "FINGERPRINTS_DIR": str(root / "data" / "fingerprints"),
        "REPORTS_DIR": str(root / "data" / "reports"),
        "AUDIT_DB_PATH": str(root / "data" / "audit.db"),
        "CONTRACT_DEPLOYMENT_FILE": str(root / "missing-deployment.json"),
        "CONTRACT_ARTIFACT_FILE": str(root / "missing-artifact.json"),
        "CONTRACT_ADDRESS": "",
        "BLOCKCHAIN_PRIVATE_KEY": "",
        "RPC_URL": "http://127.0.0.1:9",
        "CHAIN_ID": "31337",
        "BLOCKCHAIN_TIMEOUT_SECONDS": "2",
        "FLASK_SECRET_KEY": "pytest-secret-key-not-for-production",
        "FLASK_HOST": "127.0.0.1",
        "FLASK_PORT": "5001",
        "FLASK_DEBUG": "0",
        "MODEL_ID": "iris-behavioral-classifier",
        "MODEL_DISPLAY_NAME": "Iris trusted baseline",
        "RANDOM_STATE": "42",
        "MIN_PREDICTION_AGREEMENT": "95.0",
        "MAX_MEAN_PROBABILITY_SHIFT": "0.15",
        "MAX_MAX_PROBABILITY_SHIFT": "0.50",
        "MAX_ACCURACY_DROP": "0.05",
        "MAX_UPLOAD_BYTES": "16384",
    }
    previous = {key: os.environ.get(key) for key in values}
    os.environ.update(values)
    try:
        yield
    finally:
        for key, old in previous.items():
            if old is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old


def _make_settings(root: Path) -> Settings:
    with _isolated_environment(root):
        return load_settings()


def _bootstrap(settings: Settings) -> Settings:
    ensure_bootstrap(settings)
    return settings


@pytest.fixture(scope="session")
def shared_settings(tmp_path_factory: pytest.TempPathFactory) -> Settings:
    """Bootstrapped, offline settings shared by read-only tests."""
    root = tmp_path_factory.mktemp("model-sentinel-shared")
    return _bootstrap(_make_settings(root))


@pytest.fixture()
def settings(tmp_path: Path) -> Settings:
    """Fresh isolated bootstrapped settings for tests that mutate state."""
    return _bootstrap(_make_settings(tmp_path))


@pytest.fixture()
def clone_report(shared_settings: Settings) -> dict:
    """A completed offline analysis of the identity-control candidate."""
    return analyze_candidate(shared_settings, "baseline-clone", verify_on_chain=False)


@pytest.fixture()
def flask_app(shared_settings: Settings):
    from webapp import create_app

    return create_app(shared_settings, initialize=False, testing=True)


@pytest.fixture()
def client(flask_app):
    return flask_app.test_client()
