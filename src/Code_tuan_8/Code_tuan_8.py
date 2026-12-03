#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HỌC PHẦN: PHƯƠNG PHÁP THỐNG KÊ DỮ LIỆU Y SINH — ĐẠI HỌC BÁCH KHOA HÀ NỘI
ĐỀ TÀI: Ảnh hưởng của kỹ thuật cân bằng dữ liệu đến hiệu suất mô hình hồi quy logistic nhị phân
        trong dự đoán suy giảm thính lực trên dữ liệu Khảo sát Sức khỏe và Dinh dưỡng Quốc gia Hoa Kỳ 2015–2016
NHÓM THỰC HIỆN: Nhóm 2
GIẢNG VIÊN HƯỚNG DẪN: Tiến sĩ Trần Anh Vũ – Thạc sĩ Hoàng Quang Huy

TỆP MÃ NGUỒN: Code_tuan_8.py
MÔ TẢ: Mã nguồn Báo cáo tiến độ tuần 8 (tương ứng nội dung tuần 5 của kế hoạch đồ án gốc sau khi dịch mốc tuần):
       1. Kiểm toán tính toàn vẹn tập huấn luyện (3.426 bản ghi) và tập kiểm tra độc lập (856 bản ghi).
       2. Phân tích cơ chế khuyết dữ liệu chỉ số khối cơ thể và điền khuyết trung vị chỉ học từ tập huấn luyện.
       3. Chuẩn hóa điểm chuẩn các biến liên tục chỉ học tham số từ tập huấn luyện (chống rò rỉ thông tin).
       4. Thực nghiệm kỹ thuật sinh mẫu tổng hợp lớp thiểu số với năm láng giềng gần nhất (nội suy liên tục
          và biến thể bảo toàn phân loại giới tính), khảo sát độ nhạy theo số láng giềng và kiểm định chất lượng hình học – sinh lý.
       5. Thiết lập hệ thống trọng số lớp nghịch đảo tần suất cho học nhạy chi phí, tính cỡ mẫu hiệu dụng
          và định lượng độ dịch chuyển hệ số chặn tiên nghiệm.
       6. Phân chia cố định năm khối kiểm chứng chéo phân tầng lồng trong tập huấn luyện và khóa sổ ba kịch bản
          dữ liệu huấn luyện cùng nhánh phân tích trường hợp đầy đủ để chuyển giao sang tuần 9.
"""

import os
import json
import argparse
import hashlib
import numpy as np
import pandas as pd
from scipy import stats
from scipy.spatial import cKDTree


SEED = 20261016


def compute_sha256(filepath: str) -> str:
    """Tính mã băm mật mã học SHA-256 để kiểm toán tính toàn vẹn tệp dữ liệu."""
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def compute_smd(x1: np.ndarray, x2: np.ndarray) -> float:
    """Tính độ chênh lệch trung bình chuẩn hóa giữa hai phân phối."""
    m1, m2 = float(np.mean(x1)), float(np.mean(x2))
    v1, v2 = float(np.var(x1, ddof=1)), float(np.var(x2, ddof=1))
    denom = np.sqrt(0.5 * (v1 + v2))
    return float((m1 - m2) / denom) if denom > 0 else 0.0


def generate_synthetic_minority(
    X_minority: np.ndarray,
    n_synthetic: int,
    k: int = 5,
    seed: int = SEED,
    preserve_binary_col: int = None,
):
    """
    Sinh mẫu nhân tạo cho lớp thiểu số bằng phép nội suy tuyến tính lồi giữa điểm gốc
    và một trong k láng giềng gần nhất trong không gian khoảng cách Euclid chuẩn hóa.
    Nếu preserve_binary_col được chỉ định, cột nhị phân đó được gán theo biểu quyết đa số
    của k láng giềng gần nhất thay vì nội suy số thực.
    """
    rng = np.random.default_rng(seed)
    n_min = len(X_minority)
    tree = cKDTree(X_minority)
    dists_all, nn_idx_all = tree.query(X_minority, k=k + 1)
    nn_idx = nn_idx_all[:, 1:]  # Loại bỏ chính điểm đang xét ở cột 0

    base_indices = rng.integers(0, n_min, size=n_synthetic)
    neighbor_choices = rng.integers(0, k, size=n_synthetic)
    chosen_nn = nn_idx[base_indices, neighbor_choices]
    u = rng.uniform(0.0, 1.0, size=(n_synthetic, 1))

    X_syn = X_minority[base_indices] + u * (X_minority[chosen_nn] - X_minority[base_indices])

    if preserve_binary_col is not None:
        cat_neighbors = X_minority[nn_idx[base_indices], preserve_binary_col]
        majority_vote = (np.mean(cat_neighbors, axis=1) >= 0.5).astype(float)
        X_syn[:, preserve_binary_col] = majority_vote

    # Tính khoảng cách Euclid từ mỗi điểm nhân tạo tới điểm thực gần nhất trong lớp thiểu số
    nearest_real_dist, nearest_real_idx = tree.query(X_syn, k=1)
    pair_span_dist = np.linalg.norm(X_minority[chosen_nn] - X_minority[base_indices], axis=1)

    meta = {
        "base_indices": base_indices,
        "chosen_nn": chosen_nn,
        "u": u.ravel(),
        "nearest_real_dist": nearest_real_dist,
        "nearest_real_idx": nearest_real_idx,
        "pair_span_dist": pair_span_dist,
        "real_nn1_dist": dists_all[:, 1],
        "real_nnk_dist": dists_all[:, k],
    }
    return X_syn, meta


def assign_stratified_kfold(y: np.ndarray, n_splits: int = 5, seed: int = SEED) -> np.ndarray:
    """Gán nhãn khối kiểm chứng chéo phân tầng cố định từ 1 đến n_splits chỉ trong tập huấn luyện."""
    rng = np.random.default_rng(seed)
    folds = np.zeros(len(y), dtype=int)
    for cls_val in [0, 1]:
        cls_idx = np.where(y == cls_val)[0]
        perm = rng.permutation(cls_idx)
        for i, idx in enumerate(perm):
            folds[idx] = (i % n_splits) + 1
    return folds


def parse_arguments():
    """Xử lý tham số dòng lệnh."""
    parser = argparse.ArgumentParser(
        description="Chương trình điền khuyết, chuẩn hóa chống rò rỉ và cân bằng dữ liệu Báo cáo tiến độ tuần 8"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="ket_qua_tuan_8",
        help="Thư mục xuất các tệp kết quả (mặc định: ket_qua_tuan_8)",
    )
    parser.add_argument(
        "--data_dir",
        type=str,
        default="du_lieu",
        help="Thư mục chứa tập huấn luyện và tập kiểm tra đầu vào (mặc định: du_lieu)",
    )
    return parser.parse_args()


def main():
    args = parse_arguments()
    script_dir = os.path.dirname(os.path.abspath(__file__))

    data_dir = args.data_dir if os.path.isabs(args.data_dir) else os.path.join(script_dir, args.data_dir)
    out_dir = args.output if os.path.isabs(args.output) else os.path.join(script_dir, args.output)
    os.makedirs(out_dir, exist_ok=True)

    print("=" * 88)
    print("  BÁO CÁO TIẾN ĐỘ TUẦN 8 — ĐIỀN KHUYẾT, CHUẨN HÓA CHỐNG RÒ RỈ VÀ CÂN BẰNG DỮ LIỆU")
    print("=" * 88)
    print(f"[*] Thư mục dữ liệu nguồn : {data_dir}")
    print(f"[*] Thư mục xuất kết quả  : {out_dir}")

    # =========================================================================
    # BƯỚC 1: KIỂM TOÁN DỮ LIỆU ĐẦU VÀO ĐÃ CHIA TẬP TỪ TUẦN 7 (Slide 5)
    # =========================================================================
    print("\n--- BƯỚC 1: KIỂM TOÁN TÍNH TOÀN VẸN TẬP HUẤN LUYỆN VÀ TẬP KIỂM TRA (Slide 5) ---")
    tr_xlsx = os.path.join(data_dir, "train_data_tuan4.xlsx")
    tr_csv = os.path.join(data_dir, "train_data_tuan4.csv")
    te_xlsx = os.path.join(data_dir, "test_data_tuan4.xlsx")
    te_csv = os.path.join(data_dir, "test_data_tuan4.csv")

    if os.path.exists(tr_xlsx) and os.path.exists(te_xlsx):
        train_df = pd.read_excel(tr_xlsx)
        test_df = pd.read_excel(te_xlsx)
        tr_src, te_src = tr_xlsx, te_xlsx
    elif os.path.exists(tr_csv) and os.path.exists(te_csv):
        train_df = pd.read_csv(tr_csv)
        test_df = pd.read_csv(te_csv)
        tr_src, te_src = tr_csv, te_csv
    else:
        raise FileNotFoundError(f"Không tìm thấy tệp dữ liệu huấn luyện và kiểm tra tại {data_dir}")

    sha_train_in = compute_sha256(tr_src)
    sha_test_in = compute_sha256(te_src)
    print(f"  + Tệp huấn luyện nguồn : {os.path.basename(tr_src)} (SHA-256: {sha_train_in[:16]}...)")
    print(f"  + Tệp kiểm tra nguồn   : {os.path.basename(te_src)} (SHA-256: {sha_test_in[:16]}...)")

    # Kiểm định bất biến đầu vào
    assert len(train_df) == 3426, f"Tập huấn luyện phải có đúng 3.426 bản ghi (thực tế: {len(train_df)})"
    assert len(test_df) == 856, f"Tập kiểm tra phải có đúng 856 bản ghi (thực tế: {len(test_df)})"
    assert len(set(train_df["SEQN"]).intersection(set(test_df["SEQN"]))) == 0, "Vi phạm độc lập mã định danh giữa hai tập!"

    n_tr = len(train_df)
    n0_tr = int((train_df["Y"] == 0).sum())
    n1_tr = int((train_df["Y"] == 1).sum())
    n_te = len(test_df)
    n0_te = int((test_df["Y"] == 0).sum())
    n1_te = int((test_df["Y"] == 1).sum())

    assert n0_tr == 3140 and n1_tr == 286, "Sai lệch phân bố nhãn lớp trên tập huấn luyện!"
    assert n0_te == 785 and n1_te == 71, "Sai lệch phân bố nhãn lớp trên tập kiểm tra!"

    miss_bmi_tr = int(train_df["BMXBMI"].isna().sum())
    miss_bmi_te = int(test_df["BMXBMI"].isna().sum())
    assert miss_bmi_tr == 19 and miss_bmi_te == 4, "Sai lệch số bản ghi khuyết chỉ số khối cơ thể!"

    ir_train = n0_tr / n1_tr
    ir_test = n0_te / n1_te
    pi_train = n1_tr / n_tr
    print(f"  + Tập huấn luyện: {n_tr:,d} ca (Không bệnh: {n0_tr:,d} [91,65%]; Suy giảm thính lực: {n1_tr:,d} [8,35%]; tỷ số mất cân bằng: {ir_train:.2f}:1; khuyết chỉ số khối cơ thể: {miss_bmi_tr} ca)")
    print(f"  + Tập kiểm tra  : {n_te:,d} ca (Không bệnh: {n0_te:,d} [91,71%]; Suy giảm thính lực: {n1_te:,d} [8,29%]; tỷ số mất cân bằng: {ir_test:.2f}:1; khuyết chỉ số khối cơ thể: {miss_bmi_te} ca)")

    # =========================================================================
    # BƯỚC 2: KIỂM ĐỊNH CƠ CHẾ KHUYẾT VÀ ĐIỀN TRUNG VỊ CHỐNG RÒ RỈ (Slides 6–7)
    # =========================================================================
    print("\n--- BƯỚC 2: PHÂN TÍCH CƠ CHẾ KHUYẾT VÀ ĐIỀN KHUYẾT TRUNG VỊ TỪ TẬP HUẤN LUYỆN (Slides 6–7) ---")
    tr_miss_mask = train_df["BMXBMI"].isna()
    df_tr_miss = train_df[tr_miss_mask]
    df_tr_obs = train_df[~tr_miss_mask]

    # Kiểm định sự khác biệt giữa nhóm khuyết (19 ca) và nhóm đủ dữ liệu (3.407 ca) trên tập huấn luyện
    u_age_miss, p_age_miss = stats.mannwhitneyu(df_tr_miss["RIDAGEYR"], df_tr_obs["RIDAGEYR"], alternative="two-sided")
    u_pta_miss, p_pta_miss = stats.mannwhitneyu(df_tr_miss["PTA4_Better"], df_tr_obs["PTA4_Better"], alternative="two-sided")
    tab_sex_miss = [
        [int((df_tr_miss["Male"] == 1).sum()), int((df_tr_miss["Male"] == 0).sum())],
        [int((df_tr_obs["Male"] == 1).sum()), int((df_tr_obs["Male"] == 0).sum())],
    ]
    _, p_sex_miss = stats.fisher_exact(tab_sex_miss)
    tab_y_miss = [
        [int((df_tr_miss["Y"] == 1).sum()), int((df_tr_miss["Y"] == 0).sum())],
        [int((df_tr_obs["Y"] == 1).sum()), int((df_tr_obs["Y"] == 0).sum())],
    ]
    _, p_y_miss = stats.fisher_exact(tab_y_miss)

    print(f"  + Nhóm khuyết chỉ số khối cơ thể trên tập huấn luyện (n = {len(df_tr_miss)}):")
    print(f"    - Tuổi trung bình: {df_tr_miss['RIDAGEYR'].mean():.2f} so với {df_tr_obs['RIDAGEYR'].mean():.2f} năm (kiểm định Mann-Whitney p = {p_age_miss:.4f})")
    print(f"    - Tỷ lệ nam giới : {df_tr_miss['Male'].mean()*100:.2f}% so với {df_tr_obs['Male'].mean()*100:.2f}% (kiểm định chính xác Fisher p = {p_sex_miss:.4f})")
    print(f"    - Tỷ lệ có bệnh  : {df_tr_miss['Y'].mean()*100:.2f}% ({int(df_tr_miss['Y'].sum())}/{len(df_tr_miss)}) so với {df_tr_obs['Y'].mean()*100:.2f}% (kiểm định chính xác Fisher p = {p_y_miss:.4f})")

    # Ước lượng trung vị CHỈ TRÊN TẬP HUẤN LUYỆN (n = 3.407 ca có giá trị thực)
    bmi_median_train = float(df_tr_obs["BMXBMI"].median())
    bmi_mean_obs_train = float(df_tr_obs["BMXBMI"].mean())
    bmi_skew_obs_train = float(stats.skew(df_tr_obs["BMXBMI"], bias=False))

    train_proc = train_df.copy()
    test_proc = test_df.copy()
    train_proc["Co_khuyet_chi_so_khoi_co_the"] = tr_miss_mask.astype(int)
    test_proc["Co_khuyet_chi_so_khoi_co_the"] = test_df["BMXBMI"].isna().astype(int)

    train_proc["BMXBMI_Imputed"] = train_proc["BMXBMI"].fillna(bmi_median_train)
    test_proc["BMXBMI_Imputed"] = test_proc["BMXBMI"].fillna(bmi_median_train)

    assert train_proc["BMXBMI_Imputed"].isna().sum() == 0
    assert test_proc["BMXBMI_Imputed"].isna().sum() == 0

    print(f"  + Độ lệch phân phối chỉ số khối cơ thể tập huấn luyện: {bmi_skew_obs_train:.4f} (lệch phải -> chọn trung vị thay vì trung bình)")
    print(f"  + Trung vị chỉ số khối cơ thể học từ tập huấn luyện : {bmi_median_train:.2f} kg/m² (trung bình quan sát: {bmi_mean_obs_train:.2f} kg/m²)")
    print(f"  + Đã điền khuyết {miss_bmi_tr} bản ghi tập huấn luyện và {miss_bmi_te} bản ghi tập kiểm tra bằng cùng mốc {bmi_median_train:.2f} kg/m².")

    # =========================================================================
    # BƯỚC 3: CHUẨN HÓA ĐIỂM CHUẨN CHỐNG RÒ RỈ DỮ LIỆU (Slide 8)
    # =========================================================================
    print("\n--- BƯỚC 3: CHUẨN HÓA ĐIỂM CHUẨN CÁC BIẾN LIÊN TỤC TỪ TẬP HUẤN LUYỆN (Slide 8) ---")
    age_mean_train = float(train_proc["RIDAGEYR"].mean())
    age_sd_train = float(train_proc["RIDAGEYR"].std(ddof=0))
    age_sd_sample_train = float(train_proc["RIDAGEYR"].std(ddof=1))

    bmi_mean_train = float(train_proc["BMXBMI_Imputed"].mean())
    bmi_sd_train = float(train_proc["BMXBMI_Imputed"].std(ddof=0))
    bmi_sd_sample_train = float(train_proc["BMXBMI_Imputed"].std(ddof=1))

    train_proc["Z_Age"] = (train_proc["RIDAGEYR"] - age_mean_train) / age_sd_train
    train_proc["Z_BMI"] = (train_proc["BMXBMI_Imputed"] - bmi_mean_train) / bmi_sd_train

    test_proc["Z_Age"] = (test_proc["RIDAGEYR"] - age_mean_train) / age_sd_train
    test_proc["Z_BMI"] = (test_proc["BMXBMI_Imputed"] - bmi_mean_train) / bmi_sd_train

    assert abs(float(train_proc["Z_Age"].mean())) < 1e-12
    assert abs(float(train_proc["Z_Age"].std(ddof=0)) - 1.0) < 1e-12
    assert abs(float(train_proc["Z_BMI"].mean())) < 1e-12
    assert abs(float(train_proc["Z_BMI"].std(ddof=0)) - 1.0) < 1e-12

    print(f"  + Tham số chuẩn hóa Tuổi (học từ tập huấn luyện): trung bình = {age_mean_train:.4f} năm | độ lệch chuẩn = {age_sd_train:.4f} năm")
    print(f"  + Tham số chuẩn hóa Chỉ số khối cơ thể          : trung bình = {bmi_mean_train:.4f} kg/m² | độ lệch chuẩn = {bmi_sd_train:.4f} kg/m²")
    print(f"  + Kiểm tra tập kiểm tra sau biến đổi độc lập    : trung bình Z_Age = {test_proc['Z_Age'].mean():.4f} (độ lệch chuẩn = {test_proc['Z_Age'].std(ddof=0):.4f}); trung bình Z_BMI = {test_proc['Z_BMI'].mean():.4f} (độ lệch chuẩn = {test_proc['Z_BMI'].std(ddof=0):.4f})")

    # Chuẩn bị nhánh phân tích trường hợp đầy đủ (loại bỏ 19 ca khuyết tập huấn luyện và 4 ca khuyết tập kiểm tra)
    cc_train_df = train_proc[train_proc["Co_khuyet_chi_so_khoi_co_the"] == 0].copy().reset_index(drop=True)
    cc_test_df = test_proc[test_proc["Co_khuyet_chi_so_khoi_co_the"] == 0].copy().reset_index(drop=True)
    assert len(cc_train_df) == 3407 and len(cc_test_df) == 852

    # Gán nhãn năm khối kiểm chứng chéo phân tầng cố định trong tập huấn luyện
    train_proc["Khoi_kiem_chung_cheo"] = assign_stratified_kfold(train_proc["Y"].to_numpy(dtype=int), n_splits=5, seed=SEED)

    # =========================================================================
    # BƯỚC 4: THỰC NGHIỆM SINH MẪU TỔNG HỢP LỚP THIỂU SỐ VÀ KIỂM ĐỊNH CHẤT LƯỢNG (Slides 9–14)
    # =========================================================================
    print("\n--- BƯỚC 4: SINH MẪU TỔNG HỢP LỚP THIỂU SỐ (k = 5) VÀ KIỂM ĐỊNH HÌNH HỌC – SINH LÝ (Slides 9–14) ---")
    X_train_mat = train_proc[["Z_Age", "Male", "Z_BMI"]].to_numpy(dtype=float)
    y_train_vec = train_proc["Y"].to_numpy(dtype=int)

    X_maj = X_train_mat[y_train_vec == 0]
    X_min = X_train_mat[y_train_vec == 1]
    n_syn = len(X_maj) - len(X_min)
    assert n_syn == 2854

    # Kịch bản 2A: Nội suy tuyến tính liên tục trên cả ba chiều đặc trưng (k = 5)
    X_syn_cont, meta_cont = generate_synthetic_minority(X_min, n_syn, k=5, seed=SEED, preserve_binary_col=None)

    # Kịch bản 2B: Nội suy liên tục cho biến định lượng kết hợp biểu quyết đa số bảo toàn biến nhị phân Giới tính (k = 5)
    X_syn_cat, meta_cat = generate_synthetic_minority(X_min, n_syn, k=5, seed=SEED, preserve_binary_col=1)

    # Giải chuẩn hóa về đơn vị lâm sàng thực để kiểm định miền giá trị sinh lý
    age_min_real = X_min[:, 0] * age_sd_train + age_mean_train
    bmi_min_real = X_min[:, 2] * bmi_sd_train + bmi_mean_train
    sex_min_real = X_min[:, 1]

    age_syn_cont = X_syn_cont[:, 0] * age_sd_train + age_mean_train
    bmi_syn_cont = X_syn_cont[:, 2] * bmi_sd_train + bmi_mean_train
    sex_syn_cont = X_syn_cont[:, 1]

    age_syn_cat = X_syn_cat[:, 0] * age_sd_train + age_mean_train
    bmi_syn_cat = X_syn_cat[:, 2] * bmi_sd_train + bmi_mean_train
    sex_syn_cat = X_syn_cat[:, 1]

    # Kiểm định miền sinh lý
    assert float(age_syn_cont.min()) >= 20.0 and float(age_syn_cont.max()) <= 69.0, "Tuổi mẫu nhân tạo vượt ngưỡng nghiên cứu!"
    assert float(bmi_syn_cont.min()) >= float(bmi_min_real.min()) - 1e-9
    assert float(bmi_syn_cont.max()) <= float(bmi_min_real.max()) + 1e-9
    assert set(np.unique(sex_syn_cat)).issubset({0.0, 1.0}), "Biến giới tính ở kịch bản bảo toàn phân loại phải thuần nhị phân!"

    n_fractional_sex = int(np.sum((sex_syn_cont > 0.0) & (sex_syn_cont < 1.0)))
    pct_fractional_sex = n_fractional_sex / n_syn * 100.0
    n_pure_female_cont = int(np.sum(sex_syn_cont == 0.0))
    n_pure_male_cont = int(np.sum(sex_syn_cont == 1.0))
    pct_male_real_min = float(np.mean(sex_min_real) * 100.0)
    pct_male_syn_cat = float(np.mean(sex_syn_cat) * 100.0)

    smd_age_syn = compute_smd(age_syn_cont, age_min_real)
    smd_bmi_syn = compute_smd(bmi_syn_cont, bmi_min_real)
    sd_ratio_age = float(np.std(age_syn_cont, ddof=1) / np.std(age_min_real, ddof=1))
    sd_ratio_bmi = float(np.std(bmi_syn_cont, ddof=1) / np.std(bmi_min_real, ddof=1))
    ks_age_stat, ks_age_p = stats.ks_2samp(age_min_real, age_syn_cont)
    ks_bmi_stat, ks_bmi_p = stats.ks_2samp(bmi_min_real, bmi_syn_cont)

    print(f"  + Đã sinh {n_syn:,d} bản ghi nhân tạo lớp có bệnh -> Tổng quy mô tập huấn luyện cân bằng: {len(X_train_mat) + n_syn:,d} ca (3.140 : 3.140, tỷ lệ 1:1)")
    print(f"  + Kiểm định miền sinh lý mẫu nhân tạo:")
    print(f"    - Tuổi nhân tạo             : [{age_syn_cont.min():.2f}, {age_syn_cont.max():.2f}] năm | Trung bình = {age_syn_cont.mean():.2f} ± {age_syn_cont.std(ddof=1):.2f} (gốc: {age_min_real.mean():.2f} ± {age_min_real.std(ddof=1):.2f}; độ chênh lệch chuẩn hóa = {smd_age_syn:+.4f}; tỷ số độ lệch chuẩn = {sd_ratio_age:.4f})")
    print(f"    - Chỉ số khối cơ thể nhân tạo: [{bmi_syn_cont.min():.2f}, {bmi_syn_cont.max():.2f}] kg/m² | Trung bình = {bmi_syn_cont.mean():.2f} ± {bmi_syn_cont.std(ddof=1):.2f} (gốc: {bmi_min_real.mean():.2f} ± {bmi_min_real.std(ddof=1):.2f}; độ chênh lệch chuẩn hóa = {smd_bmi_syn:+.4f}; tỷ số độ lệch chuẩn = {sd_ratio_bmi:.4f})")
    print(f"  + Kiểm định biến nhị phân Giới tính:")
    print(f"    - Nội suy tuyến tính thông thường sinh ra {n_fractional_sex:,d}/{n_syn:,d} điểm ({pct_fractional_sex:.2f}%) mang giá trị giới tính lai (0 < Giới tính < 1).")
    print(f"    - Biến thể bảo toàn phân loại giữ nguyên 100% giá trị nhị phân {{0, 1}}, tỷ lệ nam giới = {pct_male_syn_cat:.2f}% (lớp có bệnh gốc: {pct_male_real_min:.2f}%).")
    print(f"  + Khoảng cách Euclid tới điểm thực gần nhất: trung vị = {np.median(meta_cont['nearest_real_dist']):.4f} (khoảng tứ phân vị: {np.percentile(meta_cont['nearest_real_dist'], 25):.4f} – {np.percentile(meta_cont['nearest_real_dist'], 75):.4f})")

    # Khảo sát độ nhạy tham số láng giềng k in {3, 5, 7, 10}
    k_sensitivity_rows = []
    for k_val in [3, 5, 7, 10]:
        X_s_k, meta_k = generate_synthetic_minority(X_min, n_syn, k=k_val, seed=SEED, preserve_binary_col=None)
        X_s_k_cat, _ = generate_synthetic_minority(X_min, n_syn, k=k_val, seed=SEED, preserve_binary_col=1)
        age_k = X_s_k[:, 0] * age_sd_train + age_mean_train
        bmi_k = X_s_k[:, 2] * bmi_sd_train + bmi_mean_train
        frac_k = int(np.sum((X_s_k[:, 1] > 0.0) & (X_s_k[:, 1] < 1.0)))
        k_sensitivity_rows.append({
            "So_lang_gieng_k": k_val,
            "Tuoi_trung_binh_nhan_tao": round(float(age_k.mean()), 3),
            "Tuoi_do_lech_chuan_nhan_tao": round(float(age_k.std(ddof=1)), 3),
            "Ty_so_bao_toan_do_lech_chuan_Tuoi": round(float(age_k.std(ddof=1) / age_min_real.std(ddof=1)), 4),
            "Chi_so_khoi_trung_binh_nhan_tao": round(float(bmi_k.mean()), 3),
            "Chi_so_khoi_do_lech_chuan_nhan_tao": round(float(bmi_k.std(ddof=1)), 3),
            "Ty_so_bao_toan_do_lech_chuan_Chi_so_khoi": round(float(bmi_k.std(ddof=1) / bmi_min_real.std(ddof=1)), 4),
            "Ty_le_gioi_tinh_lai_noi_suy_phan_tram": round(frac_k / n_syn * 100.0, 2),
            "Ty_le_nam_bao_toan_phan_loai_phan_tram": round(float(X_s_k_cat[:, 1].mean() * 100.0), 2),
            "Khoang_cach_lang_gieng_trung_vi": round(float(np.median(meta_k["nearest_real_dist"])), 4),
        })

    # Đóng gói hai bảng dữ liệu huấn luyện cân bằng (N = 6.280)
    def build_balanced_dataframe(X_syn_arr: np.ndarray, variant_label: str) -> pd.DataFrame:
        base_cols = pd.DataFrame({
            "SEQN": train_proc["SEQN"].to_numpy(dtype=int),
            "Nguon_ban_ghi": "Du_lieu_thuc",
            "Kich_ban": variant_label,
            "RIDAGEYR": train_proc["RIDAGEYR"].to_numpy(dtype=float),
            "Male": train_proc["Male"].to_numpy(dtype=float),
            "BMXBMI_Imputed": train_proc["BMXBMI_Imputed"].to_numpy(dtype=float),
            "Z_Age": train_proc["Z_Age"].to_numpy(dtype=float),
            "Z_BMI": train_proc["Z_BMI"].to_numpy(dtype=float),
            "Y": train_proc["Y"].to_numpy(dtype=int),
        })
        syn_ids = np.arange(900001, 900001 + len(X_syn_arr), dtype=int)
        syn_cols = pd.DataFrame({
            "SEQN": syn_ids,
            "Nguon_ban_ghi": "Mau_nhan_tao_lop_thieu_so",
            "Kich_ban": variant_label,
            "RIDAGEYR": np.round(X_syn_arr[:, 0] * age_sd_train + age_mean_train, 4),
            "Male": np.round(X_syn_arr[:, 1], 4),
            "BMXBMI_Imputed": np.round(X_syn_arr[:, 2] * bmi_sd_train + bmi_mean_train, 4),
            "Z_Age": X_syn_arr[:, 0],
            "Z_BMI": X_syn_arr[:, 2],
            "Y": np.ones(len(X_syn_arr), dtype=int),
        })
        out_df = pd.concat([base_cols, syn_cols], ignore_index=True)
        assert len(out_df) == 6280
        assert int((out_df["Y"] == 0).sum()) == 3140 and int((out_df["Y"] == 1).sum()) == 3140
        return out_df

    df_bal_cont = build_balanced_dataframe(X_syn_cont, "Sinh_mau_tong_hop_noi_suy_lien_tuc_k5")
    df_bal_cat = build_balanced_dataframe(X_syn_cat, "Sinh_mau_tong_hop_bao_toan_gioi_tinh_k5")

    # =========================================================================
    # BƯỚC 5: THIẾT LẬP TRỌNG SỐ LỚP NGHỊCH ĐẢO TẦN SUẤT & ĐỘ DỊCH HỆ SỐ CHẶN (Slides 15–19)
    # =========================================================================
    print("\n--- BƯỚC 5: TRỌNG SỐ LỚP NGHỊCH ĐẢO TẦN SUẤT VÀ CỠ MẪU HIỆU DỤNG (Slides 15–19) ---")
    w0 = n_tr / (2.0 * n0_tr)
    w1 = n_tr / (2.0 * n1_tr)
    weight_ratio = w1 / w0
    train_proc["Trong_so_lop_can_bang"] = np.where(train_proc["Y"] == 1, w1, w0)

    sum_w = float(train_proc["Trong_so_lop_can_bang"].sum())
    sum_w_sq = float(np.sum(train_proc["Trong_so_lop_can_bang"] ** 2))
    ess_weighted = (sum_w ** 2) / sum_w_sq
    ess_ratio_pct = ess_weighted / n_tr * 100.0
    prior_log_odds_shift = float(np.log((0.5 / 0.5) / (pi_train / (1.0 - pi_train))))
    bayes_optimal_threshold = pi_train

    assert abs(sum_w - n_tr) < 1e-9, "Tổng trọng số lớp phải bảo toàn đúng cỡ mẫu huấn luyện 3.426!"
    assert abs(n0_tr * w0 - n1_tr * w1) < 1e-9, "Tổng trọng số hai lớp phải cân bằng tuyệt đối 1.713 : 1.713!"

    print(f"  + Trọng số lớp không bệnh (Y = 0)        : w0 = {w0:.6f} (Tổng trọng số lớp 0 = {n0_tr * w0:.1f})")
    print(f"  + Trọng số lớp suy giảm thính lực (Y = 1): w1 = {w1:.6f} (Tổng trọng số lớp 1 = {n1_tr * w1:.1f})")
    print(f"  + Tỷ số phạt sai số âm tính giả / dương tính giả: w1 / w0 = {weight_ratio:.4f}")
    print(f"  + Cỡ mẫu hiệu dụng theo công thức Kish   : {ess_weighted:.2f} / {n_tr:,d} ({ess_ratio_pct:.2f}% quy mô mẫu danh nghĩa)")
    print(f"  + Độ dịch chuyển hệ số chặn lý thuyết khi cân bằng tiên nghiệm 1:1: +{prior_log_odds_shift:.4f} đơn vị log-odds (ngưỡng quyết định Bayes tương đương trên mô hình gốc = {bayes_optimal_threshold:.5f})")

    # Kiểm tra phân bố 5 khối kiểm chứng chéo phân tầng lồng trong tập huấn luyện
    cv_fold_rows = []
    for f_id in range(1, 6):
        sub = train_proc[train_proc["Khoi_kiem_chung_cheo"] == f_id]
        n_f = len(sub)
        n1_f = int((sub["Y"] == 1).sum())
        n0_f = int((sub["Y"] == 0).sum())
        cv_fold_rows.append({
            "Khoi_kiem_chung": f"Khối {f_id}",
            "Tong_so_ca": n_f,
            "So_ca_khong_benh": n0_f,
            "So_ca_suy_giam_thinh_luc": n1_f,
            "Ty_le_co_benh_phan_tram": round(n1_f / n_f * 100.0, 2),
            "Ty_so_mat_can_bang": round(n0_f / n1_f, 2),
        })

    # =========================================================================
    # BƯỚC 6: TỔNG HỢP BẢNG BIỂU VÀ XUẤT TỆP DỮ LIỆU KHÓA SỔ CỔNG SỐ 3 (Slides 16, 24–28)
    # =========================================================================
    print("\n--- BƯỚC 6: XUẤT BẢNG THỐNG KÊ, TỆP DỮ LIỆU EXCEL/CSV VÀ HỒ SƠ MÃ BĂM SHA-256 ---")

    # Bảng 1: Tham số điền khuyết và chuẩn hóa chỉ học từ tập huấn luyện
    df_params = pd.DataFrame([
        {
            "Bien_so": "Chỉ số khối cơ thể (khâu điền khuyết)",
            "Vai_tro": "Điền khuyết giá trị thiếu",
            "Nguon_uoc_luong": "Chỉ tập huấn luyện (3.407 ca có giá trị)",
            "Tham_so_chinh": f"Trung vị = {bmi_median_train:.2f} kg/m²",
            "Tham_so_phu": f"Trung bình quan sát = {bmi_mean_obs_train:.2f} kg/m²; Độ lệch = {bmi_skew_obs_train:.3f}",
            "Ap_dung_tap_huan_luyen": "Điền 19 bản ghi khuyết (0,55%)",
            "Ap_dung_tap_kiem_tra": "Điền 4 bản ghi khuyết (0,47%)",
        },
        {
            "Bien_so": "Tuổi (năm)",
            "Vai_tro": "Chuẩn hóa điểm chuẩn liên tục",
            "Nguon_uoc_luong": "Chỉ tập huấn luyện (3.426 ca)",
            "Tham_so_chinh": f"Trung bình = {age_mean_train:.4f} năm",
            "Tham_so_phu": f"Độ lệch chuẩn = {age_sd_train:.4f} năm",
            "Ap_dung_tap_huan_luyen": "Trung bình = 0,0000; Độ lệch chuẩn = 1,0000",
            "Ap_dung_tap_kiem_tra": f"Trung bình = {test_proc['Z_Age'].mean():.4f}; Độ lệch chuẩn = {test_proc['Z_Age'].std(ddof=0):.4f}",
        },
        {
            "Bien_so": "Chỉ số khối cơ thể sau điền khuyết (kg/m²)",
            "Vai_tro": "Chuẩn hóa điểm chuẩn liên tục",
            "Nguon_uoc_luong": "Chỉ tập huấn luyện (3.426 ca)",
            "Tham_so_chinh": f"Trung bình = {bmi_mean_train:.4f} kg/m²",
            "Tham_so_phu": f"Độ lệch chuẩn = {bmi_sd_train:.4f} kg/m²",
            "Ap_dung_tap_huan_luyen": "Trung bình = 0,0000; Độ lệch chuẩn = 1,0000",
            "Ap_dung_tap_kiem_tra": f"Trung bình = {test_proc['Z_BMI'].mean():.4f}; Độ lệch chuẩn = {test_proc['Z_BMI'].std(ddof=0):.4f}",
        },
        {
            "Bien_so": "Giới tính nam (1 = Nam, 0 = Nữ)",
            "Vai_tro": "Giữ nguyên mã hóa nhị phân gốc",
            "Nguon_uoc_luong": "Không biến đổi tỷ lệ",
            "Tham_so_chinh": f"Tỷ lệ nam tập huấn luyện = {train_proc['Male'].mean()*100:.2f}%",
            "Tham_so_phu": "Bảo toàn ý nghĩa tỷ số chênh nam so với nữ",
            "Ap_dung_tap_huan_luyen": "Giá trị thuộc {0; 1}",
            "Ap_dung_tap_kiem_tra": f"Tỷ lệ nam tập kiểm tra = {test_proc['Male'].mean()*100:.2f}%",
        },
    ])

    # Bảng 2: Kiểm định chất lượng phân phối lớp có bệnh gốc (286 ca) và mẫu nhân tạo (2.854 ca)
    df_quality = pd.DataFrame([
        {
            "Dac_trung": "Tuổi (năm)",
            "Trung_binh_goc_286_ca": round(float(age_min_real.mean()), 2),
            "Do_lech_chuan_goc": round(float(age_min_real.std(ddof=1)), 2),
            "Trung_vi_goc": round(float(np.median(age_min_real)), 2),
            "Khoang_tu_phan_vi_goc": round(float(np.percentile(age_min_real, 75) - np.percentile(age_min_real, 25)), 2),
            "Trung_binh_nhan_tao_2854_ca": round(float(age_syn_cont.mean()), 2),
            "Do_lech_chuan_nhan_tao": round(float(age_syn_cont.std(ddof=1)), 2),
            "Trung_vi_nhan_tao": round(float(np.median(age_syn_cont)), 2),
            "Khoang_tu_phan_vi_nhan_tao": round(float(np.percentile(age_syn_cont, 75) - np.percentile(age_syn_cont, 25)), 2),
            "Do_chenh_lech_trung_binh_chuan_hoa": round(smd_age_syn, 4),
            "Ty_so_do_lech_chuan": round(sd_ratio_age, 4),
            "Gia_tri_p_kiem_dinh_Kolmogorov_Smirnov": round(float(ks_age_p), 4),
        },
        {
            "Dac_trung": "Chỉ số khối cơ thể (kg/m²)",
            "Trung_binh_goc_286_ca": round(float(bmi_min_real.mean()), 2),
            "Do_lech_chuan_goc": round(float(bmi_min_real.std(ddof=1)), 2),
            "Trung_vi_goc": round(float(np.median(bmi_min_real)), 2),
            "Khoang_tu_phan_vi_goc": round(float(np.percentile(bmi_min_real, 75) - np.percentile(bmi_min_real, 25)), 2),
            "Trung_binh_nhan_tao_2854_ca": round(float(bmi_syn_cont.mean()), 2),
            "Do_lech_chuan_nhan_tao": round(float(bmi_syn_cont.std(ddof=1)), 2),
            "Trung_vi_nhan_tao": round(float(np.median(bmi_syn_cont)), 2),
            "Khoang_tu_phan_vi_nhan_tao": round(float(np.percentile(bmi_syn_cont, 75) - np.percentile(bmi_syn_cont, 25)), 2),
            "Do_chenh_lech_trung_binh_chuan_hoa": round(smd_bmi_syn, 4),
            "Ty_so_do_lech_chuan": round(sd_ratio_bmi, 4),
            "Gia_tri_p_kiem_dinh_Kolmogorov_Smirnov": round(float(ks_bmi_p), 4),
        },
    ])

    # Bảng 3: Đối chiếu tổng thể các kịch bản dữ liệu huấn luyện đã khóa sổ cho tuần 9
    df_scenarios = pd.DataFrame([
        {
            "Ma_kich_ban": "Kịch bản 1 (Đối chứng gốc)",
            "Phuong_phap_xu_ly_mat_can_bang": "Giữ nguyên phân bố tự nhiên, trọng số đồng nhất bằng 1",
            "Tong_co_mau_huan_luyen": 3426,
            "So_ca_khong_benh": 3140,
            "So_ca_suy_giam_thinh_luc": 286,
            "Ty_so_hai_lop_hieu_dung": "10,98 : 1",
            "So_ban_ghi_nhan_tao": 0,
            "Co_mau_hieu_dung_Kish": 3426.0,
            "Dac_diem_phuong_phap": "Bảo toàn xác suất tiên nghiệm thực tế nhưng dễ bỏ sót ca bệnh ở ngưỡng 0,50",
        },
        {
            "Ma_kich_ban": "Kịch bản 2A (Sinh mẫu tổng hợp liên tục)",
            "Phuong_phap_xu_ly_mat_can_bang": "Nội suy tuyến tính năm láng giềng gần nhất trên ba biến",
            "Tong_co_mau_huan_luyen": 6280,
            "So_ca_khong_benh": 3140,
            "So_ca_suy_giam_thinh_luc": 3140,
            "Ty_so_hai_lop_hieu_dung": "1,00 : 1",
            "So_ban_ghi_nhan_tao": 2854,
            "Co_mau_hieu_dung_Kish": 6280.0,
            "Dac_diem_phuong_phap": f"Cân bằng lớp 1:1 nhưng xuất hiện {n_fractional_sex} điểm giới tính lai ({pct_fractional_sex:.2f}%)",
        },
        {
            "Ma_kich_ban": "Kịch bản 2B (Sinh mẫu bảo toàn giới tính)",
            "Phuong_phap_xu_ly_mat_can_bang": "Nội suy biến liên tục kết hợp biểu quyết đa số cho biến giới tính",
            "Tong_co_mau_huan_luyen": 6280,
            "So_ca_khong_benh": 3140,
            "So_ca_suy_giam_thinh_luc": 3140,
            "Ty_so_hai_lop_hieu_dung": "1,00 : 1",
            "So_ban_ghi_nhan_tao": 2854,
            "Co_mau_hieu_dung_Kish": 6280.0,
            "Dac_diem_phuong_phap": "Cân bằng lớp 1:1 và bảo toàn tuyệt đối miền giá trị nhị phân {0; 1} của giới tính",
        },
        {
            "Ma_kich_ban": "Kịch bản 3 (Trọng số lớp nghịch đảo tần suất)",
            "Phuong_phap_xu_ly_mat_can_bang": f"Học nhạy chi phí trên dữ liệu thực (w0 = {w0:.4f}; w1 = {w1:.4f})",
            "Tong_co_mau_huan_luyen": 3426,
            "So_ca_khong_benh": 3140,
            "So_ca_suy_giam_thinh_luc": 286,
            "Ty_so_hai_lop_hieu_dung": "1,00 : 1 (theo tổng trọng số 1.713 : 1.713)",
            "So_ban_ghi_nhan_tao": 0,
            "Co_mau_hieu_dung_Kish": round(ess_weighted, 2),
            "Dac_diem_phuong_phap": "Không tạo điểm nhân tạo, bảo toàn hoàn toàn hiệp phương sai thực nghiệm gốc",
        },
        {
            "Ma_kich_ban": "Nhánh độ nhạy (Trường hợp đầy đủ)",
            "Phuong_phap_xu_ly_mat_can_bang": "Loại bỏ 19 ca khuyết chỉ số khối cơ thể ở tập huấn luyện và 4 ca ở tập kiểm tra",
            "Tong_co_mau_huan_luyen": 3407,
            "So_ca_khong_benh": int((cc_train_df["Y"] == 0).sum()),
            "So_ca_suy_giam_thinh_luc": int((cc_train_df["Y"] == 1).sum()),
            "Ty_so_hai_lop_hieu_dung": f"{(cc_train_df['Y'] == 0).sum() / (cc_train_df['Y'] == 1).sum():.2f} : 1",
            "So_ban_ghi_nhan_tao": 0,
            "Co_mau_hieu_dung_Kish": 3407.0,
            "Dac_diem_phuong_phap": "Dùng ở tuần 11 để kiểm chứng việc điền trung vị không làm sai lệch kết luận",
        },
    ])

    df_k_sens = pd.DataFrame(k_sensitivity_rows)
    df_cv_folds = pd.DataFrame(cv_fold_rows)

    # Xuất các bảng thống kê định dạng CSV
    df_params.to_csv(os.path.join(out_dir, "Bang_1_Tham_so_dien_khuyet_va_chuan_hoa_Tuan8.csv"), index=False, encoding="utf-8-sig")
    df_quality.to_csv(os.path.join(out_dir, "Bang_2_Kiem_dinh_chat_luong_mau_nhan_tao_Tuan8.csv"), index=False, encoding="utf-8-sig")
    df_scenarios.to_csv(os.path.join(out_dir, "Bang_3_Doi_chieu_cac_kich_ban_huan_luyen_Tuan8.csv"), index=False, encoding="utf-8-sig")
    df_k_sens.to_csv(os.path.join(out_dir, "Bang_4_Do_nhay_so_lang_gieng_k_Tuan8.csv"), index=False, encoding="utf-8-sig")
    df_cv_folds.to_csv(os.path.join(out_dir, "Bang_5_Phan_bo_nam_khoi_kiem_chung_cheo_Tuan8.csv"), index=False, encoding="utf-8-sig")

    # Xuất các bộ dữ liệu đã chuẩn hóa & cân bằng ra cả CSV và Excel (.xlsx)
    datasets_to_save = [
        ("train_chuan_hoa_goc_tuan8", train_proc),
        ("train_can_bang_tong_hop_tuan8", df_bal_cont),
        ("train_can_bang_bao_toan_gioi_tinh_tuan8", df_bal_cat),
        ("test_chuan_hoa_dong_bang_tuan8", test_proc),
        ("train_truong_hop_day_du_tuan8", cc_train_df),
        ("test_truong_hop_day_du_tuan8", cc_test_df),
    ]

    output_hashes = {}
    for base_name, df_obj in datasets_to_save:
        csv_p = os.path.join(out_dir, f"{base_name}.csv")
        xlsx_p = os.path.join(out_dir, f"{base_name}.xlsx")
        df_obj.to_csv(csv_p, index=False, encoding="utf-8-sig")
        df_obj.to_excel(xlsx_p, index=False)
        output_hashes[f"{base_name}.csv"] = compute_sha256(csv_p)
        output_hashes[f"{base_name}.xlsx"] = compute_sha256(xlsx_p)

    # Xuất sổ tính tổng hợp nhiều trang tính Excel
    summary_xlsx = os.path.join(out_dir, "Tong_hop_bang_bieu_Tuan8.xlsx")
    with pd.ExcelWriter(summary_xlsx, engine="openpyxl") as writer:
        df_params.to_excel(writer, sheet_name="1_Tham_so_chuan_hoa", index=False)
        df_quality.to_excel(writer, sheet_name="2_Chat_luong_mau_nhan_tao", index=False)
        df_scenarios.to_excel(writer, sheet_name="3_Kich_ban_huan_luyen", index=False)
        df_k_sens.to_excel(writer, sheet_name="4_Do_nhay_tham_so_k", index=False)
        df_cv_folds.to_excel(writer, sheet_name="5_Nam_khoi_kiem_chung_cheo", index=False)
    output_hashes["Tong_hop_bang_bieu_Tuan8.xlsx"] = compute_sha256(summary_xlsx)

    # Xuất hồ sơ kiểm định JSON
    audit_record = {
        "tuan_bao_cao": "Báo cáo tiến độ tuần 8 (nội dung cân bằng dữ liệu và chuẩn hóa chống rò rỉ)",
        "hat_giong_ngau_nhien": SEED,
        "kiem_toan_dau_vao": {
            "n_huan_luyen": n_tr,
            "n_huan_luyen_khong_benh": n0_tr,
            "n_huan_luyen_co_benh": n1_tr,
            "ty_le_co_benh_huan_luyen_phan_tram": round(pi_train * 100.0, 4),
            "ty_so_mat_can_bang_huan_luyen": round(ir_train, 4),
            "so_ca_khuyet_chi_so_khoi_huan_luyen": miss_bmi_tr,
            "n_kiem_tra": n_te,
            "n_kiem_tra_khong_benh": n0_te,
            "n_kiem_tra_co_benh": n1_te,
            "ty_le_co_benh_kiem_tra_phan_tram": round(n1_te / n_te * 100.0, 4),
            "ty_so_mat_can_bang_kiem_tra": round(ir_test, 4),
            "so_ca_khuyet_chi_so_khoi_kiem_tra": miss_bmi_te,
        },
        "kiem_dinh_co_che_khuyet_huan_luyen": {
            "tuoi_trung_binh_nhom_khuyet": round(float(df_tr_miss["RIDAGEYR"].mean()), 2),
            "tuoi_trung_binh_nhom_day_du": round(float(df_tr_obs["RIDAGEYR"].mean()), 2),
            "p_mann_whitney_tuoi": round(float(p_age_miss), 4),
            "p_mann_whitney_nguong_nghe": round(float(p_pta_miss), 4),
            "p_fisher_gioi_tinh": round(float(p_sex_miss), 4),
            "p_fisher_nhan_benh": round(float(p_y_miss), 4),
            "so_ca_co_benh_trong_19_ca_khuyet": int(df_tr_miss["Y"].sum()),
        },
        "tham_so_dien_khuyet_va_chuan_hoa_tu_tap_huan_luyen": {
            "trung_vi_chi_so_khoi_co_the_huan_luyen": round(bmi_median_train, 4),
            "trung_binh_chi_so_khoi_quan_sat_huan_luyen": round(bmi_mean_obs_train, 4),
            "do_lech_phan_phoi_chi_so_khoi": round(bmi_skew_obs_train, 4),
            "tuoi_trung_binh_huan_luyen": round(age_mean_train, 6),
            "tuoi_do_lech_chuan_huan_luyen": round(age_sd_train, 6),
            "tuoi_do_lech_chuan_mau_huan_luyen": round(age_sd_sample_train, 6),
            "chi_so_khoi_trung_binh_sau_dien_khuyet": round(bmi_mean_train, 6),
            "chi_so_khoi_do_lech_chuan_sau_dien_khuyet": round(bmi_sd_train, 6),
            "chi_so_khoi_do_lech_chuan_mau_sau_dien_khuyet": round(bmi_sd_sample_train, 6),
            "kiem_tra_z_tuoi_trung_binh_tap_kiem_tra": round(float(test_proc["Z_Age"].mean()), 6),
            "kiem_tra_z_tuoi_do_lech_chuan_tap_kiem_tra": round(float(test_proc["Z_Age"].std(ddof=0)), 6),
            "kiem_tra_z_chi_so_khoi_trung_binh_tap_kiem_tra": round(float(test_proc["Z_BMI"].mean()), 6),
            "kiem_tra_z_chi_so_khoi_do_lech_chuan_tap_kiem_tra": round(float(test_proc["Z_BMI"].std(ddof=0)), 6),
        },
        "sinh_mau_tong_hop_nam_lang_gieng": {
            "so_lang_gieng_k": 5,
            "so_mau_goc_lop_co_benh": int(len(X_min)),
            "so_mau_nhan_tao_sinh_moi": int(n_syn),
            "tong_co_mau_sau_can_bang": 6280,
            "tuoi_goc_trung_binh": round(float(age_min_real.mean()), 2),
            "tuoi_goc_do_lech_chuan": round(float(age_min_real.std(ddof=1)), 2),
            "tuoi_goc_trung_vi": round(float(np.median(age_min_real)), 2),
            "tuoi_goc_khoang_tu_phan_vi": round(float(np.percentile(age_min_real, 75) - np.percentile(age_min_real, 25)), 2),
            "tuoi_nhan_tao_trung_binh": round(float(age_syn_cont.mean()), 2),
            "tuoi_nhan_tao_do_lech_chuan": round(float(age_syn_cont.std(ddof=1)), 2),
            "tuoi_nhan_tao_trung_vi": round(float(np.median(age_syn_cont)), 2),
            "tuoi_nhan_tao_khoang_tu_phan_vi": round(float(np.percentile(age_syn_cont, 75) - np.percentile(age_syn_cont, 25)), 2),
            "tuoi_mien_gia_tri_nhan_tao": [round(float(age_syn_cont.min()), 2), round(float(age_syn_cont.max()), 2)],
            "tuoi_do_chenh_lech_trung_binh_chuan_hoa": round(smd_age_syn, 4),
            "tuoi_ty_so_do_lech_chuan": round(sd_ratio_age, 4),
            "tuoi_ks_stat": round(float(ks_age_stat), 4),
            "tuoi_ks_p": round(float(ks_age_p), 4),
            "chi_so_khoi_goc_trung_binh": round(float(bmi_min_real.mean()), 2),
            "chi_so_khoi_goc_do_lech_chuan": round(float(bmi_min_real.std(ddof=1)), 2),
            "chi_so_khoi_goc_trung_vi": round(float(np.median(bmi_min_real)), 2),
            "chi_so_khoi_goc_khoang_tu_phan_vi": round(float(np.percentile(bmi_min_real, 75) - np.percentile(bmi_min_real, 25)), 2),
            "chi_so_khoi_nhan_tao_trung_binh": round(float(bmi_syn_cont.mean()), 2),
            "chi_so_khoi_nhan_tao_do_lech_chuan": round(float(bmi_syn_cont.std(ddof=1)), 2),
            "chi_so_khoi_nhan_tao_trung_vi": round(float(np.median(bmi_syn_cont)), 2),
            "chi_so_khoi_nhan_tao_khoang_tu_phan_vi": round(float(np.percentile(bmi_syn_cont, 75) - np.percentile(bmi_syn_cont, 25)), 2),
            "chi_so_khoi_mien_gia_tri_nhan_tao": [round(float(bmi_syn_cont.min()), 2), round(float(bmi_syn_cont.max()), 2)],
            "chi_so_khoi_do_chenh_lech_trung_binh_chuan_hoa": round(smd_bmi_syn, 4),
            "chi_so_khoi_ty_so_do_lech_chuan": round(sd_ratio_bmi, 4),
            "chi_so_khoi_ks_stat": round(float(ks_bmi_stat), 4),
            "chi_so_khoi_ks_p": round(float(ks_bmi_p), 4),
            "so_diem_gioi_tinh_lai_noi_suy": n_fractional_sex,
            "ty_le_gioi_tinh_lai_noi_suy_phan_tram": round(pct_fractional_sex, 2),
            "so_diem_nu_thuan_noi_suy": n_pure_female_cont,
            "so_diem_nam_thuan_noi_suy": n_pure_male_cont,
            "ty_le_nam_goc_lop_co_benh_phan_tram": round(pct_male_real_min, 2),
            "ty_le_nam_bao_toan_phan_loai_phan_tram": round(pct_male_syn_cat, 2),
            "khoang_cach_euclid_trung_vi_toi_diem_thuc": round(float(np.median(meta_cont["nearest_real_dist"])), 4),
            "khoang_cach_euclid_q25_toi_diem_thuc": round(float(np.percentile(meta_cont["nearest_real_dist"], 25)), 4),
            "khoang_cach_euclid_q75_toi_diem_thuc": round(float(np.percentile(meta_cont["nearest_real_dist"], 75)), 4),
            "khoang_cach_euclid_max_toi_diem_thuc": round(float(np.max(meta_cont["nearest_real_dist"])), 4),
            "khoang_cach_lang_gieng_thuc_trung_vi": round(float(np.median(meta_cont["real_nn1_dist"])), 4),
        },
        "trong_so_lop_nghich_dao_tan_suat": {
            "w0_khong_benh": round(w0, 6),
            "w1_co_benh": round(w1, 6),
            "ty_so_w1_chia_w0": round(weight_ratio, 6),
            "tong_trong_so_lop_0": round(n0_tr * w0, 2),
            "tong_trong_so_lop_1": round(n1_tr * w1, 2),
            "co_mau_hieu_dung_kish": round(ess_weighted, 2),
            "ty_le_co_mau_hieu_dung_phan_tram": round(ess_ratio_pct, 2),
            "do_dich_he_so_chan_ly_thuyet_log_odds": round(prior_log_odds_shift, 6),
            "nguong_quyet_dinh_bayes_tuong_duong": round(bayes_optimal_threshold, 6),
        },
        "nhanh_truong_hop_day_du": {
            "n_huan_luyen_day_du": int(len(cc_train_df)),
            "n_huan_luyen_day_du_khong_benh": int((cc_train_df["Y"] == 0).sum()),
            "n_huan_luyen_day_du_co_benh": int((cc_train_df["Y"] == 1).sum()),
            "n_kiem_tra_day_du": int(len(cc_test_df)),
            "n_kiem_tra_day_du_khong_benh": int((cc_test_df["Y"] == 0).sum()),
            "n_kiem_tra_day_du_co_benh": int((cc_test_df["Y"] == 1).sum()),
        },
        "do_nhay_tham_so_k": k_sensitivity_rows,
        "phan_bo_nam_khoi_kiem_chung_cheo": cv_fold_rows,
        "ma_bam_sha256_dau_ra": output_hashes,
    }

    json_path = os.path.join(out_dir, "Ho_so_kiem_dinh_Tuan8.json")
    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(audit_record, jf, ensure_ascii=False, indent=2)

    print(f"  + Đã xuất đầy đủ 6 bộ dữ liệu (.xlsx và .csv), 5 bảng thống kê (.csv), sổ tổng hợp Excel và hồ sơ JSON tại:")
    print(f"    {out_dir}")
    print("\n" + "=" * 88)
    print("  HOÀN TẤT QUY TRÌNH KIỂM ĐỊNH CÂN BẰNG DỮ LIỆU VÀ CHUẨN HÓA CHỐNG RÒ RỈ TUẦN 8!")
    print("=" * 88)


if __name__ == "__main__":
    main()
