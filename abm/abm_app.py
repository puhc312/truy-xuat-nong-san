"""
Giao diện Streamlit cho mô hình đa tác tử (ABM) truy xuất nguồn gốc nông sản.

Cách chạy (đặt file này cùng thư mục với traceability_abm.py):
    pip install streamlit mesa pandas
    streamlit run abm_app.py
"""
import pandas as pd
import streamlit as st

from traceability_abm import STAGES, run_once, experiment

st.set_page_config(page_title="ABM truy xuất nguồn gốc", layout="wide")
st.title("Mô hình đa tác tử: truy xuất nguồn gốc nông sản")
st.caption(
    "Chuỗi khối trong mô hình là bản mô phỏng luật của contract, không phải blockchain thật. "
    "Các xác suất do nhóm tự đặt, kết quả minh hoạ logic chứ không chứng minh hiệu quả ngoài thực tế."
)

# ---------------------------------------------------------------- tham số
with st.sidebar:
    st.header("Tham số")
    n_lots = st.slider("Số lô hàng", 5, 100, 30)
    steps = st.slider("Số bước mô phỏng", 10, 100, 30)
    p_lie = st.slider("p_lie: xác suất khai sai khi ghi (mỗi mốc)", 0.0, 1.0, 0.05, 0.01)
    p_tamper = st.slider("p_tamper: xác suất sửa bản sao (mỗi bước)", 0.0, 1.0, 0.10, 0.01)
    p_outsider = st.slider("p_outsider: xác suất người ngoài thử ghi (mỗi bước)", 0.0, 1.0, 0.30, 0.01)
    p_skip = st.slider("p_skip: xác suất cố ghi sai thứ tự", 0.0, 1.0, 0.05, 0.01)
    audit_every = st.slider("Chu kỳ kiểm tra (bước)", 1, 15, 3)
    seed = st.number_input("Hạt giống ngẫu nhiên (seed)", min_value=0, max_value=100000, value=42, step=1)
    run_btn = st.button("Chạy mô phỏng", type="primary")

params = dict(n_lots=n_lots, p_lie=p_lie, p_tamper=p_tamper, p_outsider=p_outsider,
              p_skip=p_skip, audit_every=audit_every)
used_now = (tuple(sorted(params.items())), steps, int(seed))


def simulate():
    res, model = run_once(steps=steps, seed=int(seed), **params)
    st.session_state["res"] = res
    st.session_state["model"] = model
    st.session_state["used"] = used_now


if run_btn or "model" not in st.session_state:
    with st.spinner("Đang chạy mô phỏng..."):
        simulate()

tab1, tab2, tab3 = st.tabs(["Một lần chạy", "Thí nghiệm", "Cách đọc kết quả"])

# ---------------------------------------------------------------- tab 1
with tab1:
    res, m = st.session_state["res"], st.session_state["model"]
    if st.session_state["used"] != used_now:
        st.info("Tham số đã thay đổi. Bấm “Chạy mô phỏng” ở thanh bên để cập nhật kết quả.")
    n_used = len(m.lots)

    delay = res["do_tre_phat_hien"]
    delay_txt = "không có" if pd.isna(delay) else f"{delay:.2f} bước"

    a = st.columns(4)
    a[0].metric("Lô hoàn thành", f"{int(res['lo_hoan_thanh'])}/{n_used}")
    a[1].metric("Bản sao bị sửa", int(res["sua_ban_sao"]))
    a[2].metric("Được phát hiện", int(res["phat_hien"]))
    a[3].metric("Độ trễ phát hiện TB", delay_txt)
    b = st.columns(4)
    b[0].metric("Người ngoài bị chặn", int(res["nguoi_ngoai_bi_chan"]))
    b[1].metric("Người ngoài thành công", int(res["nguoi_ngoai_thanh_cong"]))
    b[2].metric("Ghi sai thứ tự bị chặn", int(res["nhay_khau_bi_chan"]))
    b[3].metric("Khai sai ghi lên chuỗi", int(res["khai_gian_tren_chuoi"]))
    st.caption(
        "Khai sai bị chuỗi phát hiện: 0. Lưu ý: trong mô hình, chỉ số này được gán cố định bằng 0 "
        "(bản sao và bản ghi trên chuỗi cùng chứa dữ liệu sai nên so sánh luôn khớp), "
        "chưa phải số tính ra từ một phép so sánh riêng."
    )

    ts = m.datacollector.get_model_vars_dataframe()
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Lô hoàn thành theo bước")
        st.line_chart(ts[["lo_hoan_thanh"]].rename(columns={"lo_hoan_thanh": "Lô hoàn thành"}))
    with c2:
        st.subheader("Sửa bản sao và phát hiện")
        st.line_chart(ts[["sua_ban_sao", "phat_hien"]].rename(
            columns={"sua_ban_sao": "Bản sao bị sửa", "phat_hien": "Được phát hiện"}))
    st.subheader("Người ngoài bị chặn (cộng dồn)")
    st.line_chart(ts[["nguoi_ngoai_bi_chan"]].rename(columns={"nguoi_ngoai_bi_chan": "Bị chặn"}))

    st.subheader("Xem chi tiết một lô")
    sel = st.selectbox("Chọn lô", [lot.id for lot in m.lots])
    lot = next(l for l in m.lots if l.id == sel)
    chain = m.chain.lots.get(sel, [])
    if not chain:
        st.info("Lô này chưa có mốc nào (chưa đến bước bắt đầu của lô).")
    else:
        rows = []
        for i, mk in enumerate(chain):
            key = (sel, i)
            flags = []
            if lot.truth[i] != mk["data"]:
                flags.append("khai sai, ghi nguyên lên chuỗi (chuỗi không phát hiện)")
            if key in m.tampered:
                if key in m.detected:
                    flags.append(f"bản sao bị sửa, phát hiện ở bước {m.detected[key]}")
                else:
                    flags.append("bản sao bị sửa, chưa phát hiện")
            rows.append({
                "Khâu": STAGES[mk["stage"]],
                "Bên ghi (mô phỏng)": mk["actor"],
                "Dữ liệu trên chuỗi": mk["data"],
                "Bản sao ngoài chuỗi": lot.copy[i],
                "Hash": mk["hash"][:10],
                "Hash mốc trước": "0 (mốc đầu)" if i == 0 else mk["prev"][:10],
                "Trạng thái": "; ".join(flags) if flags else "nguyên vẹn",
            })
        st.dataframe(pd.DataFrame(rows), hide_index=True)

# ---------------------------------------------------------------- tab 2
EXPERIMENTS = {
    "TN1: tăng xác suất sửa bản sao ngoài chuỗi": ("p_tamper", [0.0, 0.1, 0.3, 0.6, 0.9], {}),
    "TN2: tăng xác suất khai sai dữ liệu đầu vào": ("p_lie", [0.0, 0.05, 0.1, 0.2, 0.4], {}),
    "TN3: đổi chu kỳ kiểm tra (p_tamper cố định 0,3)": ("audit_every", [1, 3, 6, 10], {"p_tamper": 0.3}),
}


@st.cache_data(show_spinner=False)
def run_exp(param, values, reps, steps_, base_items):
    return experiment(param, list(values), reps=reps, steps=steps_, **dict(base_items))


with tab2:
    st.write(
        "Mỗi thí nghiệm thay đổi một tham số, giữ nguyên các tham số còn lại ở thanh bên, "
        "chạy lặp nhiều lần với hạt giống khác nhau rồi lấy trung bình."
    )
    name = st.radio("Chọn thí nghiệm", list(EXPERIMENTS))
    reps = st.slider("Số lần chạy lặp cho mỗi mức", 5, 50, 20)
    go = st.button("Chạy thí nghiệm")
    if go:
        param, values, override = EXPERIMENTS[name]
        base = {k: v for k, v in params.items() if k != param}
        base.update(override)
        with st.spinner("Đang chạy thí nghiệm..."):
            df = run_exp(param, tuple(values), reps, steps, tuple(sorted(base.items())))
        st.session_state["exp"] = (name, param, df, reps)

    if "exp" in st.session_state:
        name_r, param, df, reps_r = st.session_state["exp"]
        st.subheader(name_r)
        st.caption(f"Trung bình của {reps_r} lần chạy cho mỗi mức. Số lẻ là bình thường vì đây là trung bình.")
        if param == "p_tamper":
            g = df.groupby(param).agg(
                so_lan_sua=("sua_ban_sao", "mean"), so_lan_phat_hien=("phat_hien", "mean"),
                do_tre_phat_hien=("do_tre_phat_hien", "mean")).round(2)
        elif param == "p_lie":
            g = df.groupby(param).agg(
                khai_sai_ghi_len_chuoi=("khai_gian_tren_chuoi", "mean"),
                chuoi_phat_hien_duoc=("khai_gian_bi_phat_hien", "mean")).round(2)
        else:
            g = df.groupby(param).agg(
                so_lan_sua=("sua_ban_sao", "mean"), so_lan_phat_hien=("phat_hien", "mean"),
                do_tre_phat_hien=("do_tre_phat_hien", "mean")).round(2)
            g["do_tre_ly_thuyet"] = [(n - 1) / 2 for n in g.index]
        st.dataframe(g)
        st.line_chart(g[[c for c in g.columns if c not in ("so_lan_sua",) or param != "audit_every"]])
        if param == "p_lie":
            st.caption("Cột chuỗi_phát_hiện_được bằng 0 vì mô hình gán cố định chỉ số này, xem tab “Cách đọc kết quả”.")
        if param == "audit_every":
            st.caption("Chỉ nên so cột độ trễ giữa các dòng. Số lần sửa lệch nhau chút ít do mỗi dòng dùng hạt giống khác.")
        st.metric("Người ngoài ghi thành công (cả thí nghiệm)", int(df["nguoi_ngoai_thanh_cong"].sum()))

# ---------------------------------------------------------------- tab 3
with tab3:
    st.markdown("""
**Mô hình gồm những gì.** Bốn tác tử ghi mốc (Vườn, Nhà máy, Vận chuyển, Cảng), một tác tử sửa bản sao
ngoài chuỗi, một tác tử người ngoài thử ghi trái phép, và một tác tử kiểm tra (chỉ đọc) đối chiếu định kỳ
bản sao với bản ghi trên chuỗi. Mỗi bước, các tác tử hành động theo quy tắc xác suất ở thanh bên.

**Ý nghĩa các tham số.**
- `p_lie`: xác suất một bên khai sai dữ liệu ngay lúc ghi. Dữ liệu sai vẫn được ghi lên chuỗi như bình thường.
- `p_tamper`: mỗi bước, xác suất kẻ gian sửa một bản sao ngoài chuỗi.
- `p_outsider`: mỗi bước, xác suất người ngoài (địa chỉ không có quyền) thử ghi.
- `p_skip`: xác suất một bên cố ghi sai thứ tự khâu.
- Chu kỳ kiểm tra: cứ N bước, cơ quan kiểm tra đối chiếu một lần. Độ trễ phát hiện trung bình khoảng (N − 1) / 2 bước.

**Điều nên nhớ khi đọc kết quả.**
- Các xác suất do nhóm tự đặt, không lấy từ số liệu thực.
- Bản sao bị sửa luôn bị phát hiện và người ngoài không ghi được: đây là hệ quả của luật trong mô hình.
- Khai sai đầu vào không bị phát hiện: bản sao và bản ghi trên chuỗi cùng chứa dữ liệu sai. Chỉ số
  “khai sai bị phát hiện” trong mô hình được gán cố định bằng 0.
- Một bước mô phỏng chứa cả bốn khâu, nên mô hình chưa có thời gian vận chuyển giữa các khâu.
- Tác tử kiểm tra chỉ duyệt các mục đã bị sửa nên mô hình không đo dương tính giả.
- Gas trong mô hình chỉ là ước tính, số đo thật lấy từ Hardhat.
""")