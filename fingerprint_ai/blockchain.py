"""Web3.py client for the ModelFingerprintRegistry smart contract.

Reads are safe when the local Hardhat node is offline: the application returns
``status: unavailable`` and continues with local behavioral comparison.  Writes
require a configured private key and an authorized account.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from eth_account import Account
from web3 import Web3
from web3.exceptions import ContractLogicError, TimeExhausted, Web3Exception

from .config import Settings

HASH_HEX_PATTERN = re.compile(r"^(0x)?[0-9a-fA-F]{64}$")


class BlockchainError(RuntimeError):
    """User-safe blockchain failure."""


def fingerprint_to_bytes32(fingerprint_hash: str) -> bytes:
    """Convert a 32-byte SHA-256 hex digest to bytes32 (never a UTF-8 string)."""
    if not isinstance(fingerprint_hash, str) or not HASH_HEX_PATTERN.match(
        fingerprint_hash
    ):
        raise BlockchainError("Fingerprint must be a 64-character hexadecimal SHA-256")
    clean = fingerprint_hash[2:] if fingerprint_hash.startswith("0x") else fingerprint_hash
    return bytes.fromhex(clean)


def bytes32_to_hex(value: Any) -> str:
    if isinstance(value, (bytes, bytearray)):
        raw = bytes(value)
    else:
        try:
            raw = bytes(value)
        except Exception as exc:  # noqa: BLE001
            raise BlockchainError("Contract returned a non-bytes fingerprint value") from exc
    if len(raw) != 32:
        raise BlockchainError("Contract returned an invalid bytes32 fingerprint")
    return "0x" + raw.hex()


def _iso_timestamp(value: int | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.fromtimestamp(int(value), tz=timezone.utc).isoformat(
            timespec="seconds"
        )
    except (ValueError, OSError, OverflowError):
        return None


class BlockchainRegistry:
    """Thin, testable wrapper around the deployed registry contract."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._deployment: dict | None = None
        self._deployment_loaded = False

    # -- configuration -----------------------------------------------------
    def _load_deployment(self) -> dict | None:
        if self._deployment_loaded:
            return self._deployment
        self._deployment_loaded = True
        path = self.settings.contract_deployment_file
        if path.exists():
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                if payload.get("address") and payload.get("abi"):
                    self._deployment = payload
            except (OSError, json.JSONDecodeError):
                self._deployment = None
        return self._deployment

    def _load_abi(self) -> list | None:
        deployment = self._load_deployment()
        if deployment and isinstance(deployment.get("abi"), list):
            return deployment["abi"]
        artifact_path = self.settings.contract_artifact_file
        if artifact_path.exists():
            try:
                artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
                abi = artifact.get("abi")
                if isinstance(abi, list):
                    return abi
            except (OSError, json.JSONDecodeError):
                return None
        return None

    def _resolve_address(self) -> str | None:
        configured = self.settings.contract_address
        deployment = self._load_deployment()
        if configured:
            if not Web3.is_address(configured):
                raise BlockchainError("CONTRACT_ADDRESS is not a valid Ethereum address")
            return Web3.to_checksum_address(configured)
        if deployment and deployment.get("address"):
            address = deployment["address"]
            if not Web3.is_address(address):
                raise BlockchainError("Deployment file contains an invalid contract address")
            return Web3.to_checksum_address(address)
        return None

    def _web3(self, read_only: bool = True) -> Web3:
        timeout = 4 if read_only else self.settings.blockchain_timeout_seconds
        provider = Web3.HTTPProvider(
            self.settings.rpc_url, request_kwargs={"timeout": timeout}
        )
        return Web3(provider)

    def _contract(self, w3: Web3):
        address = self._resolve_address()
        abi = self._load_abi()
        if not address or not abi:
            raise BlockchainError(
                "No deployed contract is configured. Compile and deploy "
                "ModelFingerprintRegistry, or set CONTRACT_ADDRESS."
            )
        return w3.eth.contract(address=address, abi=abi)

    # -- status ------------------------------------------------------------
    def status(self) -> dict:
        address = None
        try:
            address = self._resolve_address()
        except BlockchainError as exc:
            return self._unavailable(str(exc))

        if not address:
            return self._unavailable(
                "Contract address not found. Run the Hardhat deployment first or set "
                "CONTRACT_ADDRESS."
            )
        if not self._load_abi():
            return self._unavailable("Contract ABI not found. Compile the Hardhat contract.")

        w3 = self._web3(read_only=True)
        try:
            if not w3.is_connected():
                return self._unavailable(
                    f"Cannot connect to blockchain RPC at {self.settings.rpc_url}. "
                    "Start the local Hardhat node."
                )
            chain_id = int(w3.eth.chain_id)
            block_number = int(w3.eth.block_number)
            if chain_id != self.settings.chain_id:
                return self._unavailable(
                    f"Connected chain id {chain_id} does not match configured "
                    f"CHAIN_ID {self.settings.chain_id}."
                )
            contract = self._contract(w3)
            code = w3.eth.get_code(address)
            if not code or code == b"" or code == "0x":
                return self._unavailable(
                    "No contract bytecode exists at the configured address on this chain."
                )
            owner = contract.functions.owner().call()
            model_count = contract.functions.modelCount().call()
            return {
                "status": "available",
                "available": True,
                "connected": True,
                "rpc_url": self.settings.rpc_url,
                "chain_id": chain_id,
                "network": "localhost (Hardhat development chain)",
                "contract_address": address,
                "contract_source": (
                    "CONTRACT_ADDRESS environment variable"
                    if self.settings.contract_address
                    else self.settings.contract_deployment_file.name
                ),
                "owner": owner,
                "model_count": int(model_count),
                "block_number": block_number,
                "is_local_development_chain": chain_id == 31337,
                "error": None,
                "note": (
                    "A local Hardhat chain is a demonstration environment. It is not a "
                    "public, independently distributed production blockchain."
                ),
            }
        except (Web3Exception, OSError, ValueError, Exception) as exc:  # noqa: BLE001
            return self._unavailable(self._safe_error(exc))

    def _unavailable(self, message: str) -> dict:
        return {
            "status": "unavailable",
            "available": False,
            "connected": False,
            "rpc_url": self.settings.rpc_url,
            "chain_id": None,
            "network": None,
            "contract_address": self.settings.contract_address,
            "owner": None,
            "model_count": None,
            "block_number": None,
            "is_local_development_chain": None,
            "error": message,
            "note": (
                "Blockchain verification is unavailable. Local fingerprint comparison "
                "is still shown, but no on-chain integrity claim is made."
            ),
        }

    @staticmethod
    def _safe_error(exc: Exception) -> str:
        """Produce a safe error string without private keys or full payloads."""
        if isinstance(exc, ContractLogicError):
            message = str(exc)
        elif isinstance(exc, TimeExhausted):
            return "Blockchain transaction timed out while waiting for a receipt."
        else:
            message = f"{type(exc).__name__}: {exc}"
        message = re.sub(r"0x[0-9a-fA-F]{64,}", "0x<redacted>", message)
        return message[:400]

    # -- reads -------------------------------------------------------------
    def get_record(self, model_id: str) -> dict:
        status = self.status()
        if status["status"] != "available":
            return {
                "status": "unavailable",
                "exists": False,
                "fingerprint_hash": None,
                "registrant": None,
                "registered_at": None,
                "updated_at": None,
                "version": 0,
                "metadata_uri": None,
                "error": status.get("error"),
                "chain": status,
            }
        w3 = self._web3(read_only=True)
        try:
            contract = self._contract(w3)
            exists = contract.functions.isRegistered(model_id).call()
            if not exists:
                return {
                    "status": "not_registered",
                    "exists": False,
                    "fingerprint_hash": None,
                    "registrant": None,
                    "registered_at": None,
                    "updated_at": None,
                    "version": 0,
                    "metadata_uri": None,
                    "error": None,
                    "chain": status,
                }
            record = contract.functions.getRecord(model_id).call()
            # Record layout: fingerprintHash, registrant, registeredAt,
            # updatedAt, version, metadataURI, exists
            return {
                "status": "registered",
                "exists": bool(record[6]),
                "fingerprint_hash": bytes32_to_hex(record[0]),
                "registrant": record[1],
                "registered_at": _iso_timestamp(record[2]),
                "updated_at": _iso_timestamp(record[3]),
                "version": int(record[4]),
                "metadata_uri": record[5],
                "error": None,
                "chain": status,
            }
        except (Web3Exception, OSError, ValueError, Exception) as exc:  # noqa: BLE001
            return {
                "status": "error",
                "exists": False,
                "fingerprint_hash": None,
                "registrant": None,
                "registered_at": None,
                "updated_at": None,
                "version": 0,
                "metadata_uri": None,
                "error": self._safe_error(exc),
                "chain": status,
            }

    def verify_fingerprint(
        self, model_id: str, baseline_hash: str, candidate_hash: str
    ) -> dict:
        """Compare a candidate fingerprint with the on-chain trusted record.

        ``baseline_hash`` is the locally recomputed trusted fingerprint and is
        checked against the chain so a stale/incorrect local baseline is visible.
        """
        record = self.get_record(model_id)
        if record["status"] == "unavailable":
            return {
                "status": "unavailable",
                "verified": False,
                "registered": False,
                "registered_hash": None,
                "candidate_hash": candidate_hash,
                "baseline_anchor_match": None,
                "error": record.get("error"),
                "record": record,
            }
        if record["status"] == "not_registered":
            return {
                "status": "not_registered",
                "verified": False,
                "registered": False,
                "registered_hash": None,
                "candidate_hash": candidate_hash,
                "baseline_anchor_match": None,
                "error": "The trusted baseline fingerprint has not been registered on-chain.",
                "record": record,
            }
        if record["status"] != "registered":
            return {
                "status": "unavailable",
                "verified": False,
                "registered": False,
                "registered_hash": None,
                "candidate_hash": candidate_hash,
                "baseline_anchor_match": None,
                "error": record.get("error"),
                "record": record,
            }

        registered_hash = record["fingerprint_hash"]
        try:
            candidate_bytes = fingerprint_to_bytes32(candidate_hash)
            baseline_bytes = fingerprint_to_bytes32(baseline_hash)
            registered_bytes = fingerprint_to_bytes32(registered_hash)
        except BlockchainError as exc:
            return {
                "status": "error",
                "verified": False,
                "registered": True,
                "registered_hash": registered_hash,
                "candidate_hash": candidate_hash,
                "baseline_anchor_match": None,
                "error": str(exc),
                "record": record,
            }

        w3 = self._web3(read_only=True)
        try:
            contract = self._contract(w3)
            on_chain_match, on_chain_hash = contract.functions.verifyFingerprint(
                model_id, candidate_bytes
            ).call()
            verified = bool(on_chain_match) and bytes(on_chain_hash) == candidate_bytes
            baseline_anchor_match = bytes(registered_bytes) == baseline_bytes
            status = "verified" if (verified and baseline_anchor_match) else "mismatch"
            error = None
            if verified and not baseline_anchor_match:
                error = (
                    "The local trusted baseline fingerprint does not match the hash "
                    "registered on-chain. The on-chain anchor may be stale or the local "
                    "baseline may have been altered."
                )
            elif not verified:
                error = (
                    "Candidate fingerprint does not match the hash registered on-chain."
                )
            return {
                "status": status,
                "verified": status == "verified",
                "registered": True,
                "registered_hash": registered_hash,
                "candidate_hash": candidate_hash,
                "baseline_hash": baseline_hash,
                "baseline_anchor_match": baseline_anchor_match,
                "on_chain_result": bool(on_chain_match),
                "error": error,
                "record": record,
            }
        except (Web3Exception, ValueError, Exception) as exc:  # noqa: BLE001
            return {
                "status": "error",
                "verified": False,
                "registered": True,
                "registered_hash": registered_hash,
                "candidate_hash": candidate_hash,
                "baseline_anchor_match": None,
                "error": self._safe_error(exc),
                "record": record,
            }

    # -- writes ------------------------------------------------------------
    def _account(self) -> tuple[Any, str]:
        key = self.settings.blockchain_private_key
        if not key:
            raise BlockchainError(
                "BLOCKCHAIN_PRIVATE_KEY is not configured. Writes require an authorized "
                "Hardhat development account."
            )
        try:
            account = Account.from_key(key)
        except Exception as exc:  # noqa: BLE001
            raise BlockchainError("Configured blockchain private key is invalid") from exc
        return account, Web3.to_checksum_address(account.address)

    def _send_transaction(self, function_call, gas_buffer: float = 1.25) -> dict:
        status = self.status()
        if status["status"] != "available":
            raise BlockchainError(status.get("error") or "Blockchain is unavailable.")
        account, sender = self._account()
        w3 = self._web3(read_only=False)
        try:
            contract = self._contract(w3)
            is_owner = Web3.to_checksum_address(contract.functions.owner().call()) == sender
            is_registrar = bool(contract.functions.registrars(sender).call())
            if not (is_owner or is_registrar):
                raise BlockchainError(
                    "The configured account is not the contract owner or an authorized "
                    "registrar; the transaction was not sent."
                )
            nonce = w3.eth.get_transaction_count(sender)
            transaction = function_call.build_transaction(
                {
                    "from": sender,
                    "nonce": nonce,
                    "chainId": int(w3.eth.chain_id),
                    "gasPrice": int(w3.eth.gas_price),
                }
            )
            try:
                estimated = w3.eth.estimate_gas(transaction)
                transaction["gas"] = int(estimated * gas_buffer)
            except (Web3Exception, ValueError, ContractLogicError) as exc:
                raise BlockchainError(
                    f"Transaction preflight failed: {self._safe_error(exc)}"
                ) from exc

            signed = Account.sign_transaction(transaction, account.key)
            tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
            tx_hex = tx_hash.hex()
            if not tx_hex.startswith("0x"):
                tx_hex = "0x" + tx_hex
            receipt = w3.eth.wait_for_transaction_receipt(
                tx_hash, timeout=self.settings.blockchain_timeout_seconds
            )
            if int(receipt.status) != 1:
                raise BlockchainError("Transaction was mined but reverted.")
            return {
                "transaction_hash": tx_hex,
                "block_number": int(receipt.blockNumber),
                "gas_used": int(receipt.gasUsed),
                "sender": sender,
                "chain_id": int(w3.eth.chain_id),
                "status": "confirmed",
            }
        except BlockchainError:
            raise
        except (Web3Exception, OSError, ValueError, TimeExhausted, Exception) as exc:  # noqa: BLE001
            raise BlockchainError(self._safe_error(exc)) from exc

    def register_baseline(
        self, model_id: str, fingerprint_hash: str, metadata_uri: str = ""
    ) -> dict:
        if not model_id or len(model_id) > 128:
            raise BlockchainError("Model id must be 1-128 characters")
        if len(metadata_uri) > 512:
            raise BlockchainError("metadata_uri must be at most 512 characters")
        fingerprint_bytes = fingerprint_to_bytes32(fingerprint_hash)
        record = self.get_record(model_id)
        if record["status"] == "unavailable":
            raise BlockchainError(record.get("error") or "Blockchain is unavailable.")
        if record["status"] == "registered":
            raise BlockchainError(
                "A trusted fingerprint is already registered for this model. "
                "Authorized updates use the separate update operation."
            )
        w3 = self._web3(read_only=True)
        contract = self._contract(w3)
        call = contract.functions.registerModel(
            model_id, fingerprint_bytes, metadata_uri
        )
        result = self._send_transaction(call)
        result.update(
            {
                "action": "register",
                "model_id": model_id,
                "fingerprint_hash": "0x" + fingerprint_bytes.hex(),
                "metadata_uri": metadata_uri,
            }
        )
        return result

    def update_baseline(
        self, model_id: str, fingerprint_hash: str, reason: str, metadata_uri: str = ""
    ) -> dict:
        if not reason or len(reason.strip()) < 3:
            raise BlockchainError("An update reason of at least 3 characters is required")
        if len(reason) > 256:
            raise BlockchainError("Update reason must be at most 256 characters")
        status = self.status()
        if status["status"] != "available":
            raise BlockchainError(status.get("error") or "Blockchain is unavailable.")
        fingerprint_bytes = fingerprint_to_bytes32(fingerprint_hash)
        _, sender = self._account()
        w3 = self._web3(read_only=True)
        contract = self._contract(w3)
        if Web3.to_checksum_address(contract.functions.owner().call()) != sender:
            raise BlockchainError(
                "Only the contract owner may update a trusted fingerprint. The "
                "configured account is not the owner."
            )
        call = contract.functions.updateFingerprint(
            model_id, fingerprint_bytes, reason, metadata_uri
        )
        result = self._send_transaction(call)
        result.update(
            {
                "action": "update",
                "model_id": model_id,
                "fingerprint_hash": "0x" + fingerprint_bytes.hex(),
                "reason": reason,
                "metadata_uri": metadata_uri,
            }
        )
        return result

    def record_verification(
        self, model_id: str, candidate_hash: str
    ) -> dict:
        """Optionally persist a verification result as an on-chain event."""
        candidate_bytes = fingerprint_to_bytes32(candidate_hash)
        w3 = self._web3(read_only=True)
        contract = self._contract(w3)
        call = contract.functions.recordVerification(model_id, candidate_bytes)
        result = self._send_transaction(call)
        matched = bool(
            contract.functions.verifyFingerprint(model_id, candidate_bytes).call()[0]
        )
        result.update(
            {
                "action": "record_verification",
                "model_id": model_id,
                "candidate_hash": "0x" + candidate_bytes.hex(),
                "matched": matched,
            }
        )
        return result

    def deployment_info(self) -> dict:
        deployment = self._load_deployment() or {}
        return {
            "deployment_file": str(self._safe_relative(self.settings.contract_deployment_file)),
            "artifact_file": str(self._safe_relative(self.settings.contract_artifact_file)),
            "network": deployment.get("network"),
            "chain_id": deployment.get("chainId"),
            "address": deployment.get("address"),
            "deployer": deployment.get("deployer"),
            "transaction_hash": deployment.get("transactionHash"),
            "deployed_at": deployment.get("deployedAt"),
        }

    def _safe_relative(self, path: Path) -> Path:
        try:
            return path.relative_to(self.settings.project_root)
        except ValueError:
            return Path(path.name)
