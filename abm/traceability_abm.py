"""
Mô hình đa tác tử (ABM, Mesa) cho truy xuất nguồn gốc nông sản.
Chuỗi khối được mô phỏng bằng LocalChain (cùng luật với contract Traceability.sol).

Tác tử: Vườn, Nhà máy, Vận chuyển, Cảng (ghi mốc); Kẻ sửa dữ liệu (tamperer);
        Người ngoài (outsider); Cơ quan kiểm tra (auditor, chỉ đọc).
"""
import hashlib, json
import mesa
import pandas as pd

STAGES = ["Thu hoạch", "Sơ chế", "Vận chuyển", "Nhận hàng"]
def sha(s): return hashlib.sha256(s.encode()).hexdigest()
class Revert(Exception): pass

class LocalChain:
    """Bản Python của contract: phân quyền theo khâu, đúng thứ tự, hash nối mốc."""
    def __init__(self):
        self.admin, self.roles, self.lots, self.height, self.gas = "ADMIN", {}, {}, 0, 0
    def grant(self, sender, addr, stage):
        if sender != self.admin: raise Revert("chỉ admin")
        self.roles[addr] = stage
    def record(self, sender, lot, stage, data):
        if self.roles.get(sender) != stage: raise Revert("sai quyền/khâu")
        chain = self.lots.setdefault(lot, [])
        if stage != len(chain): raise Revert("sai thứ tự")
        prev = chain[-1]["hash"] if chain else "0" * 64
        self.height += 1
        chain.append(dict(stage=stage, actor=sender, data=data, prev=prev,
                          hash=sha(prev + data + sender + str(self.height))))
        self.gas += 160000 + 600 * len(data)       # ước tính; số thật đo bằng Hardhat
    def verify_copy(self, lot, idx, copy_data):
        return self.lots[lot][idx]["data"] == copy_data

class Lot:
    def __init__(self, lot_id, start):
        self.id, self.start, self.stage = lot_id, start, 0
        self.copy = []          # bản sao NGOÀI chuỗi (cơ sở dữ liệu thường)
        self.truth = []         # sự thật thực tế (chỉ dùng để đánh giá, chain không biết)

class Handler(mesa.Agent):
    """Một bên trong chuỗi cung ứng, phụ trách đúng một khâu."""
    def __init__(self, model, stage):
        super().__init__(model); self.stage = stage; self.addr = f"BEN{stage}"
    def step(self):
        m = self.model
        for lot in m.lots:
            if lot.stage != self.stage or m.steps_done < lot.start: continue
            # thử nhảy thứ tự: bên ở khâu sau ghi trước
            if self.random.random() < m.p_skip and self.stage < 3:
                try: m.chain.record(f"BEN{self.stage+1}", lot.id, self.stage + 1, "x")
                except Revert: m.skip_blocked += 1
            truth = f"{lot.id}|{STAGES[self.stage]}|{500 - 20*self.stage}kg"
            lie = self.random.random() < m.p_lie
            declared = truth.replace("kg", "kg*") if lie else truth   # khai gian ngay từ đầu
            m.chain.record(self.addr, lot.id, self.stage, declared)
            lot.copy.append(declared); lot.truth.append(truth)
            lot.stage += 1
            if lie: m.lies_on_chain += 1

class Tamperer(mesa.Agent):
    """Sửa bản sao ngoài chuỗi sau khi sự việc đã xảy ra."""
    def step(self):
        m = self.model
        if self.random.random() >= m.p_tamper: return
        cands = [(l, i) for l in m.lots for i in range(len(l.copy)) if (l.id, i) not in m.tampered]
        if not cands: return
        lot, i = self.random.choice(cands)
        lot.copy[i] = lot.copy[i] + "#sua"
        m.tampered[(lot.id, i)] = m.steps_done

class Outsider(mesa.Agent):
    def step(self):
        m = self.model
        if self.random.random() >= m.p_outsider: return
        lot = self.random.choice(m.lots)
        try:
            m.chain.record("HACKER", lot.id, lot.stage if lot.stage < 4 else 0, "gia mao")
            m.outsider_success += 1
        except Revert: m.outsider_blocked += 1

class Auditor(mesa.Agent):
    """Chỉ đọc: định kỳ so bản sao ngoài chuỗi với bản ghi trên chuỗi."""
    def step(self, force=False):
        m = self.model
        if not force and m.steps_done % m.audit_every: return
        for lot in m.lots:
            for i, c in enumerate(lot.copy):
                key = (lot.id, i)
                if key in m.tampered and key not in m.detected and not m.chain.verify_copy(lot.id, i, c):
                    m.detected[key] = m.steps_done

class TraceModel(mesa.Model):
    def __init__(self, n_lots=30, p_lie=0.05, p_tamper=0.1, p_outsider=0.3,
                 p_skip=0.05, audit_every=3, seed=None):
        super().__init__(rng=seed)
        self.p_lie, self.p_tamper, self.p_outsider, self.p_skip = p_lie, p_tamper, p_outsider, p_skip
        self.audit_every, self.steps_done = audit_every, 0
        self.chain = LocalChain()
        for s in range(4): self.chain.grant("ADMIN", f"BEN{s}", s)
        self.lots = [Lot(f"LO{j+1:03d}", self.random.randint(0, 10)) for j in range(n_lots)]
        self.tampered, self.detected = {}, {}
        self.lies_on_chain = self.outsider_blocked = self.outsider_success = self.skip_blocked = 0
        self.handlers = [Handler(self, s) for s in range(4)]
        self.tamperer, self.outsider, self.auditor = Tamperer(self), Outsider(self), Auditor(self)
        self.datacollector = mesa.DataCollector(model_reporters={
            "lo_hoan_thanh": lambda m: sum(l.stage == 4 for l in m.lots),
            "sua_ban_sao": lambda m: len(m.tampered),
            "phat_hien": lambda m: len(m.detected),
            "nguoi_ngoai_bi_chan": lambda m: m.outsider_blocked,
            "nguoi_ngoai_thanh_cong": lambda m: m.outsider_success,
            "nhay_khau_bi_chan": lambda m: m.skip_blocked,
            "khai_gian_tren_chuoi": lambda m: m.lies_on_chain,
            "khai_gian_bi_phat_hien": lambda m: 0,   # chain chỉ so khớp với chính dữ liệu đã khai
            "tong_gas": lambda m: m.chain.gas})
    def step(self):
        for h in self.handlers: h.step()
        self.tamperer.step(); self.outsider.step(); self.auditor.step()
        self.steps_done += 1
        self.datacollector.collect(self)

def run_once(steps=30, **kw):
    m = TraceModel(**kw)
    for _ in range(steps): m.step()
    m.auditor.step(force=True)          # lượt kiểm tra cuối để không bỏ sót ca sát cuối mô phỏng
    m.datacollector.collect(m)
    lat = [m.detected[k] - m.tampered[k] for k in m.detected]
    out = m.datacollector.get_model_vars_dataframe().iloc[-1].to_dict()
    out["do_tre_phat_hien"] = sum(lat) / len(lat) if lat else float("nan")
    return out, m

def experiment(param, values, reps=20, **base):
    rows = []
    for v in values:
        for r in range(reps):
            kw = dict(base); kw[param] = v
            res, _ = run_once(seed=1000 * r + int(v * 100), **kw)
            res[param] = v; res["lan_chay"] = r; rows.append(res)
    return pd.DataFrame(rows)

if __name__ == "__main__":
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # --- Kịch bản cơ sở: 1 lần chạy, 30 lô, 30 bước ---
    res, m = run_once(seed=42)
    print("== KỊCH BẢN CƠ SỞ (30 lô, 30 bước, seed=42) ==")
    for k, v in res.items(): print(f"  {k:26s}: {v}")
    ts = m.datacollector.get_model_vars_dataframe()
    ts.to_csv("abm_baseline_timeseries.csv", index_label="buoc")

    # --- Thí nghiệm 1: tăng xác suất sửa bản sao ---
    e1 = experiment("p_tamper", [0.0, 0.1, 0.3, 0.6, 0.9])
    g1 = e1.groupby("p_tamper").agg(sua=("sua_ban_sao", "mean"), phat_hien=("phat_hien", "mean"),
                                     tre=("do_tre_phat_hien", "mean")).round(2)
    print("\n== THÍ NGHIỆM 1: xác suất sửa bản sao ngoài chuỗi ==\n", g1)
    # --- Thí nghiệm 2: tăng xác suất khai gian đầu vào ---
    e2 = experiment("p_lie", [0.0, 0.05, 0.1, 0.2, 0.4])
    g2 = e2.groupby("p_lie").agg(khai_gian=("khai_gian_tren_chuoi", "mean"),
                                  bi_phat_hien=("khai_gian_bi_phat_hien", "mean")).round(2)
    print("\n== THÍ NGHIỆM 2: xác suất khai gian dữ liệu đầu vào ==\n", g2)
    # --- Thí nghiệm 3: chu kỳ kiểm tra ---
    e3 = experiment("audit_every", [1, 3, 6, 10], p_tamper=0.3)
    e3 = e3.rename(columns={"audit_every": "audit_every"})
    g3 = e3.groupby("audit_every").agg(phat_hien=("phat_hien", "mean"), sua=("sua_ban_sao", "mean"),
                                        tre=("do_tre_phat_hien", "mean")).round(2)
    print("\n== THÍ NGHIỆM 3: chu kỳ kiểm tra của cơ quan kiểm tra ==\n", g3)
    print("\nNgười ngoài thành công (toàn bộ các lần chạy):",
          int(pd.concat([e1, e2, e3])["nguoi_ngoai_thanh_cong"].sum()))
    pd.concat([e1.assign(tn="1"), e2.assign(tn="2"), e3.assign(tn="3")]).to_csv("abm_experiments.csv", index=False)

    # --- Biểu đồ ---
    fig, ax = plt.subplots(2, 2, figsize=(11, 8))
    ts[["lo_hoan_thanh"]].plot(ax=ax[0, 0], legend=False); ax[0, 0].set_title("Lô hoàn thành theo thời gian"); ax[0, 0].set_xlabel("bước")
    ts[["sua_ban_sao", "phat_hien"]].plot(ax=ax[0, 1]); ax[0, 1].set_title("Sửa bản sao và số lần bị phát hiện"); ax[0, 1].set_xlabel("bước")
    ax[1, 0].plot(g1.index, g1["sua"], "o-", label="bản sao bị sửa"); ax[1, 0].plot(g1.index, g1["phat_hien"], "s--", label="bị phát hiện")
    ax[1, 0].set_title("TN1: phát hiện sửa đổi"); ax[1, 0].set_xlabel("p_tamper"); ax[1, 0].legend()
    ax[1, 1].plot(g2.index, g2["khai_gian"], "o-", label="khai gian ghi lên chuỗi"); ax[1, 1].plot(g2.index, g2["bi_phat_hien"], "s--", label="chuỗi phát hiện được")
    ax[1, 1].set_title("TN2: khai gian đầu vào"); ax[1, 1].set_xlabel("p_lie"); ax[1, 1].legend()
    plt.tight_layout(); plt.savefig("abm_results.png", dpi=150)
    print("\nĐã lưu: abm_results.png, abm_experiments.csv, abm_baseline_timeseries.csv")
