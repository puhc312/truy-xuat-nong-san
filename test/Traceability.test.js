const { expect } = require("chai");
const { ethers } = require("hardhat");

const LOT = "LO001";
const DATA = [
  "Vuon A, Dak Lak, 500kg ca phe",
  "Nha may B, rang xay, 480kg",
  "Xe tai C, Buon Ma Thuot -> Cat Lai",
  "Cang D, nhan 480kg du",
];

describe("Traceability - lo LO001", function () {
  let c, admin, farm, factory, truck, port, auditor, outsider, actors;

  beforeEach(async () => {
    [admin, farm, factory, truck, port, auditor, outsider] = await ethers.getSigners();
    c = await (await ethers.getContractFactory("Traceability")).deploy();
    actors = [farm, factory, truck, port];
    for (let i = 0; i < 4; i++) await c.grantRole(actors[i].address, i);
    await c.addAuditor(auditor.address);
  });

  async function fullJourney() {
    for (let i = 0; i < 4; i++) await c.connect(actors[i]).recordMilestone(LOT, i, DATA[i]);
  }

  it("Canh 1: hanh trinh binh thuong - 4 moc, hash noi dung", async () => {
    await fullJourney();
    const lot = await c.getLot(LOT);
    expect(lot.length).to.equal(4);
    for (let i = 1; i < 4; i++) expect(lot[i].prevHash).to.equal(lot[i - 1].hash);
    expect(lot[0].prevHash).to.equal(ethers.ZeroHash);
  });

  it("Canh 2: truy xuat nguoc tu cang ve vuon", async () => {
    await fullJourney();
    const reversed = [...(await c.getLot(LOT))].reverse();
    expect(reversed[0].data).to.equal(DATA[3]);
    expect(reversed[3].data).to.equal(DATA[0]);
    expect(reversed[3].actor).to.equal(farm.address);
  });

  it("Canh 3: gian lan - ban sao ngoai chuoi bi sua se bi phat hien", async () => {
    await fullJourney();
    expect(await c.verifyCopy(LOT, 0, DATA[0])).to.equal(true);
    expect(await c.verifyCopy(LOT, 0, "Vuon Z, vung khac, 500kg")).to.equal(false);
    expect((await c.getLot(LOT))[0].data).to.equal(DATA[0]);
  });

  it("Canh 4: nguoi ngoai chen vao bi chan", async () => {
    await expect(c.connect(outsider).recordMilestone(LOT, 0, "gia mao"))
      .to.be.revertedWith("Sai quyen hoac sai khau");
    expect(await c.milestoneCount(LOT)).to.equal(0);
  });

  it("Thu tu moc: van chuyen ghi truoc khi thu hoach bi chan", async () => {
    await expect(c.connect(truck).recordMilestone(LOT, 2, DATA[2]))
      .to.be.revertedWith("Sai thu tu khau");
  });

  it("Phan quyen: sai khau, auditor chi doc, chi admin cap quyen", async () => {
    await expect(c.connect(farm).recordMilestone(LOT, 1, "x")).to.be.revertedWith("Sai quyen hoac sai khau");
    await expect(c.connect(auditor).recordMilestone(LOT, 0, "x")).to.be.revertedWith("Sai quyen hoac sai khau");
    await expect(c.connect(outsider).grantRole(outsider.address, 0)).to.be.revertedWith("Chi admin");
  });
});
