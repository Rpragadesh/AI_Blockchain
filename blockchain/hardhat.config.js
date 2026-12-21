require("@nomicfoundation/hardhat-toolbox");

/**
 * Hardhat configuration for the local demonstration chain.
 *
 * The localhost network expects `npx hardhat node` to be running. No private
 * key is required by Hardhat for the local network because its accounts are
 * unlocked development accounts. Python writes use a key supplied via .env.
 */
module.exports = {
  solidity: {
    version: "0.8.24",
    settings: {
      optimizer: {
        enabled: true,
        runs: 200,
      },
    },
  },
  networks: {
    hardhat: {
      chainId: 31337,
    },
    localhost: {
      url: process.env.RPC_URL || "http://127.0.0.1:8545",
      chainId: 31337,
      timeout: 60000,
    },
  },
  paths: {
    sources: "./contracts",
    tests: "./test",
    cache: "./cache",
    artifacts: "./artifacts",
  },
  mocha: {
    timeout: 60000,
  },
};
