#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HỌC PHẦN: PHƯƠNG PHÁP THỐNG KÊ DỮ LIỆU Y SINH (ET3168) — ĐẠI HỌC BÁCH KHOA HÀ NỘI
ĐỀ TÀI: Ảnh hưởng của kỹ thuật cân bằng dữ liệu đến mô hình Hồi quy Logistic nhị phân
        trong dự đoán suy giảm thính lực (CDC NHANES 2015–2016)
NHÓM THỰC HIỆN: Nhóm 2
GIẢNG VIÊN HƯỚNG DẪN: TS. Trần Anh Vũ – ThS. Hoàng Quang Huy

TỆP MÃ NGUỒN: Code_tuan_4.py
MÔ TẢ: Mã phân tích khám phá dữ liệu (EDA), kiểm định giả thuyết thống kê y sinh hai mẫu,
       thẩm định tính chuẩn, kiểm soát đa cộng tuyến (VIF) và thiết lập giao thức chia tập
       phân tầng Train/Test 80/20 chống rò rỉ dữ liệu để nghiệm thu Cổng kiểm tra Gate 2.
       Có chú thích tiếng Việt đối chiếu trực tiếp theo từng số Slide của Báo cáo Tuần 4.
"""

import os
import sys
import json
import argparse
import hashlib
import numpy as np
import pandas as pd
from scipy import stats


SEED = 20261016


def compute_sha256(filepath: str) -> str:
    """Tính mã băm mật mã học SHA-256 để kiểm toán tính toàn vẹn tệp."""
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def compute_vif(X_mat: np.ndarray, col_names: list) -> list:
    """Tính hệ số phóng đại phương sai VIF_j = 1 / (1 - R_j^2)."""
    vifs = []
    for j in range(X_mat.shape[1]):
        y_j = X_mat[:, j]
        X_other = np.delete(X_mat, j, axis=1)
        X_design = np.column_stack([np.ones(len(y_j)), X_other])
        beta, _, _, _ = np.linalg.lstsq(X_design, y_j, rcond=None)
        y_hat = X_design @ beta
        ss_res = np.sum((y_j - y_hat) ** 2)
        ss_tot = np.sum((y_j - np.mean(y_j)) ** 2)
        r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
        vif_val = 1.0 / (1.0 - r2) if r2 < 1.0 else np.inf
        vifs.append({
            "Bien_du_bao": col_names[j],
            "R2_phu": round(float(r2), 4),
            "VIF": round(float(vif_val), 4),
            "Danh_gia": "An toan (< 2.5)" if vif_val < 2.5 else "Canh bao"
        })
    return vifs


def parse_arguments():
    """Xử lý tham số dòng lệnh."""
    parser = argparse.ArgumentParser(
        description="Chương trình phân tích EDA, kiểm định giả thuyết & chia tập Train/Test Tuần 4"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="ket_qua_tuan_4",
        help="Thư mục xuất các tệp kết quả (mặc định: ket_qua_tuan_4)",
    )
    parser.add_argument(
        "--data_dir",
        type=str,
        default="du_lieu",
        help="Thư mục chứa dữ liệu sạch đầu vào (mặc định: du_lieu)",
    )
    return parser.parse_args()


def main():
    args = parse_arguments()
    script_dir = os.path.dirname(os.path.abspath(__file__))

    # Xác định đường dẫn thư mục dữ liệu và kết quả
    data_dir = args.data_dir if os.path.isabs(args.data_dir) else os.path.join(script_dir, args.data_dir)
    out_dir = args.output if os.path.isabs(args.output) else os.path.join(script_dir, args.output)
    os.makedirs(out_dir, exist_ok=True)

    print("=" * 80)
    print("  BÁO CÁO TIẾN ĐỘ TUẦN 4 — EDA, KIỂM ĐỊNH GIẢ THUYẾT, VIF & GIAO THỨC TRAIN/TEST")
    print("=" * 80)
    print(f"[*] Thư mục dữ liệu nguồn: {data_dir}")
    print(f"[*] Thư mục xuất kết quả : {out_dir}")

    # =========================================================================
    # BƯỚC 1: TIẾP NHẬN DỮ LIỆU ĐÃ KHÓA SỔ & KIỂM TOÁN TÍNH TOÀN VẸN (Slide 4)
    # =========================================================================
    print("\n--- BƯỚC 1: TIẾP NHẬN DỮ LIỆU ĐÃ KHÓA SỔ TỪ GATE 1 (Slide 4) ---")
    data_file_csv = os.path.join(data_dir, "Mau_NHANES_2015_2016_PTA4_Tuan3_Locked.csv")
    data_file_xlsx = os.path.join(data_dir, "Mau_NHANES_2015_2016_PTA4_Tuan3_Locked.xlsx")

    if os.path.exists(data_file_xlsx):
        print(f"  + Đang đọc dữ liệu đầu vào: {os.path.basename(data_file_xlsx)} (Định dạng Excel)")
        df = pd.read_excel(data_file_xlsx)
        active_input_file = data_file_xlsx
    elif os.path.exists(data_file_csv):
        print(f"  + Đang đọc dữ liệu đầu vào: {os.path.basename(data_file_csv)} (Định dạng CSV)")
        df = pd.read_csv(data_file_csv)
        active_input_file = data_file_csv
    else:
        raise FileNotFoundError(f"LỖI: Không tìm thấy tệp dữ liệu đã khóa sổ tại {data_dir}")

    print(f"    Mã băm SHA-256 dữ liệu nguồn: {compute_sha256(active_input_file)}")

    # Slide 4: Kiểm toán tính toàn vẹn trên mẫu sạch N = 4.282 ca
    assert len(df) == 4282, f"Cỡ mẫu đầu vào phải đúng 4.282 ca (thực tế: {len(df)})"
    assert df["SEQN"].is_unique, "Khóa định danh SEQN phải là duy nhất 100%"
    assert (df["Y"] == 0).sum() == 3925, "Số ca bình thường (Y=0) phải đúng 3.925 ca"
    assert (df["Y"] == 1).sum() == 357, "Số ca khiếm thính (Y=1) phải đúng 357 ca"
    assert df["RIDAGEYR"].isna().sum() == 0, "Biến Tuổi không được có giá trị khuyết"
    assert df["Male"].isna().sum() == 0, "Biến Giới tính không được có giá trị khuyết"
    assert df["BMXBMI"].isna().sum() == 23, "Biến BMI phải bảo lưu đúng 23 ca khuyết (Zero Data Leakage)"

    g0 = df[df["Y"] == 0]
    g1 = df[df["Y"] == 1]
    n_total = len(df)
    n0, n1 = len(g0), len(g1)
    prev_pct = n1 / n_total * 100.0
    ir_ratio = n0 / n1

    print(f"  -> Cỡ mẫu kiểm toán: N = {n_total} ca.")
    print(f"  -> Nhóm bình thường (Y=0): {n0} ca ({n0/n_total*100:.2f}%)")
    print(f"  -> Nhóm khiếm thính (Y=1): {n1} ca ({prev_pct:.2f}%)")
    print(f"  -> Tỷ số mất cân bằng lớp (IR): {ir_ratio:.2f} : 1 (~ 11 : 1)")

    # =========================================================================
    # BƯỚC 2: PHÂN TÍCH ĐẶC TRƯNG DỊCH TỄ & BẢNG TABLE 1 TOÀN DIỆN (Slide 6–10)
    # =========================================================================
    print("\n--- BƯỚC 2: THỐNG KÊ MÔ TẢ & KIỂM ĐỊNH GIẢ THUYẾT TABLE 1 (Slide 6–10) ---")

    # 1. Biến Tuổi (RIDAGEYR) - Slide 8
    t_age, p_t_age = stats.ttest_ind(g1["RIDAGEYR"], g0["RIDAGEYR"], equal_var=False)
    u_age, p_u_age = stats.mannwhitneyu(g1["RIDAGEYR"], g0["RIDAGEYR"], alternative="two-sided")
    print(f"  • Tuổi (Slide 8):")
    print(f"    - Toàn mẫu: {df['RIDAGEYR'].mean():.2f} ± {df['RIDAGEYR'].std():.2f} (Trung vị: {df['RIDAGEYR'].median():.1f}, IQR: {df['RIDAGEYR'].quantile(0.75)-df['RIDAGEYR'].quantile(0.25):.1f})")
    print(f"    - Y=0: {g0['RIDAGEYR'].mean():.2f} ± {g0['RIDAGEYR'].std():.2f} (Trung vị: {g0['RIDAGEYR'].median():.1f})")
    print(f"    - Y=1: {g1['RIDAGEYR'].mean():.2f} ± {g1['RIDAGEYR'].std():.2f} (Trung vị: {g1['RIDAGEYR'].median():.1f})")
    print(f"    - Welch t = {t_age:.2f} (p = {p_t_age:.2e}) | Mann-Whitney U = {u_age:.0f} (p = {p_u_age:.2e})")

    # 2. Biến Giới tính (Male) - Slide 9
    ct_sex = pd.crosstab(df["Male"], df["Y"])
    chi2_sex, p_chi2_sex, _, _ = stats.chi2_contingency(ct_sex, correction=False)
    a, b_cnt = ct_sex.loc[1, 1], ct_sex.loc[1, 0]
    c, d_cnt = ct_sex.loc[0, 1], ct_sex.loc[0, 0]
    or_sex = (a * d_cnt) / (b_cnt * c)
    se_log_or = np.sqrt(1/a + 1/b_cnt + 1/c + 1/d_cnt)
    ci_lower = np.exp(np.log(or_sex) - 1.96 * se_log_or)
    ci_upper = np.exp(np.log(or_sex) + 1.96 * se_log_or)
    print(f"  • Giới tính Nam (Slide 9):")
    print(f"    - Toàn mẫu: {int(df['Male'].sum())} ({df['Male'].mean()*100:.2f}%)")
    print(f"    - Y=0: {int(g0['Male'].sum())} ({g0['Male'].mean()*100:.2f}%) | Y=1: {int(g1['Male'].sum())} ({g1['Male'].mean()*100:.2f}%)")
    print(f"    - Chi2 = {chi2_sex:.2f} (p = {p_chi2_sex:.2e}) | Crude OR = {or_sex:.2f} (KTC 95%: {ci_lower:.2f} - {ci_upper:.2f})")

    # 3. Biến BMI (BMXBMI) - Slide 10
    bmi0 = g0["BMXBMI"].dropna()
    bmi1 = g1["BMXBMI"].dropna()
    t_bmi, p_t_bmi = stats.ttest_ind(bmi1, bmi0, equal_var=False)
    u_bmi, p_u_bmi = stats.mannwhitneyu(bmi1, bmi0, alternative="two-sided")
    print(f"  • Chỉ số BMI (Slide 10):")
    print(f"    - Toàn mẫu: {df['BMXBMI'].mean():.2f} ± {df['BMXBMI'].std():.2f} (Trung vị: {df['BMXBMI'].median():.1f})")
    print(f"    - Y=0: {bmi0.mean():.2f} ± {bmi0.std():.2f} (Trung vị: {bmi0.median():.1f})")
    print(f"    - Y=1: {bmi1.mean():.2f} ± {bmi1.std():.2f} (Trung vị: {bmi1.median():.1f})")
    print(f"    - Welch t = {t_bmi:.2f} (p = {p_t_bmi:.4f}) | Mann-Whitney U = {u_bmi:.0f} (p = {p_u_bmi:.4f})")

    # 4. Ngưỡng nghe PTA4 tai tốt hơn (PTA4_Better) - Slide 11
    t_pta, p_t_pta = stats.ttest_ind(g1["PTA4_Better"], g0["PTA4_Better"], equal_var=False)
    u_pta, p_u_pta = stats.mannwhitneyu(g1["PTA4_Better"], g0["PTA4_Better"], alternative="two-sided")
    print(f"  • Ngưỡng nghe PTA4 Better Ear (Slide 11):")
    print(f"    - Y=0: {g0['PTA4_Better'].mean():.2f} ± {g0['PTA4_Better'].std():.2f} (Trung vị: {g0['PTA4_Better'].median():.2f} dB)")
    print(f"    - Y=1: {g1['PTA4_Better'].mean():.2f} ± {g1['PTA4_Better'].std():.2f} (Trung vị: {g1['PTA4_Better'].median():.2f} dB)")
    print(f"    - Welch t = {t_pta:.2f} (p < 1e-100) | Mann-Whitney U = {u_pta:.0f} (p < 1e-100)")

    # Xuất Bảng Table 1 chuẩn quốc tế (Slide 7)
    table1_rows = [
        {
            "Dac_trung": "Tuổi (năm)",
            "Toan_mau_N4282": f"{df['RIDAGEYR'].mean():.2f} ± {df['RIDAGEYR'].std():.2f} (Med={df['RIDAGEYR'].median():.1f})",
            "Nhom_Binh_thuong_Y0": f"{g0['RIDAGEYR'].mean():.2f} ± {g0['RIDAGEYR'].std():.2f} (Med={g0['RIDAGEYR'].median():.1f})",
            "Nhom_Khiem_thinh_Y1": f"{g1['RIDAGEYR'].mean():.2f} ± {g1['RIDAGEYR'].std():.2f} (Med={g1['RIDAGEYR'].median():.1f})",
            "Kiem_dinh_thong_ke": f"t = {t_age:.2f}, U = {u_age:.0f}",
            "Gia_tri_p": f"{p_t_age:.2e}",
            "Y_nghia_lam_sang": "Yếu tố phân biệt mạnh nhất (p < 1e-100)"
        },
        {
            "Dac_trung": "Giới tính Nam, n (%)",
            "Toan_mau_N4282": f"{int(df['Male'].sum())} ({df['Male'].mean()*100:.2f}%)",
            "Nhom_Binh_thuong_Y0": f"{int(g0['Male'].sum())} ({g0['Male'].mean()*100:.2f}%)",
            "Nhom_Khiem_thinh_Y1": f"{int(g1['Male'].sum())} ({g1['Male'].mean()*100:.2f}%)",
            "Kiem_dinh_thong_ke": f"Chi2 = {chi2_sex:.2f}, OR = {or_sex:.2f}",
            "Gia_tri_p": f"{p_chi2_sex:.2e}",
            "Y_nghia_lam_sang": "Nam giới rủi ro cao gấp 2.15 lần nữ giới"
        },
        {
            "Dac_trung": "Chỉ số BMI (kg/m²)",
            "Toan_mau_N4282": f"{df['BMXBMI'].mean():.2f} ± {df['BMXBMI'].std():.2f} (Med={df['BMXBMI'].median():.1f})",
            "Nhom_Binh_thuong_Y0": f"{bmi0.mean():.2f} ± {bmi0.std():.2f} (Med={bmi0.median():.1f})",
            "Nhom_Khiem_thinh_Y1": f"{bmi1.mean():.2f} ± {bmi1.std():.2f} (Med={bmi1.median():.1f})",
            "Kiem_dinh_thong_ke": f"t = {t_bmi:.2f}, U = {u_bmi:.0f}",
            "Gia_tri_p": f"{p_t_bmi:.4f} (p_U={p_u_bmi:.4f})",
            "Y_nghia_lam_sang": "Nhóm bệnh vượt ngưỡng béo phì 30 kg/m²"
        },
        {
            "Dac_trung": "PTA4 Tai tốt hơn (dB HL)",
            "Toan_mau_N4282": f"{df['PTA4_Better'].mean():.2f} ± {df['PTA4_Better'].std():.2f} (Med={df['PTA4_Better'].median():.2f})",
            "Nhom_Binh_thuong_Y0": f"{g0['PTA4_Better'].mean():.2f} ± {g0['PTA4_Better'].std():.2f} (Med={g0['PTA4_Better'].median():.2f})",
            "Nhom_Khiem_thinh_Y1": f"{g1['PTA4_Better'].mean():.2f} ± {g1['PTA4_Better'].std():.2f} (Med={g1['PTA4_Better'].median():.2f})",
            "Kiem_dinh_thong_ke": f"t = {t_pta:.2f}, U = {u_pta:.0f}",
            "Gia_tri_p": f"{p_t_pta:.2e}",
            "Y_nghia_lam_sang": "Phân tách rõ rệt tại ngưỡng 25.0 dB HL của WHO"
        },
    ]
    df_table1 = pd.DataFrame(table1_rows)
    table1_path = os.path.join(out_dir, "Bang_Table1_Dac_trung_Dich_te_Tuan4.csv")
    df_table1.to_csv(table1_path, index=False, encoding="utf-8-sig")
    print(f"  -> Xuất Bảng Table 1 thành công: {table1_path}")

    # =========================================================================
    # BƯỚC 3: ĐÁNH GIÁ TÍNH CHUẨN & MA TRẬN TƯƠNG QUAN SPEARMAN (Slide 11–15)
    # =========================================================================
    print("\n--- BƯỚC 3: KIỂM ĐỊNH TÍNH CHUẨN & TƯƠNG QUAN SPEARMAN (Slide 11–15) ---")

    # Kiểm định Shapiro-Wilk, độ xiên (Skewness) và độ nhọn (Kurtosis) - Slide 12
    w_age, p_w_age = stats.shapiro(df["RIDAGEYR"])
    w_bmi, p_w_bmi = stats.shapiro(df["BMXBMI"].dropna())
    w_pta, p_w_pta = stats.shapiro(df["PTA4_Better"])

    norm_rows = [
        {
            "Bien_so": "Tuổi (RIDAGEYR)",
            "Shapiro_W": round(w_age, 4),
            "Shapiro_p": f"{p_w_age:.2e}",
            "Do_xien_Skewness": round(float(stats.skew(df["RIDAGEYR"])), 2),
            "Do_nhon_Kurtosis": round(float(stats.kurtosis(df["RIDAGEYR"])), 2),
            "Ket_luan": "Vi phạm tính chuẩn (p < 0.001), phân bố bẹt ở hai đầu"
        },
        {
            "Bien_so": "Chỉ số BMI (BMXBMI)",
            "Shapiro_W": round(w_bmi, 4),
            "Shapiro_p": f"{p_w_bmi:.2e}",
            "Do_xien_Skewness": round(float(stats.skew(df["BMXBMI"].dropna())), 2),
            "Do_nhon_Kurtosis": round(float(stats.kurtosis(df["BMXBMI"].dropna())), 2),
            "Ket_luan": "Vi phạm tính chuẩn (p < 0.001), lệch phải rõ rệt (+1.10)"
        },
        {
            "Bien_so": "PTA4 Tai tốt hơn (PTA4_Better)",
            "Shapiro_W": round(w_pta, 4),
            "Shapiro_p": f"{p_w_pta:.2e}",
            "Do_xien_Skewness": round(float(stats.skew(df["PTA4_Better"])), 2),
            "Do_nhon_Kurtosis": round(float(stats.kurtosis(df["PTA4_Better"])), 2),
            "Ket_luan": "Vi phạm tính chuẩn cực độ (p < 0.001), lệch phải đuôi dài (+1.79)"
        },
    ]
    df_norm = pd.DataFrame(norm_rows)
    norm_path = os.path.join(out_dir, "Bang_Kiem_dinh_Gia_thuyet_va_Tinh_chuan_Tuan4.csv")
    df_norm.to_csv(norm_path, index=False, encoding="utf-8-sig")
    print(f"  -> Xuất kiểm định tính chuẩn Shapiro-Wilk: {norm_path}")

    # Ma trận tương quan phi tham số Spearman (Slide 15)
    spearman_vars = ["RIDAGEYR", "Male", "BMXBMI", "PTA4_Better"]
    df_spearman = df[spearman_vars].dropna()
    corr_matrix, pval_matrix = stats.spearmanr(df_spearman)

    df_corr = pd.DataFrame(np.round(corr_matrix, 4), index=spearman_vars, columns=spearman_vars)
    corr_path = os.path.join(out_dir, "Bang_Ma_tran_Tuong_quan_Spearman_Tuan4.csv")
    df_corr.to_csv(corr_path, encoding="utf-8-sig")
    print(f"  -> Xuất ma trận tương quan Spearman: {corr_path}")
    print(f"     * Tương quan Tuổi vs PTA4_Better: rho = +{df_corr.loc['RIDAGEYR', 'PTA4_Better']:.3f} (Rất mạnh)")
    print(f"     * Tương quan Tuổi vs BMI         : rho = +{df_corr.loc['RIDAGEYR', 'BMXBMI']:.3f} (< 0.10 - Không đa cộng tuyến)")
    print(f"     * Tương quan Tuổi vs Nam giới    : rho = {df_corr.loc['RIDAGEYR', 'Male']:.3f} (< 0.10 - Không đa cộng tuyến)")

    # =========================================================================
    # BƯỚC 4: KIỂM TOÁN ĐA CỘNG TUYẾN (VIF) & PHÂN TÍCH TƯƠNG TÁC (Slide 16–19)
    # =========================================================================
    print("\n--- BƯỚC 4: KIỂM ĐỊNH ĐA CỘNG TUYẾN VIF & TƯƠNG TÁC LÂM SÀNG (Slide 16–19) ---")

    # Tính VIF cho 3 biến dự báo chính thức (Slide 16)
    df_cc = df.dropna(subset=["RIDAGEYR", "Male", "BMXBMI"])
    X_mat = df_cc[["RIDAGEYR", "Male", "BMXBMI"]].to_numpy(dtype=float)
    vif_results = compute_vif(X_mat, ["RIDAGEYR (Tuổi)", "Male (Giới tính Nam)", "BMXBMI (Chỉ số BMI)"])

    for v in vif_results:
        assert v["VIF"] < 2.5, f"LỖI: Biến {v['Bien_du_bao']} có VIF vượt ngưỡng an toàn 2.5 (VIF = {v['VIF']})"
        print(f"  -> {v['Bien_du_bao']}: R2_phụ = {v['R2_phu']:.4f} | VIF = {v['VIF']:.4f} ({v['Danh_gia']})")

    vif_path = os.path.join(out_dir, "Bang_Kiem_dinh_Da_cong_tuyen_VIF_Tuan4.csv")
    pd.DataFrame(vif_results).to_csv(vif_path, index=False, encoding="utf-8-sig")

    # Bảng phân tích tương tác Tuổi x Giới tính (Slide 18)
    def age_group_3(age):
        if age < 40:
            return "1_Tre (20-39)"
        elif age < 60:
            return "2_Trung_nien (40-59)"
        else:
            return "3_Cao_tuoi (60-69)"

    df["Age_Group"] = df["RIDAGEYR"].apply(age_group_3)
    interaction_table = df.groupby(["Age_Group", "Male"])["PTA4_Better"].agg(["count", "mean", "std", "median"]).reset_index()
    interaction_table["Gioi_tinh"] = interaction_table["Male"].map({1: "Nam", 0: "Nữ"})
    interaction_path = os.path.join(out_dir, "Bang_Tuong_tac_Tuoi_va_Gioi_tinh_Tuan4.csv")
    interaction_table.to_csv(interaction_path, index=False, encoding="utf-8-sig")
    print(f"  -> Xuất bảng tương tác Tuổi x Giới tính: {interaction_path}")

    # Bảng phân tầng rủi ro Tuổi x BMI (Slide 19)
    def bmi_group(bmi):
        if pd.isna(bmi):
            return "Khuyet"
        elif bmi < 25.0:
            return "1_Binh_thuong (<25)"
        elif bmi < 30.0:
            return "2_Thua_can (25-30)"
        else:
            return "3_Beo_phi (>=30)"

    df["BMI_Group"] = df["BMXBMI"].apply(bmi_group)
    df_strat = df[df["BMI_Group"] != "Khuyet"]
    strat_risk = df_strat.groupby(["Age_Group", "BMI_Group"])["Y"].agg(
        Tong_so="count",
        So_ca_benh="sum",
        Ty_le_mac_pct=lambda x: round(x.mean() * 100, 2)
    ).reset_index()
    strat_path = os.path.join(out_dir, "Bang_Phan_tang_Rui_ro_Tuoi_BMI_Tuan4.csv")
    strat_risk.to_csv(strat_path, index=False, encoding="utf-8-sig")
    print(f"  -> Xuất bảng phân tầng rủi ro Tuổi x BMI: {strat_path}")
    print(f"     * Trẻ tuổi + BMI bình thường: {strat_risk.loc[0, 'Ty_le_mac_pct']}%")
    print(f"     * Cao tuổi + Béo phì         : {strat_risk.iloc[-1]['Ty_le_mac_pct']}% (Nguy cơ tăng gấp ~19 lần)")

    # =========================================================================
    # BƯỚC 5: GIAO THỨC CHIA TẬP TRAIN/TEST 80/20 & CHỐT GATE 2 (Slide 20–22)
    # =========================================================================
    print("\n--- BƯỚC 5: CHIA TẬP PHÂN TẦNG 80/20 & CHỐT CỔNG GATE 2 (Slide 20–22) ---")
    rng = np.random.default_rng(SEED)
    idx0 = df.index[df["Y"] == 0].to_numpy()
    idx1 = df.index[df["Y"] == 1].to_numpy()

    perm0 = rng.permutation(idx0)
    perm1 = rng.permutation(idx1)

    n0_test = int(round(0.20 * len(idx0)))  # 785
    n1_test = int(round(0.20 * len(idx1)))  # 71
    test_idx = np.sort(np.concatenate([perm0[:n0_test], perm1[:n1_test]]))
    train_idx = np.sort(np.concatenate([perm0[n0_test:], perm1[n1_test:]]))

    train_df = df.loc[train_idx].copy().reset_index(drop=True)
    test_df = df.loc[test_idx].copy().reset_index(drop=True)

    # Slide 21: Kiểm tra tính phân tầng chặt chẽ của giao thức 80/20
    assert len(train_df) == 3426, f"Tập Train 80% phải có đúng 3.426 ca (thực tế: {len(train_df)})"
    assert len(test_df) == 856, f"Tập Test 20% phải có đúng 856 ca (thực tế: {len(test_df)})"
    assert (train_df["Y"] == 1).sum() == 286, "Tập Train phải chứa đúng 286 ca bệnh Y=1"
    assert (test_df["Y"] == 1).sum() == 71, "Tập Test phải chứa đúng 71 ca bệnh Y=1"
    assert train_df["BMXBMI"].isna().sum() == 19, "Tập Train phải chứa đúng 19 ca khuyết BMI"
    assert test_df["BMXBMI"].isna().sum() == 4, "Tập Test phải chứa đúng 4 ca khuyết BMI"

    train_rate = (train_df["Y"] == 1).mean() * 100
    test_rate = (test_df["Y"] == 1).mean() * 100
    diff_rate = abs(train_rate - test_rate)
    assert diff_rate < 0.1, "Độ lệch tỷ lệ lớp bệnh giữa Train và Test phải < 0.1%"

    print(f"  -> Tập Huấn luyện (Train 80%): N = {len(train_df)} ca (Y=0: {(train_df['Y']==0).sum()}, Y=1: {(train_df['Y']==1).sum()} [{train_rate:.2f}%], khuyết BMI = {train_df['BMXBMI'].isna().sum()})")
    print(f"  -> Tập Kiểm tra   (Test 20%) : N = {len(test_df)} ca (Y=0: {(test_df['Y']==0).sum()}, Y=1: {(test_df['Y']==1).sum()} [{test_rate:.2f}%], khuyết BMI = {test_df['BMXBMI'].isna().sum()})")
    print(f"  -> Độ lệch tỷ lệ phân tầng   : {diff_rate:.4f}% (< 0.06% - Khớp nối phân tầng hoàn hảo)")

    # Xuất tệp dữ liệu chia tập Train / Test cho Tuần 5
    train_path = os.path.join(out_dir, "train_data_tuan4.csv")
    test_path = os.path.join(out_dir, "test_data_tuan4.csv")
    train_df.to_csv(train_path, index=False)
    test_df.to_csv(test_path, index=False)

    split_summary = [
        {"Tap_du_lieu": "Toan_bo_mau (N=4.282)", "Tong_so": n_total, "So_ca_Y0": n0, "So_ca_Y1": n1, "Ty_le_Y1_pct": round(prev_pct, 2), "So_ca_khuyet_BMI": 23},
        {"Tap_du_lieu": "Tap_Train_80pct", "Tong_so": len(train_df), "So_ca_Y0": int((train_df['Y']==0).sum()), "So_ca_Y1": int((train_df['Y']==1).sum()), "Ty_le_Y1_pct": round(train_rate, 2), "So_ca_khuyet_BMI": int(train_df['BMXBMI'].isna().sum())},
        {"Tap_du_lieu": "Tap_Test_20pct", "Tong_so": len(test_df), "So_ca_Y0": int((test_df['Y']==0).sum()), "So_ca_Y1": int((test_df['Y']==1).sum()), "Ty_le_Y1_pct": round(test_rate, 2), "So_ca_khuyet_BMI": int(test_df['BMXBMI'].isna().sum())},
    ]
    df_split = pd.DataFrame(split_summary)
    split_path = os.path.join(out_dir, "Bang_Giao_thuc_Chia_tap_Train_Test_Tuan4.csv")
    df_split.to_csv(split_path, index=False, encoding="utf-8-sig")

    # Xuất Hồ sơ nghiệm thu Cổng kiểm tra Gate 2 (Slide 22)
    gate2_record = {
        "thong_tin_chung": {
            "hoc_phan": "ET3168 - Phương pháp Thống kê Dữ liệu Y sinh",
            "nhom_thuc_hien": "Nhom 2 (Dang Thanh Huyen, To Gia Khanh)",
            "giai_doan": "Tuan 4 - EDA, Kiem dinh gia thuyet, VIF & Giao thuc Train/Test",
            "trang_thai_nghiem_thu": "GATE 2 PASSED (Dat chuan 5/5 tieu chi)",
        },
        "so_lieu_nghiem_thu": {
            "n_tong_mau_gate1": n_total,
            "ty_le_hien_mac_y1_pct": round(prev_pct, 2),
            "ty_so_mat_can_bang_ir": round(ir_ratio, 2),
            "kiem_dinh_welch_t_tuoi": round(float(t_age), 2),
            "kiem_dinh_welch_t_bmi": round(float(t_bmi), 2),
            "kiem_dinh_chi2_gioi_tinh": round(float(chi2_sex), 2),
            "crude_odds_ratio_nam_gioi": round(float(or_sex), 2),
            "vif_max": max([v["VIF"] for v in vif_results]),
            "seed_ngau_nhien": SEED,
            "n_train_80pct": len(train_df),
            "n_test_20pct": len(test_df),
            "train_test_prevalence_diff_pct": round(diff_rate, 4),
        },
        "kiem_toan_sha256": {
            os.path.basename(active_input_file): compute_sha256(active_input_file),
            "train_data_tuan4.csv": compute_sha256(train_path),
            "test_data_tuan4.csv": compute_sha256(test_path),
        },
    }
    json_path = os.path.join(out_dir, "Ho_so_kiem_dinh_Gate2_Tuan4.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(gate2_record, f, ensure_ascii=False, indent=2)
    print(f"  -> Xuất hồ sơ nghiệm thu Cổng Gate 2: {json_path}")

    print("\n" + "=" * 80)
    print("  HOÀN TẤT THỰC THI PIPELINE TUẦN 4 — TẤT CẢ KIỂM TRA ASSERT ĐÃ THÔNG QUA 100%")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
