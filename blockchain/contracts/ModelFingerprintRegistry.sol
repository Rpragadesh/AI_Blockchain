// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/**
 * @title ModelFingerprintRegistry
 * @notice Stores SHA-256 behavioural-fingerprint commitments for machine
 *         learning models. Only hashes and minimal metadata are stored on-chain;
 *         model artifacts and reference data remain off-chain.
 *
 * @dev A bytes32 value stores the raw 32-byte SHA-256 digest, not the 64-byte
 *      hexadecimal text representation.
 *
 *      Security model:
 *      - the owner can authorize/revoke registrars and update records;
 *      - duplicate registration is rejected, preventing accidental overwrites;
 *      - updating a trusted fingerprint is owner-only and emits old/new hashes;
 *      - verification is a read-only view unless explicitly recorded.
 *
 *      A local development chain is suitable for demonstration but does not
 *      provide the decentralization or persistence properties of a public
 *      production blockchain.
 */
contract ModelFingerprintRegistry {
    struct FingerprintRecord {
        bytes32 fingerprintHash;
        address registrant;
        uint64 registeredAt;
        uint64 updatedAt;
        uint32 version;
        string metadataURI;
        bool exists;
    }

    address public owner;
    mapping(address => bool) public registrars;
    mapping(bytes32 => FingerprintRecord) private _records;
    mapping(bytes32 => string) private _modelIds;
    uint256 public modelCount;

    event OwnershipTransferred(address indexed previousOwner, address indexed newOwner);
    event RegistrarAuthorized(address indexed registrar, address indexed authorizedBy);
    event RegistrarRevoked(address indexed registrar, address indexed revokedBy);
    event ModelRegistered(
        bytes32 indexed modelKey,
        string modelId,
        bytes32 fingerprintHash,
        address indexed registrant,
        uint256 timestamp,
        string metadataURI
    );
    event FingerprintUpdated(
        bytes32 indexed modelKey,
        string modelId,
        bytes32 oldFingerprintHash,
        bytes32 newFingerprintHash,
        address indexed updatedBy,
        uint256 timestamp,
        string reason
    );
    event FingerprintVerified(
        bytes32 indexed modelKey,
        string modelId,
        bytes32 candidateFingerprintHash,
        bool matched,
        address indexed verifier,
        uint256 timestamp
    );

    error NotOwner();
    error NotAuthorized();
    error InvalidAddress();
    error InvalidModelId();
    error InvalidFingerprint();
    error ModelAlreadyRegistered(bytes32 modelKey);
    error ModelNotFound(bytes32 modelKey);
    error EmptyReason();

    modifier onlyOwner() {
        if (msg.sender != owner) revert NotOwner();
        _;
    }

    modifier onlyRegistrar() {
        if (msg.sender != owner && !registrars[msg.sender]) revert NotAuthorized();
        _;
    }

    constructor() {
        owner = msg.sender;
        emit OwnershipTransferred(address(0), msg.sender);
    }

    function authorizeRegistrar(address registrar) external onlyOwner {
        if (registrar == address(0)) revert InvalidAddress();
        registrars[registrar] = true;
        emit RegistrarAuthorized(registrar, msg.sender);
    }

    function revokeRegistrar(address registrar) external onlyOwner {
        registrars[registrar] = false;
        emit RegistrarRevoked(registrar, msg.sender);
    }

    function transferOwnership(address newOwner) external onlyOwner {
        if (newOwner == address(0)) revert InvalidAddress();
        address previous = owner;
        owner = newOwner;
        emit OwnershipTransferred(previous, newOwner);
    }

    function registerModel(
        string calldata modelId,
        bytes32 fingerprintHash,
        string calldata metadataURI
    ) external onlyRegistrar {
        if (bytes(modelId).length == 0) revert InvalidModelId();
        if (fingerprintHash == bytes32(0)) revert InvalidFingerprint();
        bytes32 modelKey = keccak256(bytes(modelId));
        if (_records[modelKey].exists) revert ModelAlreadyRegistered(modelKey);

        _records[modelKey] = FingerprintRecord({
            fingerprintHash: fingerprintHash,
            registrant: msg.sender,
            registeredAt: uint64(block.timestamp),
            updatedAt: uint64(block.timestamp),
            version: 1,
            metadataURI: metadataURI,
            exists: true
        });
        _modelIds[modelKey] = modelId;
        modelCount += 1;

        emit ModelRegistered(
            modelKey,
            modelId,
            fingerprintHash,
            msg.sender,
            block.timestamp,
            metadataURI
        );
    }

    function updateFingerprint(
        string calldata modelId,
        bytes32 newFingerprintHash,
        string calldata reason,
        string calldata metadataURI
    ) external onlyOwner {
        bytes32 modelKey = keccak256(bytes(modelId));
        FingerprintRecord storage record = _records[modelKey];
        if (!record.exists) revert ModelNotFound(modelKey);
        if (newFingerprintHash == bytes32(0)) revert InvalidFingerprint();
        if (bytes(reason).length == 0) revert EmptyReason();

        bytes32 previousHash = record.fingerprintHash;
        record.fingerprintHash = newFingerprintHash;
        record.updatedAt = uint64(block.timestamp);
        record.version += 1;
        record.registrant = msg.sender;
        record.metadataURI = metadataURI;

        emit FingerprintUpdated(
            modelKey,
            modelId,
            previousHash,
            newFingerprintHash,
            msg.sender,
            block.timestamp,
            reason
        );
    }

    /// @notice Compare a candidate hash with the registered trusted hash.
    function verifyFingerprint(
        string calldata modelId,
        bytes32 candidateFingerprintHash
    ) external view returns (bool matched, bytes32 registeredHash) {
        bytes32 modelKey = keccak256(bytes(modelId));
        FingerprintRecord storage record = _records[modelKey];
        if (!record.exists) revert ModelNotFound(modelKey);
        return (record.fingerprintHash == candidateFingerprintHash, record.fingerprintHash);
    }

    /// @notice Optionally persist a verification event (costs gas).
    function recordVerification(
        string calldata modelId,
        bytes32 candidateFingerprintHash
    ) external onlyRegistrar returns (bool matched) {
        bytes32 modelKey = keccak256(bytes(modelId));
        FingerprintRecord storage record = _records[modelKey];
        if (!record.exists) revert ModelNotFound(modelKey);
        matched = record.fingerprintHash == candidateFingerprintHash;
        emit FingerprintVerified(
            modelKey,
            modelId,
            candidateFingerprintHash,
            matched,
            msg.sender,
            block.timestamp
        );
    }

    function isRegistered(string calldata modelId) external view returns (bool) {
        return _records[keccak256(bytes(modelId))].exists;
    }

    function getFingerprint(string calldata modelId) external view returns (bytes32) {
        bytes32 modelKey = keccak256(bytes(modelId));
        if (!_records[modelKey].exists) revert ModelNotFound(modelKey);
        return _records[modelKey].fingerprintHash;
    }

    function getRecord(
        string calldata modelId
    )
        external
        view
        returns (
            bytes32 fingerprintHash,
            address registrant,
            uint64 registeredAt,
            uint64 updatedAt,
            uint32 version,
            string memory metadataURI,
            bool exists
        )
    {
        bytes32 modelKey = keccak256(bytes(modelId));
        FingerprintRecord storage record = _records[modelKey];
        if (!record.exists) revert ModelNotFound(modelKey);
        return (
            record.fingerprintHash,
            record.registrant,
            record.registeredAt,
            record.updatedAt,
            record.version,
            record.metadataURI,
            record.exists
        );
    }

    function getModelId(string calldata modelId) external view returns (string memory) {
        return _modelIds[keccak256(bytes(modelId))];
    }
}
