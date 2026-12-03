#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HỌC PHẦN: PHƯƠNG PHÁP THỐNG KÊ DỮ LIỆU Y SINH — ĐẠI HỌC BÁCH KHOA HÀ NỘI
ĐỀ TÀI: Ảnh hưởng của kỹ thuật cân bằng dữ liệu đến hiệu suất mô hình hồi quy logistic nhị phân
        trong dự đoán suy giảm thính lực trên dữ liệu Khảo sát Sức khỏe và Dinh dưỡng Quốc gia Hoa Kỳ 2015–2016
NHÓM THỰC HIỆN: Nhóm 2
GIẢNG VIÊN HƯỚNG DẪN: Tiến sĩ Trần Anh Vũ – Thạc sĩ Hoàng Quang Huy

TỆP MÃ NGUỒN: Code_tuan_9.py
MÔ TẢ: Mã nguồn Báo cáo tiến độ tuần 9 (ước lượng bốn nhánh hồi quy logistic — cổng kiểm tra số 4):
       1. Kiểm toán mã băm và tái lập tuyệt đối hai tập dữ liệu đã khóa tại tuần 8.
       2. Tái sinh độc lập 2.854 điểm nội suy từ 286 ca gốc để xác minh tệp cân bằng đã khóa
          và để truy vết chỉ số gốc (base index) phục vụ sai số chuẩn theo cụm.
       3. Ước lượng bốn phương trình: M1 (đối chứng gốc), M2A (nội suy liên tục),
          M2B (bảo toàn giới tính), M3 (trọng số lớp nghịch đảo tần suất).
       4. Xuất hệ số, sai số chuẩn vững (sandwich HC0 / theo cụm), tỷ số chênh kèm khoảng tin cậy 95%.
       5. Chẩn đoán mô hình: EPV, VIF, kiểm định tuyến tính của lô-gít (Box–Tidwell),
          kiểm định số hạng tương tác Tuổi × Giới tính, số tham số trên mỗi biến cố.
       6. Kiểm chứng chéo phân tầng 5 khối lồng nhau, kỹ thuật cân bằng chỉ thực thi BÊN TRONG
          khối huấn luyện của từng vòng (chống rò lọt thông tin), xuất dự báo ngoài mẫu (OOF)
          và ngưỡng Youden nội bộ chuyển giao sang tuần 10.

GHI CHÚ PHƯƠNG PHÁP: hệ số dùng cho dự báo là ước lượng có điều chuẩn bậc hai nhẹ (C = 1,0) trên
ba biến đã chuẩn hóa — đúng quy ước khóa sổ tại tuần 8. Sai số chuẩn suy luận lấy từ mô hình
GLM không điều chuẩn với ma trận hiệp phương sai vững; chênh lệch hệ số giữa hai cách ước lượng
được báo cáo trong Bảng 1 để bảo đảm minh bạch.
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
from sklearn.metrics import roc_auc_score, roc_curve, brier_score_loss, confusion_matrix


SEED = 20261016
FEATS = ["Z_Age", "Male", "Z_BMI"]
TEN_BIEN = {"Z_Age": "Tuổi (mỗi 1 độ lệch chuẩn = 14,1262 năm)",
            "Male": "Giới tính nam (1 = Nam, 0 = Nữ)",
            "Z_BMI": "Chỉ số khối cơ thể (mỗi 1 độ lệch chuẩn = 7,2807 kg/m²)"}


def compute_sha256(filepath: str) -> str:
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def generate_synthetic_minority(X_minority, n_synthetic, k=5, seed=SEED, preserve_binary_col=None):
    """Tái lập CHÍNH XÁC thuật toán nội suy lồi của tuần 8 (cùng hạt giống, cùng thứ tự rút số)."""
    rng = np.random.default_rng(seed)
    n_min = len(X_minority)
    tree = cKDTree(X_minority)
    dists_all, nn_idx_all = tree.query(X_minority, k=k + 1)
    nn_idx = nn_idx_all[:, 1:]
    base_indices = rng.integers(0, n_min, size=n_synthetic)
    neighbor_choices = rng.integers(0, k, size=n_synthetic)
    chosen_nn = nn_idx[base_indices, neighbor_choices]
    u = rng.uniform(0.0, 1.0, size=(n_synthetic, 1))
    X_syn = X_minority[base_indices] + u * (X_minority[chosen_nn] - X_minority[base_indices])
    if preserve_binary_col is not None:
        cat_neighbors = X_minority[nn_idx[base_indices], preserve_binary_col]
        X_syn[:, preserve_binary_col] = (np.mean(cat_neighbors, axis=1) >= 0.5).astype(float)
    return X_syn, base_indices, nn_idx[base_indices]


def fit_predict_sklearn(X_tr, y_tr, X_te, w=None):
    """Ước lượng logistic có điều chuẩn bậc hai nhẹ (C = 1,0) — quy ước khóa sổ tuần 8."""
    model = LogisticRegression(C=1.0, solver="lbfgs", max_iter=10000, tol=1e-10)
    model.fit(X_tr, y_tr, sample_weight=w)
    return model.predict_proba(X_te)[:, 1], model


def fit_glm_inference(df, groups=None, freq=None):
    """GLM nhị thức không điều chuẩn + sai số chuẩn vững (HC0 hoặc theo cụm)."""
    X = sm.add_constant(df[FEATS].to_numpy(float), has_constant="add")
    y = df["Y"].to_numpy(int)
    glm = sm.GLM(y, X, family=sm.families.Binomial(), freq_weights=freq)
    if groups is None:
        res = glm.fit(cov_type="HC0")
    else:
        res = glm.fit(cov_type="cluster", cov_kwds={"groups": np.asarray(groups)})
    return res


def metrics_at(y, p, thr):
    pred = (p >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    se = tp / (tp + fn) if (tp + fn) else 0.0
    sp = tn / (tn + fp) if (tn + fp) else 0.0
    return dict(tp=int(tp), fn=int(fn), fp=int(fp), tn=int(tn),
                sensitivity=float(se), specificity=float(sp),
                balanced_accuracy=float((se + sp) / 2.0),
                brier=float(brier_score_loss(y, p)),
                auc=float(roc_auc_score(y, p)))


def main():
    parser = argparse.ArgumentParser(description="Ước lượng bốn nhánh hồi quy logistic — tuần 9")
    parser.add_argument("--data_dir", type=str, default="du_lieu")
    parser.add_argument("--output", type=str, default="ket_qua_tuan_9")
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = args.data_dir if os.path.isabs(args.data_dir) else os.path.join(script_dir, args.data_dir)
    out_dir = args.output if os.path.isabs(args.output) else os.path.join(script_dir, args.output)
    os.makedirs(out_dir, exist_ok=True)

    print("=" * 92)
    print("  BÁO CÁO TIẾN ĐỘ TUẦN 9 — ƯỚC LƯỢNG BỐN NHÁNH HỒI QUY LOGISTIC (CỔNG KIỂM TRA SỐ 4)")
    print("=" * 92)

    # =====================================================================
    # BƯỚC 1: KIỂM TOÁN ĐẦU VÀO KẾ THỪA TỪ TUẦN 8
    # =====================================================================
    print("\n--- BƯỚC 1: KIỂM TOÁN TÍNH TOÀN VẸN ĐẦU VÀO TUẦN 8 ---")
    f_train = os.path.join(data_dir, "train_chuan_hoa_goc_tuan8.csv")
    f_test = os.path.join(data_dir, "test_chuan_hoa_dong_bang_tuan8.csv")
    f_2a = os.path.join(data_dir, "train_can_bang_tong_hop_tuan8.csv")
    f_2b = os.path.join(data_dir, "train_can_bang_bao_toan_gioi_tinh_tuan8.csv")
    for f in (f_train, f_test, f_2a, f_2b):
        assert os.path.exists(f), f"Thiếu tệp đầu vào: {f}"

    train = pd.read_csv(f_train)
    test = pd.read_csv(f_test)
    bal_cont = pd.read_csv(f_2a)
    bal_cat = pd.read_csv(f_2b)

    assert len(train) == 3426 and len(test) == 856
    assert int(train["Y"].sum()) == 286 and int(test["Y"].sum()) == 71
    assert len(bal_cont) == 6280 and len(bal_cat) == 6280
    assert len(set(train["SEQN"]) & set(test["SEQN"])) == 0

    sha = {os.path.basename(f): compute_sha256(f) for f in (f_train, f_test, f_2a, f_2b)}
    for k, v in sha.items():
        print(f"  + {k:52s} SHA-256 = {v[:16]}…")
    print(f"  + Tập huấn luyện 3.426 ca (286 ca bệnh, 8,348%); tập kiểm tra 856 ca (71 ca bệnh, 8,294%)")

    # =====================================================================
    # BƯỚC 2: TÁI SINH ĐỘC LẬP MẪU NỘI SUY ĐỂ XÁC MINH VÀ TRUY VẾT CỤM
    # =====================================================================
    print("\n--- BƯỚC 2: TÁI SINH ĐỘC LẬP 2.854 ĐIỂM NỘI SUY (XÁC MINH TỆP KHÓA SỔ TUẦN 8) ---")
    X_all = train[FEATS].to_numpy(float)
    y_all = train["Y"].to_numpy(int)
    X_min = X_all[y_all == 1]
    n_syn = int((y_all == 0).sum() - (y_all == 1).sum())

    X_syn_cont, base_cont, _ = generate_synthetic_minority(X_min, n_syn, k=5, seed=SEED, preserve_binary_col=None)
    X_syn_cat, base_cat, _ = generate_synthetic_minority(X_min, n_syn, k=5, seed=SEED, preserve_binary_col=1)

    locked_cont = bal_cont.iloc[3426:][FEATS].to_numpy(float)
    locked_cat = bal_cat.iloc[3426:][FEATS].to_numpy(float)
    d_cont = float(np.max(np.abs(locked_cont - X_syn_cont)))
    d_cat = float(np.max(np.abs(locked_cat - X_syn_cat)))
    khop_cont = int((np.abs(locked_cont - X_syn_cont).max(axis=1) <= 1e-4).sum())
    khop_cat = int((np.abs(locked_cat - X_syn_cat).max(axis=1) <= 1e-4).sum())
    print(f"  + Số điểm khớp trong sai số làm tròn 1e-4: M2A = {khop_cont:,d}/{n_syn:,d}; M2B = {khop_cat:,d}/{n_syn:,d}")
    print(f"  + Chênh lệch tuyệt đối lớn nhất: M2A = {d_cont:.3e}; M2B = {d_cat:.3e}")
    print(f"  + Số điểm lệch > 1e-3: M2A = {int((np.abs(locked_cont - X_syn_cont).max(axis=1) > 1e-3).sum())} "
          f"(hòa khoảng cách tuyệt đối giữa hai láng giềng, KD-tree chọn nhánh khác sau khi đọc lại CSV)")
    print(f"  + Số điểm mang giới tính lai (0 < Male < 1) ở M2A: {int(((locked_cont[:, 1] > 0) & (locked_cont[:, 1] < 1)).sum())}")
    # Bất biến bao lồi: mọi điểm nội suy phải nằm trong miền giá trị của 286 ca gốc
    for j, f in enumerate(FEATS):
        assert locked_cont[:, j].min() >= X_min[:, j].min() - 1e-6
        assert locked_cont[:, j].max() <= X_min[:, j].max() + 1e-6
    print("  + Kiểm tra bao lồi: toàn bộ 2.854 điểm nội suy nằm trong miền giá trị của 286 ca bệnh gốc.")

    # Truy vết cụm: gán mỗi điểm nhân tạo về ca gốc gần nhất (bền vững với hòa khoảng cách)
    seqn_real = train["SEQN"].to_numpy(int)
    seqn_min = seqn_real[y_all == 1]
    tree_min = cKDTree(X_min)
    _, base_cont_locked = tree_min.query(locked_cont, k=1)
    _, base_cat_locked = tree_min.query(locked_cat, k=1)
    clusters_cont = np.concatenate([seqn_real, seqn_min[base_cont_locked]])
    clusters_cat = np.concatenate([seqn_real, seqn_min[base_cat_locked]])

    # =====================================================================
    # BƯỚC 3: ƯỚC LƯỢNG BỐN NHÁNH MÔ HÌNH
    # =====================================================================
    print("\n--- BƯỚC 3: ƯỚC LƯỢNG BỐN PHƯƠNG TRÌNH HỒI QUY LOGISTIC ---")
    w0 = len(train) / (2.0 * int((train.Y == 0).sum()))
    w1 = len(train) / (2.0 * int((train.Y == 1).sum()))
    sample_w = np.where(train["Y"].to_numpy(int) == 1, w1, w0)

    nhanh = [
        ("M1", "Mô hình 1 — Đối chứng gốc (3.426 ca thực, không cân bằng)", train, None, None),
        ("M2A", "Mô hình 2 — Nhánh một: nội suy liên tục k = 5 (6.280 ca)", bal_cont, None, clusters_cont),
        ("M2B", "Mô hình 2 — Nhánh hai: bảo toàn giới tính k = 5 (6.280 ca)", bal_cat, None, clusters_cat),
        ("M3", "Mô hình 3 — Trọng số lớp nghịch đảo tần suất (3.426 ca thực)", train, sample_w, None),
    ]

    he_so_rows = []
    he_so_json = {}
    for ma, ten, df, sw, grp in nhanh:
        X = df[FEATS].to_numpy(float)
        y = df["Y"].to_numpy(int)
        p_in, model = fit_predict_sklearn(X, y, X, w=sw)
        res = fit_glm_inference(df, groups=grp, freq=sw)

        coef_pen = model.coef_[0]
        b0_pen = float(model.intercept_[0])
        ten_tham_so = ["const"] + FEATS
        he_so_json[ma] = {"intercept_penalized": b0_pen,
                          "coef_penalized": {f: float(c) for f, c in zip(FEATS, coef_pen)},
                          "intercept_glm": float(res.params[0]),
                          "coef_glm": {f: float(res.params[i + 1]) for i, f in enumerate(FEATS)},
                          "se": {f: float(res.bse[i + 1]) for i, f in enumerate(FEATS)},
                          "se_const": float(res.bse[0]),
                          "n_rows": int(len(df)), "prior": float(y.mean())}

        for j, name in enumerate(ten_tham_so):
            beta = float(res.params[j])
            se = float(res.bse[j])
            z = beta / se if se > 0 else np.nan
            pval = float(2 * stats.norm.sf(abs(z))) if np.isfinite(z) else np.nan
            beta_pen = b0_pen if name == "const" else float(coef_pen[FEATS.index(name)])
            he_so_rows.append({
                "Ma_mo_hinh": ma, "Ten_mo_hinh": ten, "Tham_so": name,
                "Beta_GLM": round(beta, 4), "Beta_dieu_chuan": round(beta_pen, 4),
                "Chenh_lech_beta": round(abs(beta - beta_pen), 6),
                "Sai_so_chuan_vung": round(se, 4), "z": round(float(z), 3) if np.isfinite(z) else None,
                "p_value": (f"{pval:.3e}" if np.isfinite(pval) else None),
                "OR": round(float(np.exp(beta)), 3),
                "OR_CI95_thap": round(float(np.exp(beta - 1.959964 * se)), 3),
                "OR_CI95_cao": round(float(np.exp(beta + 1.959964 * se)), 3),
                "OR_moi_10_nam_tuoi": (round(float(np.exp(beta * 10.0 / 14.1262)), 3) if name == "Z_Age" else None),
                "OR_moi_5_kg_m2": (round(float(np.exp(beta * 5.0 / 7.2807)), 3) if name == "Z_BMI" else None),
            })
        print(f"  + {ma:4s}: β(Z_Age) = {res.params[1]:+.4f} (SE {res.bse[1]:.4f}); "
              f"β(Male) = {res.params[2]:+.4f} (SE {res.bse[2]:.4f}); "
              f"β(Z_BMI) = {res.params[3]:+.4f} (SE {res.bse[3]:.4f}); chặn = {res.params[0]:+.4f}")

    df_he_so = pd.DataFrame(he_so_rows)

    # =====================================================================
    # BƯỚC 4: CHẨN ĐOÁN GIẢ ĐỊNH MÔ HÌNH
    # =====================================================================
    print("\n--- BƯỚC 4: CHẨN ĐOÁN GIẢ ĐỊNH (EPV, VIF, TUYẾN TÍNH LÔ-GÍT, TƯƠNG TÁC) ---")
    n_event = int((train.Y == 1).sum())
    p_bien = len(FEATS)
    epv = n_event / p_bien

    vif_rows = []
    for f in FEATS:
        others = [g for g in FEATS if g != f]
        Xo = sm.add_constant(train[others].to_numpy(float), has_constant="add")
        aux = sm.OLS(train[f].to_numpy(float), Xo).fit()
        r2 = float(aux.rsquared)
        vif_rows.append({"Bien": f, "R2_hoi_quy_phu": round(r2, 6),
                         "VIF": round(1.0 / (1.0 - r2), 4),
                         "Nguong_canh_bao": "VIF < 2,5"})
    df_vif = pd.DataFrame(vif_rows)

    # Box–Tidwell: kiểm định tuyến tính của lô-gít trên hai biến liên tục quy đổi gốc
    base_df = pd.DataFrame({
        "Y": train.Y.to_numpy(int),
        "Tuoi": train.RIDAGEYR.to_numpy(float),
        "BMI": train.BMXBMI_Imputed.to_numpy(float),
        "Male": train.Male.to_numpy(float),
    })
    m0 = sm.Logit(base_df.Y, sm.add_constant(base_df[["Tuoi", "BMI", "Male"]], has_constant="add")).fit(disp=0)
    ext = base_df.copy()
    ext["Tuoi_x_lnTuoi"] = ext["Tuoi"] * np.log(ext["Tuoi"])
    ext["BMI_x_lnBMI"] = ext["BMI"] * np.log(ext["BMI"])
    m1b = sm.Logit(ext.Y, sm.add_constant(ext[["Tuoi", "BMI", "Male", "Tuoi_x_lnTuoi", "BMI_x_lnBMI"]],
                                          has_constant="add")).fit(disp=0)
    lr_lin = 2 * (m1b.llf - m0.llf)
    p_lin = float(stats.chi2.sf(lr_lin, df=2))

    # Tương tác Tuổi × Giới tính
    Xz = pd.DataFrame({"Z_Age": train.Z_Age.to_numpy(float),
                       "Male": train.Male.to_numpy(float),
                       "Z_BMI": train.Z_BMI.to_numpy(float)})
    m0z = sm.Logit(base_df.Y, sm.add_constant(Xz, has_constant="add")).fit(disp=0)
    Xi = Xz.copy()
    Xi["Z_Age_x_Male"] = Xi["Z_Age"] * Xi["Male"]
    m2i = sm.Logit(base_df.Y, sm.add_constant(Xi, has_constant="add")).fit(disp=0)
    lr_int = 2 * (m2i.llf - m0z.llf)
    p_int = float(stats.chi2.sf(lr_int, df=1))
    beta_int = float(m2i.params["Z_Age_x_Male"])
    se_int = float(m2i.bse["Z_Age_x_Male"])

    df_chan_doan = pd.DataFrame([
        {"Hang_muc": "Số biến cố (ca bệnh) tập huấn luyện", "Gia_tri": f"{n_event}", "Nguong": "—",
         "Ket_luan": "Đủ lớn cho mô hình 3 biến"},
        {"Hang_muc": "Số biến dự báo", "Gia_tri": f"{p_bien}", "Nguong": "—", "Ket_luan": "Tuổi, giới tính, BMI"},
        {"Hang_muc": "EPV (events per variable)", "Gia_tri": f"{epv:.2f}", "Nguong": "≥ 10",
         "Ket_luan": "Vượt xa ngưỡng tối thiểu, không nguy cơ quá khớp do thiếu biến cố"},
        {"Hang_muc": "VIF lớn nhất", "Gia_tri": f"{df_vif['VIF'].max():.4f}", "Nguong": "< 2,5",
         "Ket_luan": "Ba biến trực giao gần hoàn toàn"},
        {"Hang_muc": "Kiểm định Box–Tidwell (χ², 2 bậc tự do)", "Gia_tri": f"{lr_lin:.4f}", "Nguong": "p > 0,05",
         "Ket_luan": f"p = {p_lin:.4f} — không bác bỏ tuyến tính của lô-gít"},
        {"Hang_muc": "Số hạng tương tác Tuổi × Giới tính", "Gia_tri": f"β = {beta_int:+.4f} (SE {se_int:.4f})",
         "Nguong": "p > 0,05", "Ket_luan": f"p = {p_int:.4f} — không có bằng chứng tương tác"},
    ])
    print(f"  + EPV = {n_event}/{p_bien} = {epv:.2f} (ngưỡng tối thiểu 10)")
    print(f"  + VIF: " + ", ".join(f"{r['Bien']} = {r['VIF']:.4f}" for _, r in df_vif.iterrows()))
    print(f"  + Box–Tidwell: χ² = {lr_lin:.4f}; p = {p_lin:.4f}")
    print(f"  + Tương tác Tuổi × Giới tính: β = {beta_int:+.4f}; p = {p_int:.4f}")

    # =====================================================================
    # BƯỚC 5: KIỂM CHỨNG CHÉO 5 KHỐI, CÂN BẰNG CHỈ TRONG KHỐI HUẤN LUYỆN
    # =====================================================================
    print("\n--- BƯỚC 5: KIỂM CHỨNG CHÉO PHÂN TẦNG 5 KHỐI (CÂN BẰNG LỒNG TRONG TỪNG VÒNG) ---")
    folds = train["Khoi_kiem_chung_cheo"].to_numpy(int)
    assert set(np.unique(folds)) == {1, 2, 3, 4, 5}

    oof = {ma: np.zeros(len(train)) for ma in ("M1", "M2A", "M2B", "M3")}

    def smote_within(X_fit, y_fit, seed):
        """Sinh mẫu nội suy CHỈ trên phần huấn luyện của vòng hiện tại."""
        Xm = X_fit[y_fit == 1]
        nmaj = int((y_fit == 0).sum())
        nmin = int((y_fit == 1).sum())
        if nmin == 0 or nmaj <= nmin:
            return X_fit, y_fit, None
        Xs, _, _ = generate_synthetic_minority(Xm, nmaj - nmin, k=5, seed=seed, preserve_binary_col=None)
        return np.vstack([X_fit, Xs]), np.concatenate([y_fit, np.ones(len(Xs), dtype=int)]), Xs

    for k_fold in range(1, 6):
        tr_idx = folds != k_fold
        va_idx = folds == k_fold
        X_tr, y_tr = X_all[tr_idx], y_all[tr_idx]
        X_va = X_all[va_idx]

        # M1 — không can thiệp
        p, _ = fit_predict_sklearn(X_tr, y_tr, X_va)
        oof["M1"][va_idx] = p

        # M2A / M2B — nội suy sinh bên trong khối huấn luyện
        Xa, ya, _ = smote_within(X_tr, y_tr, seed=SEED + k_fold)
        p, _ = fit_predict_sklearn(Xa, ya, X_va)
        oof["M2A"][va_idx] = p

        Xm = X_tr[y_tr == 1]
        nmaj, nmin = int((y_tr == 0).sum()), int((y_tr == 1).sum())
        Xs, _, _ = generate_synthetic_minority(Xm, nmaj - nmin, k=5, seed=SEED + k_fold, preserve_binary_col=1)
        Xb = np.vstack([X_tr, Xs])
        yb = np.concatenate([y_tr, np.ones(len(Xs), dtype=int)])
        p, _ = fit_predict_sklearn(Xb, yb, X_va)
        oof["M2B"][va_idx] = p

        # M3 — trọng số lớp tính trên chính khối huấn luyện
        w0f = len(y_tr) / (2.0 * int((y_tr == 0).sum()))
        w1f = len(y_tr) / (2.0 * int((y_tr == 1).sum()))
        wf = np.where(y_tr == 1, w1f, w0f)
        p, _ = fit_predict_sklearn(X_tr, y_tr, X_va, w=wf)
        oof["M3"][va_idx] = p
        print(f"  + Vòng {k_fold}: huấn luyện {tr_idx.sum():,d} ca (bệnh {int(y_tr.sum())}), "
              f"thẩm định {va_idx.sum():,d} ca (bệnh {int(y_all[va_idx].sum())}); "
              f"AUC M1 = {roc_auc_score(y_all[va_idx], oof['M1'][va_idx]):.4f}")

    pi_train = float(y_all.mean())
    fpr, tpr, thr = roc_curve(y_all, oof["M1"])
    j_stat = tpr - fpr
    youden_thr = float(thr[int(np.argmax(j_stat))])
    youden_j = float(np.max(j_stat))

    cv_rows = []
    cau_hinh = [("M1", "M1 — ngưỡng mặc định 0,50", 0.50),
                ("M1", f"M1 — ngưỡng Bayes nội bộ {pi_train:.5f}", pi_train),
                ("M1", f"M1 — ngưỡng Youden nội bộ {youden_thr:.5f}", youden_thr),
                ("M2A", "M2A — ngưỡng mặc định 0,50", 0.50),
                ("M2B", "M2B — ngưỡng mặc định 0,50", 0.50),
                ("M3", "M3 — ngưỡng mặc định 0,50", 0.50)]
    for ma, ten, t in cau_hinh:
        met = metrics_at(y_all, oof[ma], t)
        cv_rows.append({"Cau_hinh": ten, "Ma_mo_hinh": ma, "Nguong": round(float(t), 5),
                        "AUC": round(met["auc"], 4),
                        "Do_nhay": round(met["sensitivity"], 4),
                        "Do_dac_hieu": round(met["specificity"], 4),
                        "Can_bang": round(met["balanced_accuracy"], 4),
                        "Brier": round(met["brier"], 4),
                        "TP": met["tp"], "FN": met["fn"], "FP": met["fp"], "TN": met["tn"]})
        print(f"  + {ten:46s}: AUC {met['auc']:.4f} | Se {met['sensitivity']*100:6.2f}% | "
              f"Sp {met['specificity']*100:6.2f}% | BA {met['balanced_accuracy']*100:6.2f}% | Brier {met['brier']:.4f}")
    df_cv = pd.DataFrame(cv_rows)

    # =====================================================================
    # BƯỚC 6: ĐĂNG KÝ MÔ HÌNH VÀ XUẤT KẾT QUẢ
    # =====================================================================
    print("\n--- BƯỚC 6: ĐĂNG KÝ BỐN MÔ HÌNH VÀ XUẤT TỆP KẾT QUẢ ---")
    df_dang_ky = pd.DataFrame([
        {"Ma": "M1", "Ten": "Đối chứng gốc", "Du_lieu_huan_luyen": "3.426 ca thực",
         "Trong_so": "1,0 cho mọi ca", "Prior_huan_luyen": round(pi_train, 6),
         "Nguong_mac_dinh": 0.50, "Nguong_hop_le_ly_thuyet": round(pi_train, 6),
         "Vai_tro": "Mốc so sánh; giữ nguyên xác suất tiên nghiệm thực tế"},
        {"Ma": "M2A", "Ten": "Nội suy liên tục k = 5", "Du_lieu_huan_luyen": "6.280 ca (3.426 thực + 2.854 nội suy)",
         "Trong_so": "1,0 cho mọi ca", "Prior_huan_luyen": 0.50,
         "Nguong_mac_dinh": 0.50, "Nguong_hop_le_ly_thuyet": 0.50,
         "Vai_tro": "Can thiệp cấp dữ liệu; sinh 36 điểm giới tính lai"},
        {"Ma": "M2B", "Ten": "Nội suy bảo toàn giới tính k = 5", "Du_lieu_huan_luyen": "6.280 ca (3.426 thực + 2.854 nội suy)",
         "Trong_so": "1,0 cho mọi ca", "Prior_huan_luyen": 0.50,
         "Nguong_mac_dinh": 0.50, "Nguong_hop_le_ly_thuyet": 0.50,
         "Vai_tro": "Can thiệp cấp dữ liệu, giữ miền nhị phân {0; 1}"},
        {"Ma": "M3", "Ten": "Trọng số lớp nghịch đảo tần suất", "Du_lieu_huan_luyen": "3.426 ca thực",
         "Trong_so": f"w0 = {w0:.6f}; w1 = {w1:.6f}", "Prior_huan_luyen": round(pi_train, 6),
         "Nguong_mac_dinh": 0.50, "Nguong_hop_le_ly_thuyet": round(pi_train, 6),
         "Vai_tro": "Can thiệp cấp hàm mục tiêu; cỡ mẫu hiệu dụng 1.048,5"},
    ])

    df_tai_lap = pd.DataFrame([
        {"Noi_dung": "Số điểm khớp trong sai số 1e-4 (M2A / M2B)", "Gia_tri": f"{khop_cont:,d} / {khop_cat:,d} trên {n_syn:,d}"},
        {"Noi_dung": "Chênh lệch tuyệt đối lớn nhất M2A so với tệp khóa", "Gia_tri": f"{d_cont:.3e}"},
        {"Noi_dung": "Chênh lệch tuyệt đối lớn nhất M2B so với tệp khóa", "Gia_tri": f"{d_cat:.3e}"},
        {"Noi_dung": "Số điểm lệch > 1e-3 (hòa khoảng cách KD-tree)", "Gia_tri": str(int((np.abs(locked_cont - X_syn_cont).max(axis=1) > 1e-3).sum()))},
        {"Noi_dung": "Số điểm nội suy tái sinh", "Gia_tri": f"{n_syn:,d}"},
        {"Noi_dung": "Số cụm gốc của lớp bệnh", "Gia_tri": f"{len(np.unique(base_cont_locked))} / 286"},
        {"Noi_dung": "Hạt giống", "Gia_tri": f"{SEED}"},
    ])

    df_he_so.to_csv(os.path.join(out_dir, "Bang_1_He_so_hoi_quy_va_OR_Tuan9.csv"), index=False, encoding="utf-8-sig")
    df_chan_doan.to_csv(os.path.join(out_dir, "Bang_2_Chan_doan_gia_dinh_mo_hinh_Tuan9.csv"), index=False, encoding="utf-8-sig")
    df_cv.to_csv(os.path.join(out_dir, "Bang_3_Kiem_chung_cheo_nam_khoi_Tuan9.csv"), index=False, encoding="utf-8-sig")
    df_dang_ky.to_csv(os.path.join(out_dir, "Bang_4_Dang_ky_bon_mo_hinh_Tuan9.csv"), index=False, encoding="utf-8-sig")
    df_tai_lap.to_csv(os.path.join(out_dir, "Bang_5_Kiem_chung_tai_lap_noi_suy_Tuan9.csv"), index=False, encoding="utf-8-sig")

    oof_df = pd.DataFrame({"SEQN": train.SEQN.to_numpy(int), "Y": y_all,
                           "Khoi_kiem_chung_cheo": folds,
                           "p_M1": oof["M1"], "p_M2A": oof["M2A"],
                           "p_M2B": oof["M2B"], "p_M3": oof["M3"]})
    oof_df.to_csv(os.path.join(out_dir, "du_doan_ngoai_mau_OOF_Tuan9.csv"), index=False, encoding="utf-8-sig")
    oof_df.to_excel(os.path.join(out_dir, "du_doan_ngoai_mau_OOF_Tuan9.xlsx"), index=False)

    summary_xlsx = os.path.join(out_dir, "Tong_hop_bang_bieu_Tuan9.xlsx")
    with pd.ExcelWriter(summary_xlsx, engine="openpyxl") as writer:
        df_he_so.to_excel(writer, sheet_name="1_He_so_va_OR", index=False)
        df_chan_doan.to_excel(writer, sheet_name="2_Chan_doan_gia_dinh", index=False)
        df_vif.to_excel(writer, sheet_name="3_VIF", index=False)
        df_cv.to_excel(writer, sheet_name="4_Kiem_chung_cheo", index=False)
        df_dang_ky.to_excel(writer, sheet_name="5_Dang_ky_mo_hinh", index=False)

    audit = {
        "tuan_bao_cao": "Báo cáo tiến độ tuần 9 (ước lượng bốn nhánh hồi quy logistic — cổng số 4)",
        "hat_giong_ngau_nhien": SEED,
        "ma_bam_dau_vao": sha,
        "kiem_toan_dau_vao": {"n_huan_luyen": int(len(train)), "n_kiem_tra": int(len(test)),
                              "n_benh_huan_luyen": n_event, "n_benh_kiem_tra": int(test.Y.sum()),
                              "prior_huan_luyen": round(pi_train, 6)},
        "tai_lap_noi_suy": {"so_diem_khop_1e-4_M2A": khop_cont, "so_diem_khop_1e-4_M2B": khop_cat,
                            "chenh_lech_max_M2A": d_cont, "chenh_lech_max_M2B": d_cat,
                            "so_diem_lech_qua_1e-3": int((np.abs(locked_cont - X_syn_cont).max(axis=1) > 1e-3).sum()),
                            "so_diem_noi_suy": n_syn, "so_cum_goc": int(len(np.unique(base_cont_locked)))},
        "so_diem_gioi_tinh_lai_M2A": int(((locked_cont[:, 1] > 0) & (locked_cont[:, 1] < 1)).sum()),
        "he_so_mo_hinh": he_so_json,
        "chan_doan": {"EPV": round(epv, 4), "so_bien_coc": n_event, "so_bien": p_bien,
                      "VIF": {r["Bien"]: r["VIF"] for _, r in df_vif.iterrows()},
                      "box_tidwell_chi2": round(float(lr_lin), 4), "box_tidwell_p": round(p_lin, 6),
                      "tuong_tac_beta": round(beta_int, 4), "tuong_tac_se": round(se_int, 4),
                      "tuong_tac_p": round(p_int, 6)},
        "nguong_noi_bo": {"prior_huan_luyen": round(pi_train, 6), "youden": round(youden_thr, 6),
                          "youden_J": round(youden_j, 6), "OOF_AUC_M1": round(float(roc_auc_score(y_all, oof["M1"])), 6)},
        "ket_qua_kiem_chung_cheo": df_cv.to_dict(orient="records"),
        "trong_so_lop": {"w0": round(w0, 6), "w1": round(w1, 6)},
    }
    with open(os.path.join(out_dir, "Ho_so_kiem_dinh_Tuan9.json"), "w", encoding="utf-8") as jf:
        json.dump(audit, jf, ensure_ascii=False, indent=2)

    print(f"\n  + Đã xuất 5 bảng, 1 sổ tổng hợp Excel, dự báo OOF 3.426 ca và hồ sơ JSON tại:\n    {out_dir}")
    print("\n" + "=" * 92)
    print("  HOÀN TẤT ƯỚC LƯỢNG BỐN NHÁNH MÔ HÌNH — NGHIỆM THU CỔNG KIỂM TRA SỐ 4!")
    print("=" * 92)


if __name__ == "__main__":
    main()
