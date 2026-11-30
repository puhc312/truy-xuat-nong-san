// Triển khai contract lên mạng cục bộ + cấp quyền sẵn cho 4 bên và 1 auditor.
// Chạy: npx hardhat run scripts/deploy-local.js --network localhost
const { ethers } = require("hardhat");
async function main() {
  const [admin, farm, factory, truck, port, auditor] = await ethers.getSigners();
  const actors = [farm, factory, truck, port];
  const c = await (await ethers.getContractFactory("Traceability")).deploy();
  await c.waitForDeployment();
  for (let i = 0; i < 4; i++) await (await c.grantRole(actors[i].address, i)).wait();
  await (await c.addAuditor(auditor.address)).wait();
  console.log("Contract deployed:", await c.getAddress());
  console.log("=> Copy dia chi tren, dan vao trang web (o 'Dia chi contract').");
}
main().catch(e => { console.error(e); process.exit(1); });
