const { ethers } = require("hardhat");
const LOT = "LO001";
const DATA = ["Vuon A, Dak Lak, 500kg ca phe","Nha may B, rang xay, 480kg","Xe tai C, Buon Ma Thuot -> Cat Lai","Cang D, nhan 480kg du"];
const NAMES = ["Thu hoach","So che","Van chuyen","Nhan hang"];

async function main() {
  const [admin, farm, factory, truck, port, auditor, outsider] = await ethers.getSigners();
  const actors = [farm, factory, truck, port];
  const c = await (await ethers.getContractFactory("Traceability")).deploy();
  await c.waitForDeployment();
  console.log("Contract:", await c.getAddress());
  for (let i = 0; i < 4; i++) await (await c.grantRole(actors[i].address, i)).wait();
  await (await c.addAuditor(auditor.address)).wait();

  console.log("\n== Canh 1: Hanh trinh binh thuong ==");
  for (let i = 0; i < 4; i++) {
    const r = await (await c.connect(actors[i]).recordMilestone(LOT, i, DATA[i])).wait();
    console.log(`  [${NAMES[i]}] OK, gas = ${r.gasUsed}`);
  }
  const lot = await c.getLot(LOT);

  console.log("\n== Canh 2: Truy xuat nguoc ==");
  [...lot].reverse().forEach(m => console.log(`  [${NAMES[m.stage]}] ${m.data} | ${m.actor}`));

  console.log("\n== Canh 3: Gian lan (sua ban sao ngoai chuoi) ==");
  console.log("  Ban goc :", await c.verifyCopy(LOT, 0, DATA[0]));
  console.log("  Ban sua :", await c.verifyCopy(LOT, 0, "Vuon Z, vung khac, 500kg"), "-> phat hien sua doi");

  console.log("\n== Canh 4: Nguoi ngoai chen vao ==");
  try { await c.connect(outsider).recordMilestone("LO002", 0, "gia mao"); }
  catch (e) { console.log("  BI CHAN:", (e.message.match(/'(.+?)'/) || [])[1] || e.shortMessage); }
}
main().catch(e => { console.error(e); process.exit(1); });
