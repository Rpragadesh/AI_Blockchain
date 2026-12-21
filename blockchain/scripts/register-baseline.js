/**
 * Register the local trusted baseline fingerprint using a Hardhat development
 * account. This is an alternative to the dashboard registration button and
 * avoids placing a private key in .env for the demonstration.
 *
 * Run after: npx hardhat node (in another terminal)
 *            npx hardhat run scripts/deploy.js --network localhost
 *            python scripts/bootstrap.py (in the project root)
 */
const fs = require("fs");
const path = require("path");
const hre = require("hardhat");

async function main() {
  const projectRoot = path.resolve(__dirname, "..", "..");
  const fingerprintFile = path.join(
    projectRoot,
    "data",
    "fingerprints",
    "baseline_fingerprint.json"
  );
  const metadataFile = path.join(
    projectRoot,
    "data",
    "models",
    "baseline",
    "baseline_metadata.json"
  );
  const deploymentFile = path.join(
    projectRoot,
    "blockchain",
    "deployments",
    "localhost.json"
  );

  for (const required of [fingerprintFile, metadataFile, deploymentFile]) {
    if (!fs.existsSync(required)) {
      throw new Error(`Required file not found: ${required}. Run bootstrap/deploy first.`);
    }
  }

  const fingerprint = JSON.parse(fs.readFileSync(fingerprintFile, "utf8"));
  const metadata = JSON.parse(fs.readFileSync(metadataFile, "utf8"));
  const deployment = JSON.parse(fs.readFileSync(deploymentFile, "utf8"));
  const hash = String(fingerprint.fingerprint_hash || "").toLowerCase();

  if (!/^(0x)?[0-9a-f]{64}$/.test(hash)) {
    throw new Error("Baseline fingerprint file does not contain a valid SHA-256 hash");
  }
  const bytes32Hash = hash.startsWith("0x") ? hash : `0x${hash}`;
  const modelId = metadata.model_id || fingerprint.model_id;
  const metadataURI = `reference:${fingerprint.canonical_document.reference.dataset_id}`;

  const [signer] = await hre.ethers.getSigners();
  const registry = await hre.ethers.getContractAt(
    "ModelFingerprintRegistry",
    deployment.address,
    signer
  );

  const registered = await registry.isRegistered(modelId);
  if (registered) {
    const existing = await registry.getFingerprint(modelId);
    if (existing.toLowerCase() === bytes32Hash) {
      console.log(`Already registered with the same fingerprint: ${modelId}`);
      console.log(`Registry: ${deployment.address}`);
      console.log(`Hash: ${bytes32Hash}`);
      return;
    }
    throw new Error(
      "A different fingerprint is already registered. Use the owner-only update flow; " +
        "this script will not overwrite trusted records."
    );
  }

  console.log(`Registering baseline for model: ${modelId}`);
  console.log(`Trusted fingerprint: ${bytes32Hash}`);
  const transaction = await registry.registerModel(modelId, bytes32Hash, metadataURI);
  const receipt = await transaction.wait();

  console.log(`Registered in transaction: ${receipt.hash}`);
  console.log(`Block: ${receipt.blockNumber}`);
  console.log(`Registry: ${deployment.address}`);
  console.log(`Registrant: ${signer.address}`);
}

main().catch((error) => {
  console.error(error.message || error);
  process.exitCode = 1;
});
