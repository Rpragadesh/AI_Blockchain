"""Blockchain client unit tests (offline; live checks are in test_integration_chain)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from fingerprint_ai.blockchain import (
    BlockchainError,
    BlockchainRegistry,
    bytes32_to_hex,
    fingerprint_to_bytes32,
)

VALID_HASH = "9028216e5f3cdc5abf2290c4815ad205b0366b9ecd8c9fa30f9deb3c55a933ba"


def test_fingerprint_to_bytes32_round_trip() -> None:
    raw = fingerprint_to_bytes32(VALID_HASH)
    assert isinstance(raw, bytes)
    assert len(raw) == 32
    assert raw.hex() == VALID_HASH
    assert fingerprint_to_bytes32("0x" + VALID_HASH) == raw
    assert bytes32_to_hex(raw) == "0x" + VALID_HASH


@pytest.mark.parametrize(
    "value",
    [
        "",
        "0x1234",
        "z" * 64,
        VALID_HASH + "00",
        None,
        123,
    ],
)
def test_fingerprint_to_bytes32_rejects_invalid_values(value) -> None:
    with pytest.raises(BlockchainError):
        fingerprint_to_bytes32(value)


def test_bytes32_to_hex_rejects_wrong_length() -> None:
    with pytest.raises(BlockchainError, match="invalid bytes32"):
        bytes32_to_hex(b"\x00" * 31)


def test_status_unavailable_without_deployment(settings) -> None:
    status = BlockchainRegistry(settings).status()
    assert status["status"] == "unavailable"
    assert status["available"] is False
    assert status["connected"] is False
    assert status["error"]
    assert "no on-chain integrity claim" in status["note"]


def test_status_rejects_invalid_configured_address(settings) -> None:
    invalid = replace(settings, contract_address="not-an-address")
    status = BlockchainRegistry(invalid).status()
    assert status["status"] == "unavailable"
    assert "not a valid Ethereum address" in status["error"]


def test_get_record_returns_unavailable_shape(settings) -> None:
    record = BlockchainRegistry(settings).get_record("some-model")
    assert record["status"] == "unavailable"
    assert record["exists"] is False
    assert record["fingerprint_hash"] is None
    assert record["error"]


def test_verify_fingerprint_is_unavailable_offline(settings) -> None:
    result = BlockchainRegistry(settings).verify_fingerprint(
        "some-model", VALID_HASH, VALID_HASH
    )
    assert result["status"] == "unavailable"
    assert result["verified"] is False
    assert result["candidate_hash"] == VALID_HASH
    assert result["registered_hash"] is None


def test_register_offline_raises_safe_error(settings) -> None:
    registry = BlockchainRegistry(settings)
    with pytest.raises(BlockchainError):
        registry.register_baseline("some-model", VALID_HASH, "reference:test")
    with pytest.raises(BlockchainError):
        registry.update_baseline("some-model", VALID_HASH, "legitimate retrain")
    with pytest.raises(BlockchainError):
        registry.record_verification("some-model", VALID_HASH)


def test_update_requires_a_reason(settings) -> None:
    registry = BlockchainRegistry(settings)
    with pytest.raises(BlockchainError, match="reason"):
        registry.update_baseline("some-model", VALID_HASH, "x")
    with pytest.raises(BlockchainError, match="reason"):
        registry.update_baseline("some-model", VALID_HASH, "x" * 300)


def test_invalid_hash_is_rejected_before_network_use(settings) -> None:
    registry = BlockchainRegistry(settings)
    with pytest.raises(BlockchainError, match="64-character"):
        registry.register_baseline("some-model", "short", "reference:test")


def test_safe_error_redacts_long_hex_payloads() -> None:
    message = BlockchainRegistry._safe_error(
        ValueError("failed for key 0x" + "a" * 64)
    )
    assert "0x<redacted>" in message
    assert "a" * 64 not in message


def test_safe_error_truncates_long_messages() -> None:
    message = BlockchainRegistry._safe_error(ValueError("x" * 2000))
    assert len(message) <= 400


def test_deployment_info_without_files(settings) -> None:
    info = BlockchainRegistry(settings).deployment_info()
    assert info["address"] is None
    assert info["chain_id"] is None
    assert "missing-deployment.json" in info["deployment_file"]
    assert "missing-artifact.json" in info["artifact_file"]
