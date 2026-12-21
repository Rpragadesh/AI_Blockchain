const { expect } = require("chai");
const { ethers } = require("hardhat");
const { loadFixture } = require("@nomicfoundation/hardhat-toolbox/network-helpers");

const MODEL_ID = "iris-behavioral-classifier";
const OTHER_MODEL_ID = "iris-secondary-model";

function hashOf(text) {
  return ethers.sha256(ethers.toUtf8Bytes(text));
}

async function deployRegistryFixture() {
  const [owner, registrar, outsider] = await ethers.getSigners();
  const factory = await ethers.getContractFactory("ModelFingerprintRegistry");
  const registry = await factory.deploy();
  await registry.waitForDeployment();
  return { registry, owner, registrar, outsider };
}

describe("ModelFingerprintRegistry", function () {
  it("sets the deployer as owner and starts empty", async function () {
    const { registry, owner } = await loadFixture(deployRegistryFixture);
    expect(await registry.owner()).to.equal(owner.address);
    expect(await registry.modelCount()).to.equal(0);
    expect(await registry.isRegistered(MODEL_ID)).to.equal(false);
  });

  it("registers a trusted fingerprint and emits ModelRegistered", async function () {
    const { registry, owner } = await loadFixture(deployRegistryFixture);
    const fingerprint = hashOf("trusted-fingerprint");
    const modelKey = ethers.keccak256(ethers.toUtf8Bytes(MODEL_ID));

    await expect(
      registry.registerModel(MODEL_ID, fingerprint, "reference:iris-fixed-reference-v1")
    )
      .to.emit(registry, "ModelRegistered")
      .withArgs(
        modelKey,
        MODEL_ID,
        fingerprint,
        owner.address,
        (value) => value > 0n,
        "reference:iris-fixed-reference-v1"
      );

    expect(await registry.modelCount()).to.equal(1);
    expect(await registry.isRegistered(MODEL_ID)).to.equal(true);
    expect(await registry.getFingerprint(MODEL_ID)).to.equal(fingerprint);
  });

  it("returns the complete registration record", async function () {
    const { registry, owner } = await loadFixture(deployRegistryFixture);
    const fingerprint = hashOf("trusted-fingerprint");
    await registry.registerModel(MODEL_ID, fingerprint, "ipfs://example");

    const record = await registry.getRecord(MODEL_ID);
    expect(record.fingerprintHash).to.equal(fingerprint);
    expect(record.registrant).to.equal(owner.address);
    expect(record.registeredAt).to.be.greaterThan(0n);
    expect(record.updatedAt).to.be.greaterThan(0n);
    expect(record.version).to.equal(1n);
    expect(record.metadataURI).to.equal("ipfs://example");
    expect(record.exists).to.equal(true);
  });

  it("rejects duplicate registration to protect the trusted record", async function () {
    const { registry } = await loadFixture(deployRegistryFixture);
    const fingerprint = hashOf("trusted-fingerprint");
    const modelKey = ethers.keccak256(ethers.toUtf8Bytes(MODEL_ID));
    await registry.registerModel(MODEL_ID, fingerprint, "");

    await expect(
      registry.registerModel(MODEL_ID, hashOf("replacement"), "")
    ).to.be.revertedWithCustomError(registry, "ModelAlreadyRegistered")
      .withArgs(modelKey);
  });

  it("rejects zero hashes and empty model ids", async function () {
    const { registry } = await loadFixture(deployRegistryFixture);
    await expect(
      registry.registerModel(MODEL_ID, ethers.ZeroHash, "")
    ).to.be.revertedWithCustomError(registry, "InvalidFingerprint");
    await expect(
      registry.registerModel("", hashOf("fingerprint"), "")
    ).to.be.revertedWithCustomError(registry, "InvalidModelId");
  });

  it("rejects registration from an unauthorized account", async function () {
    const { registry, outsider } = await loadFixture(deployRegistryFixture);
    await expect(
      registry
        .connect(outsider)
        .registerModel(MODEL_ID, hashOf("fingerprint"), "")
    ).to.be.revertedWithCustomError(registry, "NotAuthorized");
  });

  it("allows an owner-authorized registrar to register", async function () {
    const { registry, registrar } = await loadFixture(deployRegistryFixture);
    await expect(registry.authorizeRegistrar(registrar.address))
      .to.emit(registry, "RegistrarAuthorized");
    expect(await registry.registrars(registrar.address)).to.equal(true);

    await expect(
      registry
        .connect(registrar)
        .registerModel(OTHER_MODEL_ID, hashOf("registrar-fingerprint"), "")
    ).to.emit(registry, "ModelRegistered");

    expect(await registry.isRegistered(OTHER_MODEL_ID)).to.equal(true);
  });

  it("revoked registrars can no longer register", async function () {
    const { registry, registrar } = await loadFixture(deployRegistryFixture);
    await registry.authorizeRegistrar(registrar.address);
    await expect(registry.revokeRegistrar(registrar.address))
      .to.emit(registry, "RegistrarRevoked");
    await expect(
      registry
        .connect(registrar)
        .registerModel(OTHER_MODEL_ID, hashOf("fingerprint"), "")
    ).to.be.revertedWithCustomError(registry, "NotAuthorized");
  });

  it("verifies a matching candidate fingerprint", async function () {
    const { registry } = await loadFixture(deployRegistryFixture);
    const fingerprint = hashOf("trusted-fingerprint");
    await registry.registerModel(MODEL_ID, fingerprint, "");

    const [matched, registeredHash] = await registry.verifyFingerprint(
      MODEL_ID,
      fingerprint
    );
    expect(matched).to.equal(true);
    expect(registeredHash).to.equal(fingerprint);
  });

  it("fails verification after a fingerprint mismatch", async function () {
    const { registry } = await loadFixture(deployRegistryFixture);
    const trusted = hashOf("trusted-fingerprint");
    await registry.registerModel(MODEL_ID, trusted, "");

    const [matched, registeredHash] = await registry.verifyFingerprint(
      MODEL_ID,
      hashOf("modified-fingerprint")
    );
    expect(matched).to.equal(false);
    expect(registeredHash).to.equal(trusted);
  });

  it("rejects verification for an unknown model", async function () {
    const { registry } = await loadFixture(deployRegistryFixture);
    await expect(
      registry.verifyFingerprint("missing-model", hashOf("anything"))
    ).to.be.revertedWithCustomError(registry, "ModelNotFound");
  });

  it("allows the owner to update a trusted fingerprint and emits old/new hashes", async function () {
    const { registry, owner } = await loadFixture(deployRegistryFixture);
    const oldHash = hashOf("old-fingerprint");
    const newHash = hashOf("new-fingerprint");
    await registry.registerModel(MODEL_ID, oldHash, "");

    await expect(
      registry.updateFingerprint(MODEL_ID, newHash, "Approved retraining", "release:2")
    )
      .to.emit(registry, "FingerprintUpdated")
      .withArgs(
        ethers.keccak256(ethers.toUtf8Bytes(MODEL_ID)),
        MODEL_ID,
        oldHash,
        newHash,
        owner.address,
        (value) => value > 0n,
        "Approved retraining"
      );

    const record = await registry.getRecord(MODEL_ID);
    expect(record.fingerprintHash).to.equal(newHash);
    expect(record.version).to.equal(2n);
    expect(record.metadataURI).to.equal("release:2");
  });

  it("rejects unauthorized baseline updates", async function () {
    const { registry, outsider } = await loadFixture(deployRegistryFixture);
    await registry.registerModel(MODEL_ID, hashOf("old"), "");
    await expect(
      registry
        .connect(outsider)
        .updateFingerprint(MODEL_ID, hashOf("new"), "unauthorized", "")
    ).to.be.revertedWithCustomError(registry, "NotOwner");
  });

  it("rejects baseline updates without a reason or for unknown models", async function () {
    const { registry } = await loadFixture(deployRegistryFixture);
    await registry.registerModel(MODEL_ID, hashOf("old"), "");
    await expect(
      registry.updateFingerprint(MODEL_ID, hashOf("new"), "", "")
    ).to.be.revertedWithCustomError(registry, "EmptyReason");
    await expect(
      registry.updateFingerprint("unknown", hashOf("new"), "reason", "")
    ).to.be.revertedWithCustomError(registry, "ModelNotFound");
  });

  it("records verification events for registrars", async function () {
    const { registry, owner } = await loadFixture(deployRegistryFixture);
    const trusted = hashOf("trusted-fingerprint");
    const candidate = hashOf("candidate-fingerprint");
    await registry.registerModel(MODEL_ID, trusted, "");

    await expect(registry.recordVerification(MODEL_ID, candidate))
      .to.emit(registry, "FingerprintVerified")
      .withArgs(
        ethers.keccak256(ethers.toUtf8Bytes(MODEL_ID)),
        MODEL_ID,
        candidate,
        false,
        owner.address,
        (value) => value > 0n
      );
  });

  it("does not allow outsiders to record verification events", async function () {
    const { registry, outsider } = await loadFixture(deployRegistryFixture);
    await registry.registerModel(MODEL_ID, hashOf("trusted"), "");
    await expect(
      registry.connect(outsider).recordVerification(MODEL_ID, hashOf("candidate"))
    ).to.be.revertedWithCustomError(registry, "NotAuthorized");
  });

  it("transfers ownership and rejects the old owner", async function () {
    const { registry, owner, registrar } = await loadFixture(deployRegistryFixture);
    await expect(registry.transferOwnership(registrar.address))
      .to.emit(registry, "OwnershipTransferred")
      .withArgs(owner.address, registrar.address);
    expect(await registry.owner()).to.equal(registrar.address);
    await expect(
      registry.updateFingerprint(MODEL_ID, hashOf("new"), "reason", "")
    ).to.be.revertedWithCustomError(registry, "NotOwner");
  });
});
