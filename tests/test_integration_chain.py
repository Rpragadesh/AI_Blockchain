"""Live Hardhat-chain integration tests.

These tests are skipped automatically when the configured RPC endpoint or
contract is unavailable. They never fabricate addresses or transaction hashes:
every value asserted comes from the running chain or the deployment record.

Optional write tests (which add a uniquely named probe model to the local
development chain) require::

    $env:RUN_CHAIN_WRITE_TESTS="1"

and a configured ``BLOCKCHAIN_PRIVATE_KEY`` for the contract owner or an
authorized registrar. They are intended only for the local Hardhat network.
"""

from __future__ import annotations

import os
import re
import uuid

import pytest
from web3 import Web3

from fingerprint_ai.blockchain import BlockchainRegistry
from fingerprint_ai.config import load_settings
from fingerprint_ai.services import load_trusted_baseline

pytestmark = pytest.mark.integration

BYTES32_PATTERN = re.compile(r"^0x[0-9a-f]{64}$")


@pytest.fixture(scope="module")
def live_settings():
    settings = load_settings()
    status = BlockchainRegistry(settings).status()
    if status["status"] != "available":
        pytest.skip(f"Live chain unavailable: {status.get('error')}")
    return settings


def test_live_chain_status(live_settings) -> None:
    status = BlockchainRegistry(live_settings).status()

    assert status["status"] == "available"
    assert status["connected"] is True
    assert status["chain_id"] == 31337
    assert status["is_local_development_chain"] is True
    assert Web3.is_address(status["contract_address"])
    assert Web3.is_address(status["owner"])
    assert status["model_count"] >= 0


def test_deployment_record_is_consistent(live_settings) -> None:
    registry = BlockchainRegistry(live_settings)
    status = registry.status()
    deployment = registry.deployment_info()

    assert deployment["address"] == status["contract_address"]
    if deployment["transaction_hash"]:
        assert BYTES32_PATTERN.match(deployment["transaction_hash"])
    if deployment["deployer"]:
        assert Web3.is_address(deployment["deployer"])


def test_live_verification_of_registered_baseline(live_settings) -> None:
    baseline, _ = load_trusted_baseline(live_settings)
    registry = BlockchainRegistry(live_settings)
    record = registry.get_record(live_settings.model_id)

    if record["status"] != "registered":
        pytest.skip("Trusted baseline is not registered on this chain")

    assert BYTES32_PATTERN.match(record["fingerprint_hash"])
    assert record["version"] >= 1

    result = registry.verify_fingerprint(
        live_settings.model_id, baseline.fingerprint_hash, baseline.fingerprint_hash
    )
    expected_registered = "0x" + baseline.fingerprint_hash

    assert result["registered"] is True
    assert result["registered_hash"] == record["fingerprint_hash"]
    if record["fingerprint_hash"] == expected_registered:
        assert result["status"] == "verified"
        assert result["verified"] is True
        assert result["baseline_anchor_match"] is True
    else:
        # A stale anchor is an honest, reportable state rather than a test
        # failure: the local baseline changed after registration.
        assert result["status"] == "mismatch"
        assert result["baseline_anchor_match"] is False


def test_live_verification_rejects_unregistered_candidate(live_settings) -> None:
    baseline, _ = load_trusted_baseline(live_settings)
    registry = BlockchainRegistry(live_settings)
    if registry.get_record(live_settings.model_id)["status"] != "registered":
        pytest.skip("Trusted baseline is not registered on this chain")

    result = registry.verify_fingerprint(
        live_settings.model_id, baseline.fingerprint_hash, "0" * 64
    )
    assert result["registered"] is True
    assert result["verified"] is False
    assert result["status"] in {"mismatch", "error"}


@pytest.mark.skipif(
    os.getenv("RUN_CHAIN_WRITE_TESTS", "0") != "1",
    reason="Set RUN_CHAIN_WRITE_TESTS=1 to add probe records to the local chain",
)
def test_live_register_update_and_record_verification(live_settings) -> None:
    if not live_settings.blockchain_private_key:
        pytest.skip("BLOCKCHAIN_PRIVATE_KEY is not configured")

    registry = BlockchainRegistry(live_settings)
    model_id = f"pytest-probe-{uuid.uuid4().hex[:10]}"
    fingerprint = "ab" * 32

    registered = registry.register_baseline(
        model_id, fingerprint, "pytest:integration"
    )
    assert BYTES32_PATTERN.match(registered["transaction_hash"])
    assert registered["fingerprint_hash"] == "0x" + fingerprint

    record = registry.get_record(model_id)
    assert record["status"] == "registered"
    assert record["fingerprint_hash"] == "0x" + fingerprint
    assert record["version"] == 1

    verified = registry.verify_fingerprint(model_id, fingerprint, fingerprint)
    assert verified["status"] == "verified"

    updated_hash = "cd" * 32
    updated = registry.update_baseline(
        model_id, updated_hash, "pytest integration update"
    )
    assert BYTES32_PATTERN.match(updated["transaction_hash"])
    assert registry.get_record(model_id)["fingerprint_hash"] == "0x" + updated_hash

    verification_tx = registry.record_verification(model_id, updated_hash)
    assert BYTES32_PATTERN.match(verification_tx["transaction_hash"])
    assert verification_tx["matched"] is True
