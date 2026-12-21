"""Template and request helpers."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

from flask import current_app, g

from fingerprint_ai.blockchain import BlockchainRegistry
from fingerprint_ai.config import Settings

_BADGE_MAP = {
    "verified": ("success", "Verified"),
    "available": ("success", "Available"),
    "registered": ("success", "Registered"),
    "no_significant_behavioral_difference": ("success", "No significant change"),
    "no_significant_difference": ("success", "No significant change"),
    "mismatch": ("danger", "Mismatch"),
    "verification_failed": ("danger", "Verification failed"),
    "suspicious_behavioral_change": ("warning", "Suspicious change"),
    "suspicious_change": ("warning", "Suspicious change"),
    "unavailable": ("secondary", "Unavailable"),
    "not_registered": ("warning", "Not registered"),
    "not_requested": ("secondary", "Not requested"),
    "inconclusive": ("secondary", "Inconclusive"),
    "error": ("danger", "Error"),
    "high": ("danger", "High"),
    "medium": ("warning", "Medium"),
    "low": ("info", "Low"),
    "info": ("secondary", "Info"),
    "ready": ("success", "Ready"),
    "missing": ("danger", "Missing"),
    "uploaded_descriptor": ("primary", "Uploaded descriptor"),
    "generated": ("secondary", "Generated"),
    "simulated_tamper": ("danger", "Simulated tamper"),
    "retrained": ("info", "Retrained"),
    "clone": ("secondary", "Clone"),
}


def get_settings() -> Settings:
    return current_app.config["SETTINGS"]


def status_class(status: str | None) -> str:
    return _BADGE_MAP.get(status or "", ("secondary", status or "Unknown"))[0]


def status_label(status: str | None) -> str:
    if not status:
        return "Unknown"
    return _BADGE_MAP.get(status, ("secondary", status.replace("_", " ").title()))[1]


def assessment_class(assessment: str | None) -> str:
    return status_class(assessment)


def assessment_label(assessment: str | None) -> str:
    return status_label(assessment)


def format_datetime(value: str | None, fallback: str = "Not available") -> str:
    if not value:
        return fallback
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).strftime("%d %b %Y, %H:%M UTC")
    except (ValueError, TypeError):
        return value


def short_hash(value: str | None, length: int = 12) -> str:
    if not value:
        return "—"
    clean = value[2:] if value.startswith("0x") else value
    if len(clean) <= length * 2:
        return value
    return f"{value[: length + 2] if value.startswith('0x') else value[:length]}…{clean[-6:]}"


def cached_chain_status(settings: Settings, ttl_seconds: int = 15) -> dict:
    """Cache chain status briefly so page rendering does not repeat RPC calls."""
    now = time.monotonic()
    cache: dict[str, Any] = current_app.extensions.setdefault("chain_status_cache", {})
    entry = cache.get("value")
    if entry and now - cache.get("time", 0) < ttl_seconds:
        return entry
    status = BlockchainRegistry(settings).status()
    cache["value"] = status
    cache["time"] = now
    return status


def invalidate_chain_cache() -> None:
    current_app.extensions.pop("chain_status_cache", None)


def get_default_thresholds(settings: Settings) -> dict:
    return {
        "min_prediction_agreement": settings.min_prediction_agreement,
        "max_mean_probability_shift": settings.max_mean_probability_shift,
        "max_max_probability_shift": settings.max_max_probability_shift,
        "max_accuracy_drop": settings.max_accuracy_drop,
    }


def g_chain_status() -> dict:
    if not hasattr(g, "chain_status"):
        g.chain_status = cached_chain_status(get_settings())
    return g.chain_status
