// Triển khai contract lên Sepolia và chạy 4 cảnh với 4 ví riêng cho 4 bên.
// Chạy: npx hardhat run scripts/sepolia-demo.js --network sepolia
// Cần: file .env (SEPOLIA_RPC_URL, PRIVATE_KEY) và ví deployer có >= 0.05 Sepolia ETH.
const { ethers } = require("hardhat");

const LOT = "LO001";
const DATA = ["Vuon A, Dak Lak, 500kg ca phe", "Nha may B, rang xay, 480kg",
              "Xe tai C, Buon Ma Thuot -> Cat Lai", "Cang D, nhan 480kg du"];
const NAMES = ["Thu hoach", "So che", "Van chuyen", "Nhan hang"];
const WHO = ["Vuon A", "Nha may B", "Van chuyen C", "Cang D"];
const SCAN = "https://sepolia.etherscan.io";
const FUND = process.env.FUND_ETH || "0.004";   // ETH cấp cho mỗi bên để trả gas

async function main() {
  const provider = ethers.provider;
  const [deployer] = await ethers.getSigners();
  const bal = await provider.getBalance(deployer.address);
  console.log("Deployer:", deployer.address, "| so du:", ethers.formatEther(bal), "ETH");
  const need = ethers.parseEther(FUND) * 4n + ethers.parseEther("0.015");
  if (bal < need) throw new Error(`Khong du ETH. Can it nhat ${ethers.formatEther(need)} ETH Sepolia (lay tu faucet).`);

  // 1. Triển khai
  const c = await (await ethers.getContractFactory("Traceability")).deploy();
  await c.waitForDeployment();
  const addr = await c.getAddress();
  console.log("\n== Trien khai ==");
  console.log("Contract:", addr, "\n  ", `${SCAN}/address/${addr}`);
  console.log("Tx deploy:", `${SCAN}/tx/${c.deploymentTransaction().hash}`);

  // 2. Tạo 4 ví cho 4 bên + 1 người ngoài, cấp ETH trả gas, admin cấp quyền
  const actors = [0, 1, 2, 3].map(() => ethers.Wallet.createRandom().connect(provider));
  const outsider = ethers.Wallet.createRandom().connect(provider);
  console.log("\n== Cap quyen ==");
  for (let i = 0; i < 4; i++) {
    await (await deployer.sendTransaction({ to: actors[i].address, value: ethers.parseEther(FUND) })).wait();
    const tx = await c.grantRole(actors[i].address, i); await tx.wait();
    console.log(`  ${WHO[i]}: ${actors[i].address}  (${SCAN}/tx/${tx.hash})`);
  }

  // Canh 1
  console.log("\n== Canh 1: Hanh trinh binh thuong ==");
  for (let i = 0; i < 4; i++) {
    const tx = await c.connect(actors[i]).recordMilestone(LOT, i, DATA[i]);
    const r = await tx.wait();
    console.log(`  [${NAMES[i]}] OK, gas = ${r.gasUsed}  ${SCAN}/tx/${tx.hash}`);
  }

  // Canh 2
  console.log("\n== Canh 2: Truy xuat nguoc ==");
  const lot = await c.getLot(LOT);
  [...lot].reverse().forEach(m => console.log(`  [${NAMES[Number(m.stage)]}] ${m.data} | ${m.actor}`));

  // Canh 3
  console.log("\n== Canh 3: Gian lan (sua ban sao ngoai chuoi) ==");
  console.log("  Ban goc :", await c.verifyCopy(LOT, 0, DATA[0]));
  console.log("  Ban sua :", await c.verifyCopy(LOT, 0, "Vuon Z, vung khac, 500kg"), "-> phat hien sua doi");

  // Canh 4: dùng staticCall để lấy lý do bị chặn mà không tốn gas
  console.log("\n== Canh 4: Nguoi ngoai chen vao ==");
  try { await c.connect(outsider).recordMilestone.staticCall("LO002", 0, "gia mao"); console.log("  LOI: nguoi ngoai ghi duoc"); }
  catch (e) { console.log("  BI CHAN:", e.reason || e.shortMessage); }

  console.log("\nXong. Chup man hinh terminal va trang Etherscan cua contract:", `${SCAN}/address/${addr}`);
}
main().catch(e => { console.error(e); process.exit(1); });
