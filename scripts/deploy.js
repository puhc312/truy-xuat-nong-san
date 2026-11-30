// Triển khai lên Sepolia (tuỳ chọn): npx hardhat run scripts/deploy.js --network sepolia
const { ethers } = require("hardhat");
async function main() {
  const [deployer] = await ethers.getSigners();
  console.log("Deployer:", deployer.address);
  const c = await (await ethers.getContractFactory("Traceability")).deploy();
  await c.waitForDeployment();
  console.log("Contract:", await c.getAddress());
  console.log("Tx deploy:", c.deploymentTransaction().hash);
}
main().catch(e => { console.error(e); process.exit(1); });
