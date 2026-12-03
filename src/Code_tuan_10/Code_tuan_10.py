#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HỌC PHẦN: PHƯƠNG PHÁP THỐNG KÊ DỮ LIỆU Y SINH — ĐẠI HỌC BÁCH KHOA HÀ NỘI
ĐỀ TÀI: Ảnh hưởng của kỹ thuật cân bằng dữ liệu đến hiệu suất mô hình hồi quy logistic nhị phân
        trong dự đoán suy giảm thính lực trên dữ liệu Khảo sát Sức khỏe và Dinh dưỡng Quốc gia Hoa Kỳ 2015–2016
NHÓM THỰC HIỆN: Nhóm 2
GIẢNG VIÊN HƯỚNG DẪN: Tiến sĩ Trần Anh Vũ – Thạc sĩ Hoàng Quang Huy

TỆP MÃ NGUỒN: Code_tuan_10.py
MÔ TẢ: Mã nguồn Báo cáo tiến độ tuần 10 — mở khóa tập kiểm tra độc lập 856 ca (cổng kiểm tra số 5):
       1. Kiểm toán mã băm và đối chiếu hệ số với hồ sơ khóa sổ tuần 9 (không tinh chỉnh lại mô hình).
       2. Sáu cấu hình quyết định: bốn ngưỡng mặc định 0,50, ngưỡng Bayes nội bộ 0,08348,
          ngưỡng Youden nội bộ 0,09168; ma trận nhầm lẫn và khoảng tin cậy Wilson 95%.
       3. Phân biệt không phụ thuộc ngưỡng: AUROC, AUPRC, kiểm định cặp DeLong (Sun–Xu).
       4. Hiệu chuẩn xác suất: xác suất trung bình, hệ số chặn và độ dốc hiệu chuẩn, điểm Brier,
          kiểm định Hosmer–Lemeshow 10 nhóm, bảng thập phân vị, hiệu chỉnh tiên nghiệm +2,3960.
       5. Quét ngưỡng quyết định và phân tích lợi ích ròng (decision curve analysis).
       6. Hiệu suất theo phân nhóm giới tính và nhóm tuổi.
"""

import os
import json
import argparse
import hashlib
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, confusion_matrix


SEED = 20261016
FEATS = ["Z_Age", "Male", "Z_BMI"]
PRIOR_TRAIN = 286.0 / 3426.0
SHIFT = float(np.log(0.5 / 0.5) - np.log(PRIOR_TRAIN / (1.0 - PRIOR_TRAIN)))  # +2,395986


def compute_sha256(filepath):
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def fit_model(df, w=None):
    m = LogisticRegression(C=1.0, solver="lbfgs", max_iter=10000, tol=1e-10)
    m.fit(df[FEATS].to_numpy(float), df["Y"].to_numpy(int), sample_weight=w)
    return m


def wilson_ci(k, n, z=1.959964):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def delong_placements(y, p):
    """Đặt giá trị thứ hạng V10, V01 cho từng quan sát (thuật toán Sun & Xu, 2014)."""
    y = np.asarray(y, int)
    p = np.asarray(p, float)
    pos = np.where(y == 1)[0]
    neg = np.where(y == 0)[0]
    m, n = len(pos), len(neg)
    tx = np.empty(m)
    ty = np.empty(n)
    for i, ip in enumerate(pos):
        tx[i] = np.mean((p[ip] > p[neg]) + 0.5 * (p[ip] == p[neg]))
    for j, jn in enumerate(neg):
        ty[j] = np.mean((p[pos] > p[jn]) + 0.5 * (p[pos] == p[jn]))
    auc = float(np.mean(tx))
    # V10_i và V01_j là giá trị đặt thô; phép chia (m-1), (n-1) chỉ thực hiện MỘT LẦN
    # khi lấy phương sai mẫu bên trong delong_se / delong_test.
    return auc, tx - auc, auc - ty


def delong_test(y, p1, p2):
    """Kiểm định cặp DeLong cho hai AUROC trên cùng mẫu."""
    a1, v10_1, v01_1 = delong_placements(y, p1)
    a2, v10_2, v01_2 = delong_placements(y, p2)
    m, n = v10_1.size, v01_1.size
    s10 = np.cov(np.vstack([v10_1, v10_2]))
    s01 = np.cov(np.vstack([v01_1, v01_2]))
    var = (s10[0, 0] + s10[1, 1] - 2 * s10[0, 1]) / m + (s01[0, 0] + s01[1, 1] - 2 * s01[0, 1]) / n
    se = float(np.sqrt(max(var, 0.0)))
    diff = a1 - a2
    z = diff / se if se > 0 else 0.0
    p = float(2 * stats.norm.sf(abs(z))) if se > 0 else 1.0
    return dict(auc1=a1, auc2=a2, diff=float(diff), se=se, z=float(z), p=p,
                ci_low=float(diff - 1.959964 * se), ci_high=float(diff + 1.959964 * se))


def hosmer_lemeshow(y, p, g=10):
    df = pd.DataFrame({"y": y, "p": p})
    df["nhom"] = pd.qcut(df["p"].rank(method="first"), g, labels=False)
    obs = df.groupby("nhom")["y"].sum()
    exp = df.groupby("nhom")["p"].sum()
    n_g = df.groupby("nhom").size()
    stat = float((((obs - exp) ** 2) / (exp * (1 - exp / n_g))).sum())
    pval = float(stats.chi2.sf(stat, g - 2))
    return stat, pval


def calib_slope_intercept(y, p):
    eps = 1e-12
    logit = np.log(np.clip(p, eps, 1 - eps) / (1 - np.clip(p, eps, 1 - eps)))
    res = sm.GLM(y, sm.add_constant(logit), family=sm.families.Binomial()).fit()
    return float(res.params[0]), float(res.params[1])


def metrics(y, p, thr):
    pred = (p >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    se = tp / (tp + fn) if (tp + fn) else 0.0
    sp = tn / (tn + fp) if (tn + fp) else 0.0
    ppv = tp / (tp + fp) if (tp + fp) else 0.0
    npv = tn / (tn + fn) if (tn + fn) else 0.0
    return dict(tp=int(tp), fn=int(fn), fp=int(fp), tn=int(tn),
                se=float(se), sp=float(sp), ba=float((se + sp) / 2),
                ppv=float(ppv), npv=float(npv),
                acc=float((tp + tn) / len(y)),
                lr_pos=float(se / (1 - sp)) if sp < 1 else np.inf,
                lr_neg=float((1 - se) / sp) if sp > 0 else np.inf)


def net_benefit(y, p, thr):
    m = metrics(y, p, thr)
    n = len(y)
    return float(m["tp"] / n - (m["fp"] / n) * (thr / (1 - thr)))


def main():
    parser = argparse.ArgumentParser(description="Đánh giá độc lập tập kiểm tra 856 ca — tuần 10")
    parser.add_argument("--data_dir", type=str, default="du_lieu")
    parser.add_argument("--output", type=str, default="ket_qua_tuan_10")
    args = parser.parse_args()

    base = os.path.dirname(os.path.abspath(__file__))
    data_dir = args.data_dir if os.path.isabs(args.data_dir) else os.path.join(base, args.data_dir)
    out_dir = args.output if os.path.isabs(args.output) else os.path.join(base, args.output)
    os.makedirs(out_dir, exist_ok=True)

    print("=" * 92)
    print("  BÁO CÁO TIẾN ĐỘ TUẦN 10 — ĐÁNH GIÁ ĐỘC LẬP 856 CA (CỔNG KIỂM TRA SỐ 5)")
    print("=" * 92)

    # ------------------------------------------------------------------
    # BƯỚC 1: KIỂM TOÁN VÀ TÁI LẬP HỆ SỐ TUẦN 9
    # ------------------------------------------------------------------
    print("\n--- BƯỚC 1: KIỂM TOÁN ĐẦU VÀO VÀ ĐỐI CHIẾU HỆ SỐ KHÓA SỔ TUẦN 9 ---")
    f_tr = os.path.join(data_dir, "train_chuan_hoa_goc_tuan8.csv")
    f_te = os.path.join(data_dir, "test_chuan_hoa_dong_bang_tuan8.csv")
    f_2a = os.path.join(data_dir, "train_can_bang_tong_hop_tuan8.csv")
    f_2b = os.path.join(data_dir, "train_can_bang_bao_toan_gioi_tinh_tuan8.csv")
    f_hs9 = os.path.join(data_dir, "Ho_so_kiem_dinh_Tuan9.json")

    train = pd.read_csv(f_tr)
    test = pd.read_csv(f_te)
    bal_cont = pd.read_csv(f_2a)
    bal_cat = pd.read_csv(f_2b)
    hs9 = json.load(open(f_hs9, encoding="utf-8"))

    assert len(test) == 856 and int(test.Y.sum()) == 71
    sha_test = compute_sha256(f_te)
    print(f"  + Tập kiểm tra: {len(test)} ca (785 không bệnh / 71 có bệnh), SHA-256 = {sha_test[:16]}…")

    w1 = len(train) / (2.0 * int((train.Y == 1).sum()))
    w0 = len(train) / (2.0 * int((train.Y == 0).sum()))
    sw = np.where(train.Y.to_numpy(int) == 1, w1, w0)

    models = {
        "M1": (fit_model(train), "Mô hình 1 — Đối chứng gốc"),
        "M2A": (fit_model(bal_cont), "Mô hình 2 — Nhánh một (nội suy liên tục)"),
        "M2B": (fit_model(bal_cat), "Mô hình 2 — Nhánh hai (bảo toàn giới tính)"),
        "M3": (fit_model(train, sw), "Mô hình 3 — Trọng số lớp"),
    }
    for ma, (m, _) in models.items():
        ref = hs9["he_so_mo_hinh"][ma]
        d = max(abs(m.intercept_[0] - ref["intercept_penalized"]) for _ in [0])
        dd = max(abs(c - ref["coef_penalized"][f]) for f, c in zip(FEATS, m.coef_[0]))
        print(f"  + {ma:4s}: chênh lệch hệ số so với hồ sơ tuần 9 = {max(d, dd):.2e}")
        assert max(d, dd) < 1e-6, "Hệ số không tái lập được so với hồ sơ tuần 9!"

    y = test.Y.to_numpy(int)
    preds = {ma: m.predict_proba(test[FEATS].to_numpy(float))[:, 1] for ma, (m, _) in models.items()}
    pi_test = float(y.mean())

    # Ngưỡng nội bộ kế thừa tuần 9
    youden_thr = float(hs9["nguong_noi_bo"]["youden"])
    bayes_thr = float(PRIOR_TRAIN)
    print(f"  + Ngưỡng Bayes nội bộ = {bayes_thr:.5f}; ngưỡng Youden nội bộ = {youden_thr:.5f} (kế thừa tuần 9)")
    print(f"  + Xác suất trung bình M1 = {preds['M1'].mean():.4f} (tỷ lệ bệnh thật {pi_test:.4f}); "
          f"cực đại M1 = {preds['M1'].max():.4f}")

    # ------------------------------------------------------------------
    # BƯỚC 2: SÁU CẤU HÌNH PHÂN LOẠI VÀ KHOẢNG WILSON
    # ------------------------------------------------------------------
    print("\n--- BƯỚC 2: SÁU CẤU HÌNH PHÂN LOẠI TRÊN 856 CA ---")
    cau_hinh = [
        ("C1", "M1", "Mô hình 1 — ngưỡng mặc định", 0.50),
        ("C2", "M2A", "Mô hình 2 nhánh một — ngưỡng mặc định", 0.50),
        ("C3", "M2B", "Mô hình 2 nhánh hai — ngưỡng mặc định", 0.50),
        ("C4", "M3", "Mô hình 3 trọng số lớp — ngưỡng mặc định", 0.50),
        ("C5", "M1", "Mô hình 1 — dịch ngưỡng Bayes nội bộ", bayes_thr),
        ("C6", "M1", "Mô hình 1 — ngưỡng Youden nội bộ", youden_thr),
    ]
    rows = []
    for ma_ch, ma_mh, ten, thr in cau_hinh:
        met = metrics(y, preds[ma_mh], thr)
        se_lo, se_hi = wilson_ci(met["tp"], met["tp"] + met["fn"])
        sp_lo, sp_hi = wilson_ci(met["tn"], met["tn"] + met["fp"])
        rows.append({
            "Ma_cau_hinh": ma_ch, "Mo_hinh": ma_mh, "Ten_cau_hinh": ten, "Nguong": round(thr, 5),
            "TP": met["tp"], "FN": met["fn"], "FP": met["fp"], "TN": met["tn"],
            "Do_nhay": round(met["se"], 4), "Se_CI_thap": round(se_lo, 4), "Se_CI_cao": round(se_hi, 4),
            "Do_dac_hieu": round(met["sp"], 4), "Sp_CI_thap": round(sp_lo, 4), "Sp_CI_cao": round(sp_hi, 4),
            "Can_bang": round(met["ba"], 4), "Tien_doan_duong": round(met["ppv"], 4),
            "Tien_doan_am": round(met["npv"], 4), "Do_chinh_xac": round(met["acc"], 4),
            "Ty_so_kha_di_duong": round(met["lr_pos"], 3), "Ty_so_kha_di_am": round(met["lr_neg"], 4),
            "So_ca_canh_bao": met["tp"] + met["fp"],
        })
        print(f"  + {ma_ch} {ten:46s} @ {thr:.5f}: TP {met['tp']:3d} FN {met['fn']:2d} FP {met['fp']:3d} TN {met['tn']:3d} | "
              f"Se {met['se']*100:6.2f}% Sp {met['sp']*100:6.2f}% BA {met['ba']*100:6.2f}%")
    df_cau_hinh = pd.DataFrame(rows)

    # ------------------------------------------------------------------
    # BƯỚC 3: PHÂN BIỆT KHÔNG PHỤ THUỘC NGƯỠNG VÀ DELONG
    # ------------------------------------------------------------------
    print("\n--- BƯỚC 3: AUROC, AUPRC VÀ KIỂM ĐỊNH CẶP DELONG ---")
    row_dl = []
    auc_ref, v10_ref, v01_ref = delong_placements(y, preds["M1"])
    se_ref = float(np.sqrt(np.var(v10_ref, ddof=1) / len(v10_ref) + np.var(v01_ref, ddof=1) / len(v01_ref)))
    for ma in ("M1", "M2A", "M2B", "M3"):
        if ma == "M1":
            row_dl.append({"Mo_hinh": "M1", "AUROC": round(auc_ref, 4),
                           "AUROC_CI_thap": round(auc_ref - 1.959964 * se_ref, 4),
                           "AUROC_CI_cao": round(auc_ref + 1.959964 * se_ref, 4),
                           "Sai_so_chuan_DeLong": round(se_ref, 4),
                           "AUPRC": round(float(average_precision_score(y, preds[ma])), 4),
                           "Hieu_so_so_voi_M1": 0.0, "SE_hieu_so": 0.0, "p_value_DeLong": 1.0,
                           "CI95_hieu_so": "Tham chiếu"})
        else:
            d = delong_test(y, preds[ma], preds["M1"])
            row_dl.append({"Mo_hinh": ma, "AUROC": round(d["auc1"], 4),
                           "AUROC_CI_thap": round(d["auc1"] - 1.959964 * np.sqrt(
                               np.var(delong_placements(y, preds[ma])[1], ddof=1) / 71 +
                               np.var(delong_placements(y, preds[ma])[2], ddof=1) / 785), 4),
                           "AUROC_CI_cao": round(d["auc1"] + 1.959964 * np.sqrt(
                               np.var(delong_placements(y, preds[ma])[1], ddof=1) / 71 +
                               np.var(delong_placements(y, preds[ma])[2], ddof=1) / 785), 4),
                           "Sai_so_chuan_DeLong": round(float(np.sqrt(
                               np.var(delong_placements(y, preds[ma])[1], ddof=1) / 71 +
                               np.var(delong_placements(y, preds[ma])[2], ddof=1) / 785)), 4),
                           "AUPRC": round(float(average_precision_score(y, preds[ma])), 4),
                           "Hieu_so_so_voi_M1": round(d["diff"], 5), "SE_hieu_so": round(d["se"], 5),
                           "p_value_DeLong": round(d["p"], 4),
                           "CI95_hieu_so": f"[{d['ci_low']:+.5f}; {d['ci_high']:+.5f}]"})
    df_delong = pd.DataFrame(row_dl)
    print(df_delong[["Mo_hinh", "AUROC", "AUPRC", "Hieu_so_so_voi_M1", "p_value_DeLong"]].to_string(index=False))
    print(f"  + Mức cơ sở ngẫu nhiên của AUPRC = tỷ lệ bệnh trên tập kiểm tra = {pi_test:.4f}")

    # ------------------------------------------------------------------
    # BƯỚC 4: HIỆU CHUẨN XÁC SUẤT
    # ------------------------------------------------------------------
    print("\n--- BƯỚC 4: HIỆU CHUẨN XÁC SUẤT VÀ PHÉP TRỪ ĐỘ DỊCH TIÊN NGHIỆM ---")
    brier_null = float(brier_score_loss(y, np.full(len(y), pi_test)))

    def probit(p):
        eps = 1e-12
        q = np.clip(p, eps, 1 - eps)
        return np.log(q / (1 - q))

    def expit(z):
        return 1.0 / (1.0 + np.exp(-z))

    rows_cal = []
    for ma in ("M1", "M2A", "M2B", "M3"):
        p = preds[ma]
        for trang_thai, pp in (("Thô (chưa hiệu chỉnh)", p),
                               ("Sau trừ độ dịch +2,3960", expit(probit(p) - SHIFT))):
            if ma == "M1" and trang_thai.startswith("Sau"):
                continue
            a, b = calib_slope_intercept(y, pp)
            hl_stat, hl_p = hosmer_lemeshow(y, pp)
            rows_cal.append({"Mo_hinh": ma, "Trang_thai": trang_thai,
                             "Xac_suat_trung_binh": round(float(pp.mean()), 4),
                             "Ty_le_benh_thuc": round(pi_test, 4),
                             "He_so_chan_hieu_chuan": round(a, 4),
                             "Do_doc_hieu_chuan": round(b, 4),
                             "Brier": round(float(brier_score_loss(y, pp)), 4),
                             "Brier_chuan_hoa_so_voi_mo_hinh_rong": round(
                                 float(1 - brier_score_loss(y, pp) / brier_null), 4),
                             "HL_chi2": round(hl_stat, 4), "HL_p_value": round(hl_p, 4)})
    df_cal = pd.DataFrame(rows_cal)
    print(df_cal[["Mo_hinh", "Trang_thai", "Xac_suat_trung_binh", "Brier",
                  "He_so_chan_hieu_chuan", "Do_doc_hieu_chuan", "HL_p_value"]].to_string(index=False))
    print(f"  + Điểm Brier của mô hình rỗng (dự báo hằng số {pi_test:.4f}) = {brier_null:.4f}")

    # Bảng thập phân vị cho M1 và M2A thô
    rows_dec = []
    for ma in ("M1", "M2A"):
        p = preds[ma]
        bins = pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False)
        for g in range(10):
            mask = bins == g
            rows_dec.append({"Mo_hinh": ma, "Nhom_thap_phan_vi": g + 1,
                             "N": int(mask.sum()),
                             "Xac_suat_du_bao_trung_binh": round(float(p[mask].mean()), 4),
                             "Ty_le_benh_quan_sat": round(float(y[mask].mean()), 4),
                             "Chenh_lech": round(float(p[mask].mean() - y[mask].mean()), 4)})
    df_dec = pd.DataFrame(rows_dec)

    # ------------------------------------------------------------------
    # BƯỚC 5: QUÉT NGƯỠNG VÀ LỢI ÍCH RÒNG
    # ------------------------------------------------------------------
    print("\n--- BƯỚC 5: QUÉT NGƯỠNG VÀ ĐƯỜNG CONG LỢI ÍCH RÒNG ---")
    nguong_quet = [0.03, 0.0656, 0.08348, 0.09168, 0.10, 0.15, 0.20, 0.30, 0.40, 0.50]
    rows_quet = []
    for t in nguong_quet:
        met = metrics(y, preds["M1"], t)
        rows_quet.append({"Nguong": round(t, 5), "So_ca_canh_bao": met["tp"] + met["fp"],
                          "Ty_le_canh_bao_phan_tram": round((met["tp"] + met["fp"]) / len(y) * 100, 2),
                          "Do_nhay": round(met["se"], 4), "Do_dac_hieu": round(met["sp"], 4),
                          "Tien_doan_duong": round(met["ppv"], 4), "Tien_doan_am": round(met["npv"], 4),
                          "Bo_sot": met["fn"], "Duong_tinh_gia": met["fp"],
                          "Loi_ich_rong": round(net_benefit(y, preds["M1"], t), 4)})
    df_quet = pd.DataFrame(rows_quet)

    rows_nb = []
    for t in [0.05, bayes_thr, 0.10, 0.15, 0.20, 0.30]:
        nb_m1 = net_benefit(y, preds["M1"], t)
        nb_m3c = net_benefit(y, expit(probit(preds["M3"]) - SHIFT), t)
        nb_m3 = net_benefit(y, preds["M3"], t)
        nb_m2b = net_benefit(y, preds["M2B"], t)
        nb_all = pi_test - (1 - pi_test) * (t / (1 - t))
        rows_nb.append({"Nguong_uu_tien": round(t, 5),
                        "M1_dong_goi": round(nb_m1, 4),
                        "M3_sau_hieu_chinh": round(nb_m3c, 4),
                        "M3_tho": round(nb_m3, 4),
                        "M2B_tho": round(nb_m2b, 4),
                        "Sang_loc_toan_bo": round(nb_all, 4),
                        "Khong_dieu_tri_ai": 0.0})
    df_nb = pd.DataFrame(rows_nb)
    print(df_nb.to_string(index=False))

    # Đường cong quyết định mịn để vẽ hình
    grid = np.round(np.arange(0.01, 0.4001, 0.005), 4)
    df_dca = pd.DataFrame({
        "Nguong": grid,
        "M1": [net_benefit(y, preds["M1"], t) for t in grid],
        "M2A_tho": [net_benefit(y, preds["M2A"], t) for t in grid],
        "M3_sau_hieu_chinh": [net_benefit(y, expit(probit(preds["M3"]) - SHIFT), t) for t in grid],
        "Sang_loc_toan_bo": [pi_test - (1 - pi_test) * (t / (1 - t)) for t in grid],
        "Khong_dieu_tri_ai": np.zeros(len(grid)),
    })

    # ------------------------------------------------------------------
    # BƯỚC 6: PHÂN NHÓM GIỚI TÍNH VÀ TUỔI
    # ------------------------------------------------------------------
    print("\n--- BƯỚC 6: HIỆU SUẤT THEO PHÂN NHÓM ---")
    test = test.copy()
    test["NhomTuoi"] = pd.cut(test.RIDAGEYR, [19, 39, 59, 69], labels=["20–39", "40–59", "60–69"])
    nhom_rows = []
    for ten_nhom, mask in [("Nữ giới", test.Male == 0), ("Nam giới", test.Male == 1),
                           ("Tuổi 20–39", test.NhomTuoi == "20–39"),
                           ("Tuổi 40–59", test.NhomTuoi == "40–59"),
                           ("Tuổi 60–69", test.NhomTuoi == "60–69")]:
        idx = mask.to_numpy()
        yg = y[idx]
        if len(np.unique(yg)) < 2:
            continue
        pg1 = preds["M1"][idx]
        pg3 = preds["M3"][idx]
        m1 = metrics(yg, pg1, bayes_thr)
        m3 = metrics(yg, pg3, 0.50)
        nhom_rows.append({"Phan_nhom": ten_nhom, "N": int(idx.sum()), "So_benh": int(yg.sum()),
                          "Ty_le_benh": round(float(yg.mean()), 4),
                          "AUROC_M1": round(float(roc_auc_score(yg, pg1)), 4),
                          "M1_Se": round(m1["se"], 4), "M1_Sp": round(m1["sp"], 4),
                          "M3_Se": round(m3["se"], 4), "M3_Sp": round(m3["sp"], 4),
                          "Xac_suat_TB_M1": round(float(pg1.mean()), 4),
                          "Xac_suat_TB_M3": round(float(pg3.mean()), 4)})
    df_nhom = pd.DataFrame(nhom_rows)
    print(df_nhom.to_string(index=False))

    # ------------------------------------------------------------------
    # XUẤT KẾT QUẢ
    # ------------------------------------------------------------------
    print("\n--- XUẤT TỆP KẾT QUẢ ---")
    df_cau_hinh.to_csv(os.path.join(out_dir, "Bang_1_Sau_cau_hinh_phan_loai_Tuan10.csv"), index=False, encoding="utf-8-sig")
    df_delong.to_csv(os.path.join(out_dir, "Bang_2_DeLong_va_AUPRC_Tuan10.csv"), index=False, encoding="utf-8-sig")
    df_cal.to_csv(os.path.join(out_dir, "Bang_3_Hieu_chuan_xac_suat_Tuan10.csv"), index=False, encoding="utf-8-sig")
    df_dec.to_csv(os.path.join(out_dir, "Bang_4_Thap_phan_vi_hieu_chuan_Tuan10.csv"), index=False, encoding="utf-8-sig")
    df_quet.to_csv(os.path.join(out_dir, "Bang_5_Quet_nguong_quyet_dinh_Tuan10.csv"), index=False, encoding="utf-8-sig")
    df_nb.to_csv(os.path.join(out_dir, "Bang_6_Loi_ich_rong_Tuan10.csv"), index=False, encoding="utf-8-sig")
    df_nhom.to_csv(os.path.join(out_dir, "Bang_7_Phan_nhom_gioi_tinh_tuoi_Tuan10.csv"), index=False, encoding="utf-8-sig")
    df_dca.to_csv(os.path.join(out_dir, "duong_cong_quyet_dinh_DCA_Tuan10.csv"), index=False, encoding="utf-8-sig")

    df_pred = pd.DataFrame({"SEQN": test.SEQN.to_numpy(int), "Y": y,
                            "PTA4_Better": test.PTA4_Better.to_numpy(float),
                            "RIDAGEYR": test.RIDAGEYR.to_numpy(float), "Male": test.Male.to_numpy(float),
                            "p_M1": preds["M1"], "p_M2A": preds["M2A"],
                            "p_M2B": preds["M2B"], "p_M3": preds["M3"]})
    df_pred["p_M2A_hieu_chinh"] = expit(probit(preds["M2A"]) - SHIFT)
    df_pred["p_M2B_hieu_chinh"] = expit(probit(preds["M2B"]) - SHIFT)
    df_pred["p_M3_hieu_chinh"] = expit(probit(preds["M3"]) - SHIFT)
    df_pred.to_csv(os.path.join(out_dir, "du_doan_856_ca_tuan10.csv"), index=False, encoding="utf-8-sig")
    df_pred.to_excel(os.path.join(out_dir, "du_doan_856_ca_tuan10.xlsx"), index=False)

    with pd.ExcelWriter(os.path.join(out_dir, "Tong_hop_bang_bieu_Tuan10.xlsx"), engine="openpyxl") as writer:
        df_cau_hinh.to_excel(writer, sheet_name="1_Sau_cau_hinh", index=False)
        df_delong.to_excel(writer, sheet_name="2_DeLong_AUPRC", index=False)
        df_cal.to_excel(writer, sheet_name="3_Hieu_chuan", index=False)
        df_dec.to_excel(writer, sheet_name="4_Thap_phan_vi", index=False)
        df_quet.to_excel(writer, sheet_name="5_Quet_nguong", index=False)
        df_nb.to_excel(writer, sheet_name="6_Loi_ich_rong", index=False)
        df_nhom.to_excel(writer, sheet_name="7_Phan_nhom", index=False)

    audit = {
        "tuan_bao_cao": "Báo cáo tiến độ tuần 10 (đánh giá độc lập 856 ca — cổng số 5)",
        "hat_giong": SEED,
        "sha256_tap_kiem_tra": sha_test,
        "so_ca_kiem_tra": int(len(y)), "so_benh_kiem_tra": int(y.sum()),
        "ty_le_benh_kiem_tra": round(pi_test, 6),
        "nguong": {"bayes": round(bayes_thr, 6), "youden": round(youden_thr, 6),
                   "do_dich_tien_nghiem": round(SHIFT, 6)},
        "xac_suat_trung_binh": {k: round(float(v.mean()), 6) for k, v in preds.items()},
        "brier_mo_hinh_rong": round(brier_null, 6),
        "ket_qua_sau_cau_hinh": df_cau_hinh.to_dict(orient="records"),
        "ket_qua_delong": df_delong.to_dict(orient="records"),
        "hieu_chuan": df_cal.to_dict(orient="records"),
        "loi_ich_rong": df_nb.to_dict(orient="records"),
        "phan_nhom": df_nhom.to_dict(orient="records"),
    }
    with open(os.path.join(out_dir, "Ho_so_kiem_dinh_Tuan10.json"), "w", encoding="utf-8") as jf:
        json.dump(audit, jf, ensure_ascii=False, indent=2)

    print(f"\n  + Đã xuất 7 bảng, sổ tổng hợp Excel, dự báo 856 ca và hồ sơ JSON tại:\n    {out_dir}")
    print("\n" + "=" * 92)
    print("  HOÀN TẤT ĐÁNH GIÁ ĐỘC LẬP — NGHIỆM THU CỔNG KIỂM TRA SỐ 5!")
    print("=" * 92)


if __name__ == "__main__":
    main()
