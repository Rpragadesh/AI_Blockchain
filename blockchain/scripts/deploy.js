const fs = require("fs");
const path = require("path");
const hre = require("hardhat");

async function main() {
  const [deployer] = await hre.ethers.getSigners();
  const network = await hre.ethers.provider.getNetwork();

  console.log(`Deploying ModelFingerprintRegistry`);
  console.log(`Network: ${hre.network.name} (chainId ${network.chainId})`);
  console.log(`Deployer: ${deployer.address}`);

  const factory = await hre.ethers.getContractFactory("ModelFingerprintRegistry");
  const registry = await factory.deploy();
  await registry.waitForDeployment();

  const address = await registry.getAddress();
  const deploymentTransaction = registry.deploymentTransaction();
  const receipt = await deploymentTransaction.wait();

  const artifact = await hre.artifacts.readArtifact("ModelFingerprintRegistry");
  const deployment = {
    schemaVersion: "1.0",
    network: hre.network.name,
    chainId: Number(network.chainId),
    address,
    deployer: deployer.address,
    transactionHash: deploymentTransaction.hash,
    blockNumber: receipt.blockNumber,
    deployedAt: new Date().toISOString(),
    contractName: "ModelFingerprintRegistry",
    abi: artifact.abi,
  };

  const outputDir = path.resolve(__dirname, "..", "deployments");
  fs.mkdirSync(outputDir, { recursive: true });
  const outputFile = path.join(outputDir, "localhost.json");
  fs.writeFileSync(outputFile, JSON.stringify(deployment, null, 2) + "\n", "utf8");

  console.log(`Registry deployed at: ${address}`);
  console.log(`Transaction: ${deploymentTransaction.hash}`);
  console.log(`Deployment metadata written to: ${path.relative(process.cwd(), outputFile)}`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
