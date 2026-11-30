try { require("dotenv").config(); } catch (e) { /* dotenv chỉ cần khi deploy Sepolia */ }
require("@nomicfoundation/hardhat-toolbox");

const networks = { localhost: { url: "http://127.0.0.1:8545" } };
if (process.env.SEPOLIA_RPC_URL && process.env.PRIVATE_KEY) {
  networks.sepolia = { url: process.env.SEPOLIA_RPC_URL, accounts: [process.env.PRIVATE_KEY] };
}

module.exports = {
  solidity: { version: "0.8.24", settings: { optimizer: { enabled: true, runs: 200 } } },
  networks,
  gasReporter: { enabled: true }
};
