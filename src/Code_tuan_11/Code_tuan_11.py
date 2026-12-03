#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HỌC PHẦN: PHƯƠNG PHÁP THỐNG KÊ DỮ LIỆU Y SINH — ĐẠI HỌC BÁCH KHOA HÀ NỘI
ĐỀ TÀI: Ảnh hưởng của kỹ thuật cân bằng dữ liệu đến hiệu suất mô hình hồi quy logistic nhị phân
        trong dự đoán suy giảm thính lực trên dữ liệu Khảo sát Sức khỏe và Dinh dưỡng Quốc gia Hoa Kỳ 2015–2016
NHÓM THỰC HIỆN: Nhóm 2
GIẢNG VIÊN HƯỚNG DẪN: Tiến sĩ Trần Anh Vũ – Thạc sĩ Hoàng Quang Huy

TỆP MÃ NGUỒN: Code_tuan_11.py
MÔ TẢ: Mã nguồn Báo cáo tiến độ tuần 11 — tái lấy mẫu phân tầng và phân tích độ nhạy (cổng số 6):
       1. Tái lấy mẫu phân tầng 1.200 vòng lặp trên tập kiểm tra (đúng 71 ca bệnh + 785 ca không bệnh
          mỗi vòng), hạt giống cố định 20261016; xuất toàn bộ 1.200 vòng ra bảng tính.
       2. Mười bảy hiệu số cặp TIỀN ĐỊNH giữa các nhánh cân bằng và Mô hình 1 trên cùng mẫu lặp:
          ba hiệu số AUROC, ba hiệu số AUPRC, năm hiệu số độ chính xác cân bằng tại điểm vận hành
          tương ứng, ba hiệu số Brier thô và ba hiệu số lợi ích ròng tại ngưỡng 0,15.
       3. Khoảng tin cậy phân vị 95%, giá trị p hai phía và hiệu chỉnh Holm cho đa so sánh.
       4. Kiểm chứng đại số: sau phép trừ độ dịch +2,3960, phân loại và điểm Brier trở về Mô hình 1.
       5. Nhánh độ nhạy: trường hợp đầy đủ 4.259 ca; ngưỡng bệnh 20/25/30 dB HL; điền khuyết
          trung vị so với trung bình.
       6. Phân tích có trọng số khảo sát (WTMEC2YR) kèm sai số chuẩn theo cụm PSU/tầng — khắc phục
          hạn chế "chưa dùng thiết kế khảo sát" của các tuần trước.
"""

import os
import json
import argparse
import hashlib
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from scipy.spatial import cKDTree
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, confusion_matrix


SEED = 20261016
N_BOOT = 1200
FEATS = ["Z_Age", "Male", "Z_BMI"]
PRIOR_TRAIN = 286.0 / 3426.0
SHIFT = float(np.log(0.5 / 0.5) - np.log(PRIOR_TRAIN / (1.0 - PRIOR_TRAIN)))


def compute_sha256(fp):
    h = hashlib.sha256()
    with open(fp, "rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest()


def smote(X_min, n_syn, k=5, seed=SEED, preserve_binary=None):
    rng = np.random.default_rng(seed)
    tree = cKDTree(X_min)
    _, nn_all = tree.query(X_min, k=k + 1)
    nn = nn_all[:, 1:]
    base = rng.integers(0, len(X_min), size=n_syn)
    choice = rng.integers(0, k, size=n_syn)
    chosen = nn[base, choice]
    u = rng.uniform(0.0, 1.0, size=(n_syn, 1))
    Xs = X_min[base] + u * (X_min[chosen] - X_min[base])
    if preserve_binary is not None:
        Xs[:, preserve_binary] = (np.mean(X_min[nn[base], preserve_binary], axis=1) >= 0.5).astype(float)
    return Xs


def balance_to_one_to_one(X, y, seed=SEED, preserve_binary=None):
    Xm, XM = X[y == 1], X[y == 0]
    n_syn = len(XM) - len(Xm)
    if n_syn <= 0:
        return X, y
    Xs = smote(Xm, n_syn, seed=seed, preserve_binary=preserve_binary)
    return np.vstack([X, Xs]), np.concatenate([y, np.ones(len(Xs), int)])


def fit_predict(X_tr, y_tr, X_te, w=None):
    m = LogisticRegression(C=1.0, solver="lbfgs", max_iter=10000, tol=1e-10)
    m.fit(X_tr, y_tr, sample_weight=w)
    return m.predict_proba(X_te)[:, 1], m


def probit(p):
    q = np.clip(p, 1e-12, 1 - 1e-12)
    return np.log(q / (1 - q))


def expit(z):
    return 1.0 / (1.0 + np.exp(-z))


def ba_at(y, p, thr):
    pred = (p >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    se = tp / (tp + fn) if (tp + fn) else 0.0
    sp = tn / (tn + fp) if (tn + fp) else 0.0
    return (se + sp) / 2.0, se, sp


def nb_at(y, p, thr):
    pred = (p >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    n = len(y)
    return tp / n - (fp / n) * (thr / (1 - thr))


def main():
    parser = argparse.ArgumentParser(description="Tái lấy mẫu phân tầng 1.200 vòng — tuần 11")
    parser.add_argument("--data_dir", type=str, default="du_lieu")
    parser.add_argument("--output", type=str, default="ket_qua_tuan_11")
    parser.add_argument("--n_boot", type=int, default=N_BOOT)
    args = parser.parse_args()

    base = os.path.dirname(os.path.abspath(__file__))
    data_dir = args.data_dir if os.path.isabs(args.data_dir) else os.path.join(base, args.data_dir)
    out_dir = args.output if os.path.isabs(args.output) else os.path.join(base, args.output)
    os.makedirs(out_dir, exist_ok=True)

    print("=" * 94)
    print("  BÁO CÁO TIẾN ĐỘ TUẦN 11 — TÁI LẤY MẪU PHÂN TẦNG VÀ PHÂN TÍCH ĐỘ NHẠY (CỔNG SỐ 6)")
    print("=" * 94)

    # ------------------------------------------------------------------
    # BƯỚC 1: NẠP DỰ BÁO ĐÃ KHÓA SỔ TỪ TUẦN 10
    # ------------------------------------------------------------------
    print("\n--- BƯỚC 1: KIỂM TOÁN DỰ BÁO ĐÃ KHÓA SỔ TUẦN 10 ---")
    f_pred = os.path.join(data_dir, "du_doan_856_ca_tuan10.csv")
    f_tr = os.path.join(data_dir, "train_chuan_hoa_goc_tuan8.csv")
    f_te = os.path.join(data_dir, "test_chuan_hoa_dong_bang_tuan8.csv")
    f_cc_tr = os.path.join(data_dir, "train_truong_hop_day_du_tuan8.csv")
    f_cc_te = os.path.join(data_dir, "test_truong_hop_day_du_tuan8.csv")
    hs10 = json.load(open(os.path.join(data_dir, "Ho_so_kiem_dinh_Tuan10.json"), encoding="utf-8"))

    pred = pd.read_csv(f_pred)
    train = pd.read_csv(f_tr)
    test = pd.read_csv(f_te)
    y = pred.Y.to_numpy(int)
    P = {k: pred[f"p_{k}"].to_numpy(float) for k in ("M1", "M2A", "M2B", "M3")}
    Pc = {k: pred[f"p_{k}_hieu_chinh"].to_numpy(float) for k in ("M2A", "M2B", "M3")}

    assert len(pred) == 856 and int(y.sum()) == 71
    sha = {"du_doan_856_ca": compute_sha256(f_pred), "tap_kiem_tra": compute_sha256(f_te)}
    for k, v in sha.items():
        print(f"  + {k:20s} SHA-256 = {v[:16]}…")
    print(f"  + Đã nạp 856 dự báo của bốn mô hình; hạt giống tái lấy mẫu = {SEED}; số vòng = {args.n_boot:,d}")

    bayes = float(hs10["nguong"]["bayes"])
    youden = float(hs10["nguong"]["youden"])
    print(f"  + Ngưỡng Bayes = {bayes:.5f}; ngưỡng Youden = {youden:.5f}; độ dịch tiên nghiệm = +{SHIFT:.4f}")

    # ------------------------------------------------------------------
    # BƯỚC 2: TÁI LẤY MẪU PHÂN TẦNG
    # ------------------------------------------------------------------
    print(f"\n--- BƯỚC 2: TÁI LẤY MẪU PHÂN TẦNG {args.n_boot:,d} VÒNG LẶP ---")
    rng = np.random.default_rng(SEED)
    idx_pos = np.where(y == 1)[0]
    idx_neg = np.where(y == 0)[0]

    cols = (["auc_M1", "auc_M2A", "auc_M2B", "auc_M3"] +
            ["auprc_M1", "auprc_M2A", "auprc_M2B", "auprc_M3"] +
            ["ba_C1_M1", "ba_C2_M2A", "ba_C3_M2B", "ba_C4_M3", "ba_C5_M1_Bayes", "ba_C6_M1_Youden"] +
            ["brier_M1", "brier_M2A", "brier_M2B", "brier_M3"] +
            ["brier_M2A_hc", "brier_M2B_hc", "brier_M3_hc"] +
            ["nb15_M1", "nb15_M2A", "nb15_M2B", "nb15_M3"])
    boot = {c: np.empty(args.n_boot) for c in cols}

    for b in range(args.n_boot):
        take = np.concatenate([rng.choice(idx_pos, size=len(idx_pos), replace=True),
                               rng.choice(idx_neg, size=len(idx_neg), replace=True)])
        yb = y[take]
        pb = {k: v[take] for k, v in P.items()}
        pbc = {k: v[take] for k, v in Pc.items()}
        for k in ("M1", "M2A", "M2B", "M3"):
            boot[f"auc_{k}"][b] = roc_auc_score(yb, pb[k])
            boot[f"auprc_{k}"][b] = average_precision_score(yb, pb[k])
            boot[f"brier_{k}"][b] = brier_score_loss(yb, pb[k])
        for k in ("M2A", "M2B", "M3"):
            boot[f"brier_{k}_hc"][b] = brier_score_loss(yb, pbc[k])
        boot["ba_C1_M1"][b] = ba_at(yb, pb["M1"], 0.50)[0]
        boot["ba_C2_M2A"][b] = ba_at(yb, pb["M2A"], 0.50)[0]
        boot["ba_C3_M2B"][b] = ba_at(yb, pb["M2B"], 0.50)[0]
        boot["ba_C4_M3"][b] = ba_at(yb, pb["M3"], 0.50)[0]
        boot["ba_C5_M1_Bayes"][b] = ba_at(yb, pb["M1"], bayes)[0]
        boot["ba_C6_M1_Youden"][b] = ba_at(yb, pb["M1"], youden)[0]
        boot["nb15_M1"][b] = nb_at(yb, pb["M1"], 0.15)
        boot["nb15_M2A"][b] = nb_at(yb, pb["M2A"], 0.15)
        boot["nb15_M2B"][b] = nb_at(yb, pb["M2B"], 0.15)
        boot["nb15_M3"][b] = nb_at(yb, pb["M3"], 0.15)
        if (b + 1) % 300 == 0:
            print(f"    … đã hoàn tất {b + 1:,d}/{args.n_boot:,d} vòng")

    df_boot = pd.DataFrame(boot)
    df_boot.insert(0, "Vong_lap", np.arange(1, args.n_boot + 1))
    print(f"  + Đã tạo {args.n_boot:,d} mẫu lặp phân tầng, mỗi mẫu đúng 71 ca bệnh và 785 ca không bệnh.")

    # ------------------------------------------------------------------
    # BƯỚC 3: MƯỜI BẢY HIỆU SỐ CẶP TIỀN ĐỊNH + HOLM
    # ------------------------------------------------------------------
    print("\n--- BƯỚC 3: MƯỜI BẢY HIỆU SỐ CẶP TIỀN ĐỊNH VÀ HIỆU CHỈNH HOLM ---")
    so_sanh = [
        ("A1", "Hiệu số AUROC", "M2A", "M1", lambda d: d["auc_M2A"] - d["auc_M1"], "auc"),
        ("A2", "Hiệu số AUROC", "M2B", "M1", lambda d: d["auc_M2B"] - d["auc_M1"], "auc"),
        ("A3", "Hiệu số AUROC", "M3", "M1", lambda d: d["auc_M3"] - d["auc_M1"], "auc"),
        ("B1", "Hiệu số AUPRC", "M2A", "M1", lambda d: d["auprc_M2A"] - d["auprc_M1"], "auprc"),
        ("B2", "Hiệu số AUPRC", "M2B", "M1", lambda d: d["auprc_M2B"] - d["auprc_M1"], "auprc"),
        ("B3", "Hiệu số AUPRC", "M3", "M1", lambda d: d["auprc_M3"] - d["auprc_M1"], "auprc"),
        # Họ C: so sánh TẠI ĐIỂM VẬN HÀNH TƯƠNG ỨNG (cùng quy mô cảnh báo), không so sánh
        # nhánh cân bằng tại 0,50 với M1 tại 0,50 — đó là so sánh "bù nhìn" vì M1@0,50 không
        # gắn nhãn dương cho bất kỳ ca nào (độ nhạy 0,00%).
        ("C1", "Hiệu số độ chính xác cân bằng tại điểm tương ứng (M2A@0,50 − M1@Bayes)", "M2A", "M1_Bayes",
         lambda d: d["ba_C2_M2A"] - d["ba_C5_M1_Bayes"], "ba"),
        ("C2", "Hiệu số độ chính xác cân bằng tại điểm tương ứng (M2B@0,50 − M1@Bayes)", "M2B", "M1_Bayes",
         lambda d: d["ba_C3_M2B"] - d["ba_C5_M1_Bayes"], "ba"),
        ("C3", "Hiệu số độ chính xác cân bằng tại điểm tương ứng (M3@0,50 − M1@Bayes)", "M3", "M1_Bayes",
         lambda d: d["ba_C4_M3"] - d["ba_C5_M1_Bayes"], "ba"),
        ("C4", "Hiệu số độ chính xác cân bằng tại điểm tương ứng (M2A@0,50 − M1@Youden)", "M2A", "M1_Youden",
         lambda d: d["ba_C2_M2A"] - d["ba_C6_M1_Youden"], "ba"),
        ("C5", "Hiệu số độ chính xác cân bằng giữa hai ngưỡng nội bộ (M1@Youden − M1@Bayes)", "M1_Youden", "M1_Bayes",
         lambda d: d["ba_C6_M1_Youden"] - d["ba_C5_M1_Bayes"], "ba"),
        ("D1", "Hiệu số Brier thô", "M2A", "M1", lambda d: d["brier_M2A"] - d["brier_M1"], "brier"),
        ("D2", "Hiệu số Brier thô", "M2B", "M1", lambda d: d["brier_M2B"] - d["brier_M1"], "brier"),
        ("D3", "Hiệu số Brier thô", "M3", "M1", lambda d: d["brier_M3"] - d["brier_M1"], "brier"),
        ("E1", "Hiệu số lợi ích ròng @0,15", "M2A", "M1", lambda d: d["nb15_M2A"] - d["nb15_M1"], "nb"),
        ("E2", "Hiệu số lợi ích ròng @0,15", "M2B", "M1", lambda d: d["nb15_M2B"] - d["nb15_M1"], "nb"),
        ("E3", "Hiệu số lợi ích ròng @0,15", "M3", "M1", lambda d: d["nb15_M3"] - d["nb15_M1"], "nb"),
    ]
    assert len(so_sanh) == 17, "Phải đúng 17 phép so sánh cặp tiền định!"

    med = {c: float(np.median(df_boot[c])) for c in cols}
    rows = []
    for ma_ss, ten, a, b_, f, ho in so_sanh:
        d = f(df_boot)
        lo, hi = np.percentile(d, [2.5, 97.5])
        p_lo = float(np.mean(d <= 0))
        p_hi = float(np.mean(d >= 0))
        pv = min(1.0, 2 * min(p_lo, p_hi))
        rows.append({"Ma_so_sanh": ma_ss, "Noi_dung": ten, "Nhanh_A": a, "Nhanh_B": b_,
                     "Diem_trung_vi": round(float(np.median(d)), 5),
                     "Trung_binh": round(float(np.mean(d)), 5),
                     "CI95_thap": round(float(lo), 5), "CI95_cao": round(float(hi), 5),
                     "p_value_hai_phia": round(pv, 5),
                     "Chua_hieu_chinh_Holm": "Có" if pv < 0.05 else "Không",
                     "CI_chua_0": "Có" if (lo <= 0 <= hi) else "Không"})
    df_ss = pd.DataFrame(rows)

    # Hiệu chỉnh Holm
    order = np.argsort(df_ss["p_value_hai_phia"].to_numpy())
    m_test = len(df_ss)
    holm = np.empty(m_test)
    prev = 0.0
    for rank, i in enumerate(order):
        val = min(1.0, (m_test - rank) * df_ss.loc[i, "p_value_hai_phia"])
        prev = max(prev, val)
        holm[i] = prev
    df_ss["p_value_Holm"] = np.round(holm, 5)
    df_ss["Y_nghia_sau_Holm"] = np.where(df_ss["p_value_Holm"] < 0.05, "Có", "Không")
    print(df_ss[["Ma_so_sanh", "Noi_dung", "Diem_trung_vi", "CI95_thap", "CI95_cao",
                 "p_value_hai_phia", "p_value_Holm"]].to_string(index=False))
    print(f"  + Số hiệu số có khoảng tin cậy chứa 0: {int((df_ss['CI_chua_0'] == 'Có').sum())}/17")
    print(f"  + Số hiệu số còn ý nghĩa sau hiệu chỉnh Holm: {int((df_ss['Y_nghia_sau_Holm'] == 'Có').sum())}/17")

    # Bảng bổ trợ: so sánh LỆCH NGƯỠNG (bù nhìn) — chỉ dùng để giảng giải cạm bẫy, không dùng kết luận
    rows_bu = []
    for ma_ss, ten, f_ in [("S1", "M2A@0,50 − M1@0,50", lambda d: d["ba_C2_M2A"] - d["ba_C1_M1"]),
                           ("S2", "M2B@0,50 − M1@0,50", lambda d: d["ba_C3_M2B"] - d["ba_C1_M1"]),
                           ("S3", "M3@0,50 − M1@0,50", lambda d: d["ba_C4_M3"] - d["ba_C1_M1"]),
                           ("S4", "M1@Bayes − M1@0,50", lambda d: d["ba_C5_M1_Bayes"] - d["ba_C1_M1"])]:
        d = f_(df_boot)
        lo, hi = np.percentile(d, [2.5, 97.5])
        rows_bu.append({"Ma": ma_ss, "So_sanh_lech_nguong": ten,
                        "Diem_trung_vi": round(float(np.median(d)), 5),
                        "CI95_thap": round(float(lo), 5), "CI95_cao": round(float(hi), 5),
                        "Canh_bao": "KHÔNG dùng để kết luận: M1@0,50 có độ nhạy 0,00% nên hiệu số bị thổi phồng"})
    df_bu = pd.DataFrame(rows_bu)
    print("\n  Bảng bổ trợ — so sánh lệch ngưỡng (cạm bẫy 'bù nhìn'):")
    print(df_bu.to_string(index=False))

    # Khoảng tin cậy cho từng chỉ số đơn
    chi_so = [("AUROC M1", "auc_M1"), ("AUROC M2A", "auc_M2A"), ("AUROC M2B", "auc_M2B"), ("AUROC M3", "auc_M3"),
              ("AUPRC M1", "auprc_M1"), ("AUPRC M2A", "auprc_M2A"),
              ("Brier M1", "brier_M1"), ("Brier M2A", "brier_M2A"), ("Brier M2B", "brier_M2B"),
              ("Brier M3", "brier_M3"), ("Brier M2A sau hiệu chỉnh", "brier_M2A_hc"),
              ("Brier M2B sau hiệu chỉnh", "brier_M2B_hc"), ("Brier M3 sau hiệu chỉnh", "brier_M3_hc"),
              ("BA M1@0,50", "ba_C1_M1"), ("BA M1@Bayes", "ba_C5_M1_Bayes"),
              ("BA M2A@0,50", "ba_C2_M2A"), ("Lợi ích ròng M1@0,15", "nb15_M1")]
    rows_ci = []
    for ten, c in chi_so:
        lo, hi = np.percentile(df_boot[c], [2.5, 97.5])
        diem = {"auc_M1": roc_auc_score(y, P["M1"]), "auc_M2A": roc_auc_score(y, P["M2A"]),
                "auc_M2B": roc_auc_score(y, P["M2B"]), "auc_M3": roc_auc_score(y, P["M3"]),
                "auprc_M1": average_precision_score(y, P["M1"]), "auprc_M2A": average_precision_score(y, P["M2A"]),
                "brier_M1": brier_score_loss(y, P["M1"]), "brier_M2A": brier_score_loss(y, P["M2A"]),
                "brier_M2B": brier_score_loss(y, P["M2B"]), "brier_M3": brier_score_loss(y, P["M3"]),
                "brier_M2A_hc": brier_score_loss(y, Pc["M2A"]), "brier_M2B_hc": brier_score_loss(y, Pc["M2B"]),
                "brier_M3_hc": brier_score_loss(y, Pc["M3"]),
                "ba_C1_M1": ba_at(y, P["M1"], 0.50)[0], "ba_C5_M1_Bayes": ba_at(y, P["M1"], bayes)[0],
                "ba_C2_M2A": ba_at(y, P["M2A"], 0.50)[0],
                "nb15_M1": nb_at(y, P["M1"], 0.15)}[c]
        rows_ci.append({"Chi_so": ten, "Gia_tri_tren_856_ca": round(float(diem), 5),
                        "Trung_vi_1200_vong": round(med[c], 5),
                        "CI95_percentile_thap": round(float(lo), 5),
                        "CI95_percentile_cao": round(float(hi), 5),
                        "Do_rong_CI": round(float(hi - lo), 5)})
    df_ci = pd.DataFrame(rows_ci)
    print("\n  Khoảng tin cậy phân vị 95% (1.200 vòng):")
    print(df_ci.to_string(index=False))

    # ------------------------------------------------------------------
    # BƯỚC 4: KIỂM CHỨNG ĐẠI SỐ PHÉP TRỪ ĐỘ DỊCH
    # ------------------------------------------------------------------
    print("\n--- BƯỚC 4: KIỂM CHỨNG ĐẠI SỐ PHÉP TRỪ ĐỘ DỊCH +2,3960 ---")
    kiem_chung = []
    for k in ("M2A", "M2B", "M3"):
        nhan_tho = (P[k] >= 0.50).astype(int)
        nhan_hc = (Pc[k] >= bayes).astype(int)
        khop = int((nhan_tho == nhan_hc).sum())
        kiem_chung.append({"Mo_hinh": k, "So_ca_khop_nhan": khop, "Tong_ca": len(y),
                           "Ty_le_khop_phan_tram": round(khop / len(y) * 100, 2),
                           "Brier_tho": round(brier_score_loss(y, P[k]), 4),
                           "Brier_sau_hieu_chinh": round(brier_score_loss(y, Pc[k]), 4),
                           "Chenh_lech_Brier": round(brier_score_loss(y, Pc[k]) - brier_score_loss(y, P[k]), 4)})
    df_kc = pd.DataFrame(kiem_chung)
    print(df_kc.to_string(index=False))
    print("  + Nhãn quyết định của mô hình cân bằng tại ngưỡng 0,50 và sau khi trừ độ dịch (ngưỡng Bayes) trùng khớp;")
    print("    đây là hệ quả đại số của phép cộng hằng số trên thang lô-gít, không phải bằng chứng thực nghiệm độc lập.")

    rows_hc = []
    for k in ("M2A", "M2B", "M3"):
        d = df_boot[f"brier_{k}_hc"] - df_boot["brier_M1"]
        lo, hi = np.percentile(d, [2.5, 97.5])
        pv = min(1.0, 2 * min(np.mean(d <= 0), np.mean(d >= 0)))
        rows_hc.append({"So_sanh": f"Brier sau hiệu chỉnh {k} − Brier M1",
                        "Diem_trung_vi": round(float(np.median(d)), 6),
                        "CI95_thap": round(float(lo), 6), "CI95_cao": round(float(hi), 6),
                        "p_value": round(float(pv), 4)})
    df_hc = pd.DataFrame(rows_hc)
    print(df_hc.to_string(index=False))

    # ------------------------------------------------------------------
    # BƯỚC 5: NHÁNH ĐỘ NHẠY
    # ------------------------------------------------------------------
    print("\n--- BƯỚC 5A: NHÁNH TRƯỜNG HỢP ĐẦY ĐỦ 4.259 CA ---")
    cc_tr = pd.read_csv(f_cc_tr)
    cc_te = pd.read_csv(f_cc_te)
    assert len(cc_tr) == 3407 and len(cc_te) == 852
    Xc_tr, yc_tr = cc_tr[FEATS].to_numpy(float), cc_tr.Y.to_numpy(int)
    Xc_te, yc_te = cc_te[FEATS].to_numpy(float), cc_te.Y.to_numpy(int)
    w0c = len(yc_tr) / (2.0 * int((yc_tr == 0).sum()))
    w1c = len(yc_tr) / (2.0 * int((yc_tr == 1).sum()))
    prior_cc = float(yc_tr.mean())

    rows_cc = []
    for ten, can_bang, pres in [("M1 — đối chứng gốc", None, None),
                                ("M2A — nội suy liên tục", "cont", None),
                                ("M2B — bảo toàn giới tính", "cat", 1),
                                ("M3 — trọng số lớp", "weight", None)]:
        if can_bang in ("cont", "cat"):
            Xa, ya = balance_to_one_to_one(Xc_tr, yc_tr, seed=SEED, preserve_binary=pres)
            p, m = fit_predict(Xa, ya, Xc_te)
        elif can_bang == "weight":
            wv = np.where(yc_tr == 1, w1c, w0c)
            p, m = fit_predict(Xc_tr, yc_tr, Xc_te, w=wv)
        else:
            p, m = fit_predict(Xc_tr, yc_tr, Xc_te)
        thr = 0.50 if can_bang else prior_cc
        ba, se_, sp_ = ba_at(yc_te, p, thr)
        rows_cc.append({"Mo_hinh": ten, "N_huan_luyen": len(yc_tr), "N_kiem_tra": len(yc_te),
                        "Nguong_ap_dung": round(thr, 5),
                        "AUROC": round(float(roc_auc_score(yc_te, p)), 4),
                        "Do_nhay": round(se_, 4), "Do_dac_hieu": round(sp_, 4), "Can_bang": round(ba, 4),
                        "Brier": round(float(brier_score_loss(yc_te, p)), 4),
                        "OR_Tuoi_moi_10_nam": round(float(np.exp(m.coef_[0][0] * 10 / 14.1262)), 3),
                        "OR_Nam": round(float(np.exp(m.coef_[0][1])), 3),
                        "OR_BMI_moi_5_dv": round(float(np.exp(m.coef_[0][2] * 5 / 7.2807)), 3)})
    df_cc = pd.DataFrame(rows_cc)
    print(df_cc.to_string(index=False))

    print("\n--- BƯỚC 5B: ĐỘ NHẠY THEO NGƯỠNG BỆNH 20 / 25 / 30 dB HL ---")
    rows_thr = []
    for nguong_db in (20, 25, 30):
        y_tr_n = (train.PTA4_Better.to_numpy(float) > nguong_db).astype(int)
        y_te_n = (test.PTA4_Better.to_numpy(float) > nguong_db).astype(int)
        Xtr_n = train[FEATS].to_numpy(float)
        Xte_n = test[FEATS].to_numpy(float)
        p1, m1_ = fit_predict(Xtr_n, y_tr_n, Xte_n)
        Xa, ya = balance_to_one_to_one(Xtr_n, y_tr_n, seed=SEED)
        p2, m2_ = fit_predict(Xa, ya, Xte_n)
        prior_n = float(y_tr_n.mean())
        ba1, se1, sp1 = ba_at(y_te_n, p1, prior_n)
        ba2, se2, sp2 = ba_at(y_te_n, p2, 0.50)
        rows_thr.append({"Nguong_benh_dB_HL": nguong_db,
                         "So_benh_huan_luyen": int(y_tr_n.sum()), "Ty_le_huan_luyen": round(prior_n, 4),
                         "So_benh_kiem_tra": int(y_te_n.sum()), "Ty_le_kiem_tra": round(float(y_te_n.mean()), 4),
                         "AUROC_M1": round(float(roc_auc_score(y_te_n, p1)), 4),
                         "AUROC_M2A": round(float(roc_auc_score(y_te_n, p2)), 4),
                         "Se_M1_Bayes": round(se1, 4), "Sp_M1_Bayes": round(sp1, 4), "BA_M1": round(ba1, 4),
                         "Se_M2A_050": round(se2, 4), "Sp_M2A_050": round(sp2, 4), "BA_M2A": round(ba2, 4),
                         "OR_Tuoi_moi_10_nam": round(float(np.exp(m1_.coef_[0][0] * 10 / 14.1262)), 3)})
    df_thr = pd.DataFrame(rows_thr)
    print(df_thr.to_string(index=False))

    print("\n--- BƯỚC 5C: ĐỘ NHẠY CỦA PHƯƠNG ÁN ĐIỀN KHUYẾT (TRUNG VỊ SO VỚI TRUNG BÌNH) ---")
    bmi_mean_tr = float(train.BMXBMI_Imputed[train.Co_khuyet_chi_so_khoi_co_the == 0].mean())
    bmi_median_tr = float(train.BMXBMI_Imputed[train.Co_khuyet_chi_so_khoi_co_the == 0].median())
    age_mean, age_sd = float(train.RIDAGEYR.mean()), float(train.RIDAGEYR.std(ddof=0))
    rows_imp = []
    for ten, fill in [("Trung vị (nhánh chính)", bmi_median_tr), ("Trung bình (nhánh độ nhạy)", bmi_mean_tr)]:
        bmi_tr = train.BMXBMI.copy().fillna(fill)
        bmi_te = test.BMXBMI.copy().fillna(fill)
        z_tr = (bmi_tr - bmi_tr.mean()) / bmi_tr.std(ddof=0)
        z_te = (bmi_te - bmi_tr.mean()) / bmi_tr.std(ddof=0)
        Xtr_i = np.column_stack([(train.RIDAGEYR - age_mean) / age_sd, train.Male.to_numpy(float), z_tr])
        Xte_i = np.column_stack([(test.RIDAGEYR - age_mean) / age_sd, test.Male.to_numpy(float), z_te])
        p_i, m_i = fit_predict(Xtr_i, train.Y.to_numpy(int), Xte_i)
        ba, se_, sp_ = ba_at(y, p_i, bayes)
        rows_imp.append({"Phuong_an": ten, "Gia_tri_dien": round(fill, 4),
                         "So_ca_dien_huan_luyen": int(train.Co_khuyet_chi_so_khoi_co_the.sum()),
                         "So_ca_dien_kiem_tra": int(test.Co_khuyet_chi_so_khoi_co_the.sum()),
                         "AUROC": round(float(roc_auc_score(y, p_i)), 4),
                         "Do_nhay": round(se_, 4), "Do_dac_hieu": round(sp_, 4), "Can_bang": round(ba, 4),
                         "Brier": round(float(brier_score_loss(y, p_i)), 4),
                         "OR_Tuoi_moi_10_nam": round(float(np.exp(m_i.coef_[0][0] * 10 / 14.1262)), 3)})
    df_imp = pd.DataFrame(rows_imp)
    print(df_imp.to_string(index=False))

    # ------------------------------------------------------------------
    # BƯỚC 6: PHÂN TÍCH CÓ TRỌNG SỐ KHẢO SÁT
    # ------------------------------------------------------------------
    print("\n--- BƯỚC 6: PHÂN TÍCH CÓ TRỌNG SỐ KHẢO SÁT (WTMEC2YR) ---")
    rows_svy = []
    demo_path = os.path.join(base, "..", "..", "data", "raw", "DEMO_I.XPT")
    co_psu = os.path.exists(demo_path)
    if co_psu:
        demo = pd.read_sas(demo_path, format="xport")
        demo = demo[["SEQN", "SDMVPSU", "SDMVSTRA"]].copy()
        train_s = train.merge(demo, on="SEQN", how="left")
        co_psu = train_s.SDMVPSU.notna().all()
    if co_psu:
        w = train_s.WTMEC2YR.to_numpy(float)
        w = w / w.mean()
        Xg = sm.add_constant(train_s[FEATS].to_numpy(float), has_constant="add")
        yg = train_s.Y.to_numpy(int)
        groups = (train_s.SDMVSTRA.to_numpy(int) * 100 + train_s.SDMVPSU.to_numpy(int))
        res = sm.GLM(yg, Xg, family=sm.families.Binomial(), freq_weights=w).fit(
            cov_type="cluster", cov_kwds={"groups": groups})
        wprev = float(np.average(yg, weights=w))
        rows_svy.append({"Dai_luong": "Tỷ lệ bệnh có trọng số (tập huấn luyện)", "Gia_tri": round(wprev, 6),
                         "Ghi_chu": f"Không trọng số = {yg.mean():.6f}"})
        for i, f in enumerate(FEATS):
            beta, se = float(res.params[i + 1]), float(res.bse[i + 1])
            rows_svy.append({"Dai_luong": f"β({f}) có trọng số, SE theo cụm PSU",
                             "Gia_tri": round(beta, 4),
                             "Ghi_chu": f"SE = {se:.4f}; OR = {np.exp(beta):.3f} "
                                        f"[{np.exp(beta - 1.959964 * se):.3f}; {np.exp(beta + 1.959964 * se):.3f}]"})
        thiet_ke = {"so_tang": int(train_s.SDMVSTRA.nunique()), "so_psu": int(groups.max()),
                    "so_ca": int(len(train_s))}
        print(f"  + Thiết kế khảo sát: {thiet_ke['so_tang']} tầng, {train_s.groupby('SDMVSTRA').SDMVPSU.nunique().sum()} PSU, "
              f"{thiet_ke['so_ca']:,d} ca; tỷ lệ bệnh có trọng số = {wprev*100:.2f}% (không trọng số {yg.mean()*100:.2f}%)")
        for r in rows_svy[1:]:
            print(f"  + {r['Dai_luong']}: β = {r['Gia_tri']}; {r['Ghi_chu']}")
    else:
        print("  ! Không nạp được SDMVPSU/SDMVSTRA từ DEMO_I.XPT — bỏ qua nhánh trọng số khảo sát.")
    df_svy = pd.DataFrame(rows_svy)

    # ------------------------------------------------------------------
    # XUẤT KẾT QUẢ
    # ------------------------------------------------------------------
    print("\n--- XUẤT TỆP KẾT QUẢ ---")
    df_ss.to_csv(os.path.join(out_dir, "Bang_1_Muoi_bay_hieu_so_cap_va_Holm_Tuan11.csv"), index=False, encoding="utf-8-sig")
    df_ci.to_csv(os.path.join(out_dir, "Bang_2_Khoang_tin_cay_1200_vong_Tuan11.csv"), index=False, encoding="utf-8-sig")
    df_kc.to_csv(os.path.join(out_dir, "Bang_3_Kiem_chung_dai_so_phep_tru_do_dich_Tuan11.csv"), index=False, encoding="utf-8-sig")
    df_hc.to_csv(os.path.join(out_dir, "Bang_4_Brier_sau_hieu_chinh_Tuan11.csv"), index=False, encoding="utf-8-sig")
    df_cc.to_csv(os.path.join(out_dir, "Bang_5_Nhanh_truong_hop_day_du_Tuan11.csv"), index=False, encoding="utf-8-sig")
    df_thr.to_csv(os.path.join(out_dir, "Bang_6_Do_nhay_nguong_benh_Tuan11.csv"), index=False, encoding="utf-8-sig")
    df_imp.to_csv(os.path.join(out_dir, "Bang_7_Do_nhay_dien_khuyet_Tuan11.csv"), index=False, encoding="utf-8-sig")
    df_svy.to_csv(os.path.join(out_dir, "Bang_8_Phan_tich_trong_so_khao_sat_Tuan11.csv"), index=False, encoding="utf-8-sig")
    df_bu.to_csv(os.path.join(out_dir, "Bang_9_Canh_bao_so_sanh_lech_nguong_Tuan11.csv"), index=False, encoding="utf-8-sig")

    df_boot.to_csv(os.path.join(out_dir, "tai_lay_mau_1200_vong_tuan11.csv"), index=False, encoding="utf-8-sig")
    df_boot.to_excel(os.path.join(out_dir, "tai_lay_mau_1200_vong_tuan11.xlsx"), index=False)

    with pd.ExcelWriter(os.path.join(out_dir, "Tong_hop_bang_bieu_Tuan11.xlsx"), engine="openpyxl") as writer:
        df_ss.to_excel(writer, sheet_name="1_17_hieu_so_va_Holm", index=False)
        df_ci.to_excel(writer, sheet_name="2_Khoang_tin_cay", index=False)
        df_kc.to_excel(writer, sheet_name="3_Kiem_chung_dai_so", index=False)
        df_hc.to_excel(writer, sheet_name="4_Brier_sau_hieu_chinh", index=False)
        df_cc.to_excel(writer, sheet_name="5_Truong_hop_day_du", index=False)
        df_thr.to_excel(writer, sheet_name="6_Nguong_benh", index=False)
        df_imp.to_excel(writer, sheet_name="7_Dien_khuyet", index=False)
        df_svy.to_excel(writer, sheet_name="8_Trong_so_khao_sat", index=False)

    audit = {
        "tuan_bao_cao": "Báo cáo tiến độ tuần 11 (tái lấy mẫu 1.200 vòng — cổng số 6)",
        "hat_giong": SEED, "so_vong_lap": args.n_boot,
        "sha256": sha,
        "nguong": {"bayes": bayes, "youden": youden, "do_dich": round(SHIFT, 6)},
        "so_phep_so_sanh": len(df_ss),
        "so_CI_chua_0": int((df_ss["CI_chua_0"] == "Có").sum()),
        "so_y_nghia_sau_Holm": int((df_ss["Y_nghia_sau_Holm"] == "Có").sum()),
        "hi_u_so_cap": df_ss.to_dict(orient="records"),
        "khoang_tin_cay": df_ci.to_dict(orient="records"),
        "kiem_chung_dai_so": df_kc.to_dict(orient="records"),
        "brier_sau_hieu_chinh": df_hc.to_dict(orient="records"),
        "truong_hop_day_du": df_cc.to_dict(orient="records"),
        "nguong_benh": df_thr.to_dict(orient="records"),
        "dien_khuyet": df_imp.to_dict(orient="records"),
        "trong_so_khao_sat": df_svy.to_dict(orient="records"),
        "canh_bao_so_sanh_lech_nguong": df_bu.to_dict(orient="records"),
        "so_sanh_cap_definition": [{"ma": r["Ma_so_sanh"], "noi_dung": r["Noi_dung"]} for r in df_ss.to_dict(orient="records")],
    }
    with open(os.path.join(out_dir, "Ho_so_kiem_dinh_Tuan11.json"), "w", encoding="utf-8") as jf:
        json.dump(audit, jf, ensure_ascii=False, indent=2)

    print(f"\n  + Đã xuất 8 bảng, bảng 1.200 vòng lặp (.csv/.xlsx), sổ tổng hợp và hồ sơ JSON tại:\n    {out_dir}")
    print("\n" + "=" * 94)
    print("  HOÀN TẤT TÁI LẤY MẪU VÀ PHÂN TÍCH ĐỘ NHẠY — NGHIỆM THU CỔNG KIỂM TRA SỐ 6!")
    print("=" * 94)


if __name__ == "__main__":
    main()
