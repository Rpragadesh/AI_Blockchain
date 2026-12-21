"""Central configuration for the behavioral-fingerprint framework.

Every project-managed path is resolved relative to the project root unless an
absolute path is explicitly supplied through an environment variable.  No
machine-specific path is hard-coded anywhere in the project.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load_environment() -> None:
    """Load .env from the project root without overriding real env vars."""
    env_file = PROJECT_ROOT / ".env"
    if env_file.exists():
        load_dotenv(env_file, override=False)


_load_environment()


def _resolve_path(value: str | None, default: Path) -> Path:
    """Resolve a configured path relative to the project root."""
    if value is None or not value.strip():
        return default.resolve()
    candidate = Path(value.strip()).expanduser()
    if not candidate.is_absolute():
        candidate = PROJECT_ROOT / candidate
    return candidate.resolve()


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"Environment variable {name} must be an integer") from exc


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"Environment variable {name} must be a number") from exc


@dataclass(frozen=True)
class Settings:
    """Runtime settings resolved from environment variables and defaults."""

    project_root: Path
    data_dir: Path
    reference_dir: Path
    models_dir: Path
    baseline_dir: Path
    candidates_dir: Path
    uploads_dir: Path
    fingerprints_dir: Path
    reports_dir: Path
    audit_db_path: Path
    contract_deployment_file: Path
    contract_artifact_file: Path

    model_id: str
    display_name: str
    random_state: int
    fingerprint_schema_version: str
    preprocessing_version: str
    max_upload_bytes: int

    rpc_url: str
    chain_id: int
    contract_address: str | None
    blockchain_private_key: str | None
    blockchain_timeout_seconds: int

    min_prediction_agreement: float
    max_mean_probability_shift: float
    max_max_probability_shift: float
    max_accuracy_drop: float

    secret_key: str
    flask_host: str
    flask_port: int
    flask_debug: bool
    extra: dict[str, Any] = field(default_factory=dict)

    # -- Convenience paths -------------------------------------------------
    @property
    def reference_csv(self) -> Path:
        return self.reference_dir / "iris_reference.csv"

    @property
    def reference_meta(self) -> Path:
        return self.reference_dir / "iris_reference.meta.json"

    @property
    def training_csv(self) -> Path:
        return self.reference_dir / "iris_training.csv"

    @property
    def baseline_artifact(self) -> Path:
        return self.baseline_dir / "baseline_model.joblib"

    @property
    def baseline_metadata(self) -> Path:
        return self.baseline_dir / "baseline_metadata.json"

    @property
    def baseline_fingerprint_file(self) -> Path:
        return self.fingerprints_dir / "baseline_fingerprint.json"

    @property
    def candidate_registry_file(self) -> Path:
        return self.candidates_dir / "registry.json"

    def ensure_directories(self) -> None:
        for directory in (
            self.data_dir,
            self.reference_dir,
            self.models_dir,
            self.baseline_dir,
            self.candidates_dir,
            self.uploads_dir,
            self.fingerprints_dir,
            self.fingerprints_dir / "candidates",
            self.reports_dir,
            self.audit_db_path.parent,
            self.contract_deployment_file.parent,
        ):
            directory.mkdir(parents=True, exist_ok=True)


def load_settings() -> Settings:
    """Build a fresh Settings object from the current environment.

    A fresh object is intentional: tests and command-line tools can point the
    application at isolated temporary directories through environment vars.
    """
    default_data = PROJECT_ROOT / "data"
    # Vercel/serverless deployments have a read-only project filesystem.
    # Use /tmp for runtime data unless the user explicitly configured a path.
    if os.getenv("VERCEL") and not os.getenv("FINGERPRINT_DATA_DIR"):
        default_data = Path("/tmp/modelsentinel-data")
    data_dir = _resolve_path(os.getenv("FINGERPRINT_DATA_DIR"), default_data)
    blockchain_dir = PROJECT_ROOT / "blockchain"
    default_deployment_file = blockchain_dir / "deployments" / "localhost.json"
    if os.getenv("VERCEL") and not os.getenv("CONTRACT_DEPLOYMENT_FILE"):
        default_deployment_file = data_dir / "blockchain" / "localhost.json"
    deployment_file = _resolve_path(
        os.getenv("CONTRACT_DEPLOYMENT_FILE"),
        default_deployment_file,
    )
    artifact_file = _resolve_path(
        os.getenv("CONTRACT_ARTIFACT_FILE"),
        blockchain_dir
        / "artifacts"
        / "contracts"
        / "ModelFingerprintRegistry.sol"
        / "ModelFingerprintRegistry.json",
    )

    contract_address = os.getenv("CONTRACT_ADDRESS", "").strip() or None
    private_key = os.getenv("BLOCKCHAIN_PRIVATE_KEY", "").strip() or None

    settings = Settings(
        project_root=PROJECT_ROOT,
        data_dir=data_dir,
        reference_dir=_resolve_path(os.getenv("REFERENCE_DIR"), data_dir / "reference"),
        models_dir=_resolve_path(os.getenv("MODELS_DIR"), data_dir / "models"),
        baseline_dir=_resolve_path(
            os.getenv("BASELINE_DIR"), data_dir / "models" / "baseline"
        ),
        candidates_dir=_resolve_path(
            os.getenv("CANDIDATES_DIR"), data_dir / "models" / "candidates"
        ),
        uploads_dir=_resolve_path(os.getenv("UPLOADS_DIR"), data_dir / "uploads"),
        fingerprints_dir=_resolve_path(
            os.getenv("FINGERPRINTS_DIR"), data_dir / "fingerprints"
        ),
        reports_dir=_resolve_path(os.getenv("REPORTS_DIR"), data_dir / "reports"),
        audit_db_path=_resolve_path(
            os.getenv("AUDIT_DB_PATH"), data_dir / "audit.db"
        ),
        contract_deployment_file=deployment_file,
        contract_artifact_file=artifact_file,
        model_id=os.getenv("MODEL_ID", "iris-behavioral-classifier").strip(),
        display_name=os.getenv("MODEL_DISPLAY_NAME", "Iris trusted baseline").strip(),
        random_state=_env_int("RANDOM_STATE", 42),
        fingerprint_schema_version="behavioral-fingerprint/1.0",
        preprocessing_version="standard-scaler-v1",
        max_upload_bytes=_env_int("MAX_UPLOAD_BYTES", 16_384),
        rpc_url=os.getenv("RPC_URL", "http://127.0.0.1:8545").strip(),
        chain_id=_env_int("CHAIN_ID", 31337),
        contract_address=contract_address,
        blockchain_private_key=private_key,
        blockchain_timeout_seconds=_env_int("BLOCKCHAIN_TIMEOUT_SECONDS", 60),
        min_prediction_agreement=_env_float("MIN_PREDICTION_AGREEMENT", 95.0),
        max_mean_probability_shift=_env_float("MAX_MEAN_PROBABILITY_SHIFT", 0.15),
        max_max_probability_shift=_env_float("MAX_MAX_PROBABILITY_SHIFT", 0.50),
        max_accuracy_drop=_env_float("MAX_ACCURACY_DROP", 0.05),
        secret_key=os.getenv("FLASK_SECRET_KEY", "dev-only-change-me"),
        flask_host=os.getenv("FLASK_HOST", "127.0.0.1").strip(),
        flask_port=_env_int("FLASK_PORT", 5000),
        flask_debug=os.getenv("FLASK_DEBUG", "0").strip() in {"1", "true", "yes"},
    )
    return settings


def thresholds_from_settings(settings: Settings) -> dict[str, float]:
    """Return the transparent, configurable detection thresholds."""
    return {
        "min_prediction_agreement": settings.min_prediction_agreement,
        "max_mean_probability_shift": settings.max_mean_probability_shift,
        "max_max_probability_shift": settings.max_max_probability_shift,
        "max_accuracy_drop": settings.max_accuracy_drop,
    }
