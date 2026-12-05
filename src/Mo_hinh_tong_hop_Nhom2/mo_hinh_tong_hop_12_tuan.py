#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
HỆ THỐNG MÔ HÌNH TỔNG HỢP XỬ LÝ XUYÊN SUỐT 12 TUẦN (6 CỔNG KIỂM TRA) — NHÓM 2
Đề tài: Ảnh hưởng của kỹ thuật cân bằng dữ liệu đến mô hình hồi quy logistic
        trong dự đoán suy giảm thính lực
Học phần: Phương pháp thống kê dữ liệu y sinh (ET3168) - ĐHBK Hà Nội
GVHD: TS. Trần Anh Vũ – ThS. Hoàng Quang Huy
Sinh viên: Đặng Thanh Huyền (202414520) – Tô Gia Khánh (202414523)
================================================================================

Tính năng cốt lõi:
1. Tự động nhận diện 3 định dạng file Excel (.xlsx / .xls / .csv) khi đưa vào:
   - DẠNG 1 (Dữ liệu thô đo thính lực): Có các cột tần số nghe 500, 1000, 2000,
     4000 Hz của hai tai (AUXU...) còn chứa mã lỗi kỹ thuật 666, 888, NaN.
     -> Tự động chạy từ Cổng 1 (Lọc mã 666/888, kiểm định đo lặp 1 kHz, tính
        PTA4_Left, PTA4_Right, PTA4_better = min, gán nhãn Y = 1 nếu > 25 dB)
        đến hết Cổng 6.
   - DẠNG 2 (Bộ dữ liệu có nhãn Y hoặc có sẵn cột PTA4): Nhận diện linh hoạt tên
     cột tiếng Việt / tiếng Anh (Tuổi/Age/RIDAGEYR, Giới tính/Gender/RIAGENDR,
     BMI/BMXBMI, PTA4/PTA4_better, Hearing_Loss/Y/Benh).
     -> Tự động chạy toàn bộ quy trình huấn luyện & kiểm định 6 cổng (Tuần 1-12)
        VÀ xuất đồng thời bảng dự báo cá thể cho từng dòng.
   - DẠNG 3 (File bệnh nhân mới chỉ có Tuổi, Giới tính, BMI — chưa có nhãn bệnh):
     -> Tự động kích hoạt Chế độ Dự báo & Sàng lọc lâm sàng (Inference Mode)
        bằng bộ tham số mô hình đã khóa (hoặc học từ dữ liệu gốc NHANES 3.426 ca),
        tính xác suất suy giảm thính lực trên cả 4 nhánh (M1 gốc, M2a SMOTE,
        M2b SMOTE phân tầng, M3 Trọng số lớp — trước và sau hiệu chỉnh King-Zeng),
        phân loại theo ngưỡng Bayes τ* và xếp vào Phác đồ 3 tầng.

2. Tích hợp đầy đủ 100% thuật toán & công thức toán học của 12 tuần:
   - Cổng 1: Khử mã 666/888, tương quan đo lặp 1 kHz, PTA4_better, Welch t-test,
             Chi-square test, thống kê mô tả (Mean, SD, Median, IQR).
   - Cổng 2: Ma trận tương quan Pearson, Hệ số phóng đại phương sai VIF = 1/(1-R²),
             Chia tách phân tầng Train/Test 80/20 (Stratified Split) & kiểm định
             tính đồng nhất phân phối Train vs Test.
   - Cổng 3: Kiểm định cơ chế khuyết BMI (MAR vs MCAR), điền trung vị một chiều
             từ tập Train, chuẩn hóa Z-score một chiều, thuật toán SMOTE cổ điển
             k-NN (k=5) (M2a) kèm kiểm toán điểm lai giới tính, thuật toán SMOTE
             phân tầng giới tính (M2b - khử điểm lai về 0%), Trọng số lớp cân bằng
             (M3) kèm công thức Cỡ mẫu hiệu dụng Kish (1965): ESS = (Σw)² / Σ(w²).
   - Cổng 4: Ước lượng Hợp lý cực đại (MLE - Newton-Raphson / IRLS) cho 4 nhánh,
             ma trận hiệp phương sai vững Sandwich (Huber-White) cho nhánh M3,
             kiểm định Wald Z, Tỷ số chênh OR = exp(β) đơn vị và bước nhảy lâm sàng
             (+10 năm tuổi, Nam vs Nữ, +5 kg/m² BMI), Định lý dịch hệ số chặn
             King & Zeng (2001): Δβ₀ = ln[(1 - π_train)/π_train], và Kiểm chứng
             chéo 5 khối phân tầng (5-fold Stratified CV, chỉ SMOTE trong fold học).
   - Cổng 5: Hiệu chỉnh xác suất tiên nghiệm King & Zeng (Prior Correction):
             Logit_corr = Logit_bal - Δβ₀, chấm điểm độc lập trên tập Test qua
             4 trụ cột TRIPOD+AI: ROC-AUC, Kiểm định phi tham số cặp DeLong (1988),
             PR-AUC, Sensitivity (Recall), Specificity, PPV, NPV, F1, Youden's J,
             Điểm Brier, Calibration Slope/Intercept, Kiểm định Hosmer-Lemeshow,
             Phân tích đường cong quyết định DCA (Vickers & Elkin, 2006) và
             Kiểm toán độ công bằng theo phân nhóm tuổi & giới tính.
   - Cổng 6: Kiểm định cặp qua B vòng Bootstrap phân tầng có hoàn lại (ΔAUC,
             ΔBrier trước & sau hiệu chỉnh), Phân tích độ nhạy (Sensitivity
             Analysis) đối chiếu nhánh Điền trung vị vs Nhánh Ca hoàn chỉnh
             (Complete-Case), và Phác đồ phân luồng sàng lọc lâm sàng 3 tầng.
================================================================================
"""

import os
import sys
import json
import math
import time
import hashlib
import argparse
import warnings
from datetime import datetime

import numpy as np
import pandas as pd
from scipy import stats
from scipy.special import expit, logit

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")

plt.rcParams["font.sans-serif"] = ["Arial", "Helvetica", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

# Bảng màu chuẩn Đại học Bách khoa Hà Nội (HUST)
CLR_RED = "#BF1E32"
CLR_TEAL = "#177D83"
CLR_NAVY = "#19242C"
CLR_GOLD = "#C49023"
CLR_SLATE = "#57636C"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(BASE_DIR))
DEFAULT_REF_TRAIN = os.path.join(PROJECT_ROOT, "src", "Code_tuan_7", "ket_qua_tuan_4", "train_data_tuan4.csv")
DEFAULT_REF_CLEAN = os.path.join(PROJECT_ROOT, "src", "Code_tuan_7", "du_lieu", "Mau_NHANES_2015_2016_PTA4_Tuan3_Locked.csv")
SAVED_MODEL_JSON = os.path.join(BASE_DIR, "mo_hinh_chuan_nhom2_da_khoa.json")


# ==============================================================================
# PHẦN 1: CÁC HÀM TOÁN HỌC & THỐNG KÊ CỐT LÕI (TUẦN 1 ĐẾN TUẦN 12 - THUẦN NUMPY/SCIPY)
# ==============================================================================

def roc_curve_np(y_true: np.ndarray, y_score: np.ndarray):
    """Tính đường cong ROC (FPR, TPR, thresholds) thuần NumPy."""
    y_true = np.asarray(y_true, dtype=int)
    y_score = np.asarray(y_score, dtype=float)
    desc_idx = np.argsort(y_score)[::-1]
    y_true_s = y_true[desc_idx]
    y_score_s = y_score[desc_idx]
    distinct_idx = np.where(np.diff(y_score_s))[0]
    threshold_idxs = np.r_[distinct_idx, y_true_s.size - 1]
    tps = np.cumsum(y_true_s)[threshold_idxs]
    fps = 1 + threshold_idxs - tps
    tps = np.r_[0, tps]
    fps = np.r_[0, fps]
    thresholds = np.r_[y_score_s[0] + 1.0, y_score_s[threshold_idxs]]
    fpr = fps / float(max(1, fps[-1]))
    tpr = tps / float(max(1, tps[-1]))
    return fpr, tpr, thresholds


def roc_auc_score_np(y_true: np.ndarray, y_score: np.ndarray) -> float:
    """Tính diện tích dưới đường cong ROC-AUC bằng thống kê Mann–Whitney U."""
    y_true = np.asarray(y_true, dtype=int)
    y_score = np.asarray(y_score, dtype=float)
    pos = y_score[y_true == 1]
    neg = y_score[y_true == 0]
    if len(pos) == 0 or len(neg) == 0:
        return 0.5
    diff = pos[:, None] - neg[None, :]
    return float(np.mean(np.where(diff > 0, 1.0, np.where(diff == 0, 0.5, 0.0))))


def pr_auc_score_np(y_true: np.ndarray, y_score: np.ndarray) -> float:
    """Tính diện tích dưới đường cong Precision–Recall (PR-AUC)."""
    y_true = np.asarray(y_true, dtype=int)
    y_score = np.asarray(y_score, dtype=float)
    desc_idx = np.argsort(y_score)[::-1]
    y_s = y_true[desc_idx]
    tps = np.cumsum(y_s)
    fps = np.arange(1, len(y_s) + 1) - tps
    prec = tps / np.maximum(1.0, tps + fps)
    rec = tps / float(max(1, tps[-1]))
    prec = np.r_[1.0, prec]
    rec = np.r_[0.0, rec]
    trap_fn = getattr(np, "trapezoid", getattr(np, "trapz", None))
    return float(trap_fn(prec, rec))


def brier_score_np(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Điểm sai số bình phương trung bình Brier = (1/N) * sum((y_i - p_i)^2)."""
    return float(np.mean((np.asarray(y_true, dtype=float) - np.asarray(y_prob, dtype=float)) ** 2))


def confusion_matrix_np(y_true: np.ndarray, y_pred: np.ndarray):
    """Trả về (tn, fp, fn, tp) từ nhãn thực tế và nhãn dự báo 0/1."""
    yt = np.asarray(y_true, dtype=int)
    yp = np.asarray(y_pred, dtype=int)
    tp = int(np.sum((yt == 1) & (yp == 1)))
    tn = int(np.sum((yt == 0) & (yp == 0)))
    fp = int(np.sum((yt == 0) & (yp == 1)))
    fn = int(np.sum((yt == 1) & (yp == 0)))
    return tn, fp, fn, tp


def stratified_train_test_split_np(y: np.ndarray, test_size: float = 0.20, random_state: int = 42):
    """Chia tách phân tầng 80% Train / 20% Test giữ nguyên tỷ lệ bệnh."""
    rng = np.random.default_rng(random_state)
    y = np.asarray(y, dtype=int)
    pos_idx = np.where(y == 1)[0].copy()
    neg_idx = np.where(y == 0)[0].copy()
    rng.shuffle(pos_idx)
    rng.shuffle(neg_idx)
    n_pos_test = max(1, int(round(len(pos_idx) * test_size)))
    n_neg_test = max(1, int(round(len(neg_idx) * test_size)))
    test_idx = np.concatenate([pos_idx[:n_pos_test], neg_idx[:n_neg_test]])
    train_idx = np.concatenate([pos_idx[n_pos_test:], neg_idx[n_neg_test:]])
    rng.shuffle(train_idx)
    rng.shuffle(test_idx)
    return train_idx, test_idx


def stratified_kfold_np(y: np.ndarray, n_splits: int = 5, random_state: int = 42):
    """Chia k khối phân tầng (Stratified K-Fold) thuần NumPy."""
    rng = np.random.default_rng(random_state)
    y = np.asarray(y, dtype=int)
    pos_idx = np.where(y == 1)[0].copy()
    neg_idx = np.where(y == 0)[0].copy()
    rng.shuffle(pos_idx)
    rng.shuffle(neg_idx)
    pos_folds = np.array_split(pos_idx, n_splits)
    neg_folds = np.array_split(neg_idx, n_splits)
    folds = []
    all_idx = np.arange(len(y))
    for i in range(n_splits):
        val_idx = np.concatenate([pos_folds[i], neg_folds[i]])
        tr_idx = np.setdiff1d(all_idx, val_idx)
        folds.append((tr_idx, val_idx))
    return folds


def knn_indices_np(X: np.ndarray, k: int):
    """Tìm chỉ số k láng giềng gần nhất theo khoảng cách Euclid thuần NumPy."""
    diff = X[:, None, :] - X[None, :, :]
    dist_sq = np.sum(diff ** 2, axis=2)
    np.fill_diagonal(dist_sq, np.inf)
    return np.argsort(dist_sq, axis=1)[:, :k]


def compute_sha256(filepath: str) -> str:
    """Tính mã băm SHA-256 để khóa hồ sơ dữ liệu tái lập."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def calculate_vif(df_features: pd.DataFrame) -> pd.DataFrame:
    """
    Công thức Hệ số phóng đại phương sai (Tuần 6 - Cổng 2):
    VIF_j = 1 / (1 - R_j^2), trong đó R_j^2 là hệ số xác định khi hồi quy OLS
    biến X_j theo các biến độc lập còn lại.
    """
    cols = list(df_features.columns)
    X_mat = df_features.dropna().astype(float)
    vif_rows = []
    for col in cols:
        y_j = X_mat[col].values
        other_cols = [c for c in cols if c != col]
        X_other = np.column_stack([np.ones(len(X_mat)), X_mat[other_cols].values])
        beta_ols, _, _, _ = np.linalg.lstsq(X_other, y_j, rcond=None)
        y_hat = X_other @ beta_ols
        ss_res = float(np.sum((y_j - y_hat) ** 2))
        ss_tot = float(np.sum((y_j - np.mean(y_j)) ** 2))
        r2_j = max(0.0, min(0.999999, 1.0 - ss_res / max(1e-12, ss_tot)))
        tolerance = 1.0 - r2_j
        vif_val = 1.0 / tolerance
        vif_rows.append({
            "Biến số": col,
            "R_squared_phu_thuoc": round(r2_j, 6),
            "Độ chấp nhận (Tolerance = 1 - R²)": round(tolerance, 6),
            "Hệ số VIF": round(vif_val, 4),
            "Đánh giá đa cộng tuyến (Ngưỡng VIF < 5)": "Không đa cộng tuyến (An toàn)" if vif_val < 5.0 else "CẢNH BÁO: Đa cộng tuyến cao (VIF >= 5)"
        })
    return pd.DataFrame(vif_rows)


def smote_classic_knn(X: np.ndarray, y: np.ndarray, k: int = 5, random_state: int = 42):
    """
    Thuật toán SMOTE cổ điển (Chawla et al., 2002 - Nhánh M2a, Tuần 8 - Cổng 3):
    Nội suy tuyến tính trên toàn bộ không gian biến của lớp thiểu số (Y = 1):
        x_new = x_i + lambda * (x_zi - x_i),  lambda ~ Uniform(0, 1)
    """
    rng = np.random.default_rng(random_state)
    X_maj = X[y == 0]
    X_min = X[y == 1]
    n_maj, n_min = len(X_maj), len(X_min)
    n_syn = n_maj - n_min
    if n_syn <= 0 or n_min < 2:
        return X.copy(), y.copy(), 0, np.empty((0, X.shape[1]))

    k_eff = min(k, n_min - 1)
    neighbor_indices = knn_indices_np(X_min, k_eff)

    base_idx = rng.integers(0, n_min, size=n_syn)
    nbr_choice = rng.integers(0, k_eff, size=n_syn)
    chosen_nbr_idx = neighbor_indices[base_idx, nbr_choice]
    lambdas = rng.uniform(0.0, 1.0, size=(n_syn, 1))

    X_syn = X_min[base_idx] + lambdas * (X_min[chosen_nbr_idx] - X_min[base_idx])
    X_res = np.vstack([X, X_syn])
    y_res = np.concatenate([y, np.ones(n_syn, dtype=int)])
    return X_res, y_res, n_syn, X_syn


def smote_stratified_gender(X: np.ndarray, y: np.ndarray, gender_col_idx: int = 1, k: int = 5, random_state: int = 42):
    """
    Thuật toán SMOTE phân tầng theo biến nhị phân Giới tính (Nhánh M2b - Đóng góp
    cải tiến của Nhóm 2 tại Tuần 8 - Cổng 3):
    Tách riêng lớp bệnh Nam (Gender = 1, Y = 1) và lớp bệnh Nữ (Gender = 0, Y = 1)
    trước khi tìm k láng giềng gần nhất -> Khử 100% lỗi điểm lai giới tính về 0,00%.
    """
    rng = np.random.default_rng(random_state)
    X_maj = X[y == 0]
    X_min = X[y == 1]
    n_maj, n_min = len(X_maj), len(X_min)
    n_syn_total = n_maj - n_min
    if n_syn_total <= 0 or n_min < 2:
        return X.copy(), y.copy(), 0, np.empty((0, X.shape[1]))

    g_min = np.round(X_min[:, gender_col_idx]).astype(int)
    X_min_female = X_min[g_min == 0]
    X_min_male = X_min[g_min == 1]

    prop_male = len(X_min_male) / float(n_min)
    n_syn_male = int(round(n_syn_total * prop_male))
    n_syn_female = n_syn_total - n_syn_male

    syn_parts = []
    for X_sub, n_sub, seed_offset in [(X_min_female, n_syn_female, 11), (X_min_male, n_syn_male, 29)]:
        if n_sub <= 0 or len(X_sub) == 0:
            continue
        if len(X_sub) == 1:
            syn_parts.append(np.repeat(X_sub, n_sub, axis=0))
            continue
        sub_rng = np.random.default_rng(random_state + seed_offset)
        k_eff = min(k, len(X_sub) - 1)
        neighbor_indices = knn_indices_np(X_sub, k_eff)

        base_idx = sub_rng.integers(0, len(X_sub), size=n_sub)
        nbr_choice = sub_rng.integers(0, k_eff, size=n_sub)
        chosen_nbr_idx = neighbor_indices[base_idx, nbr_choice]
        lambdas = sub_rng.uniform(0.0, 1.0, size=(n_sub, 1))
        X_sub_syn = X_sub[base_idx] + lambdas * (X_sub[chosen_nbr_idx] - X_sub[base_idx])
        syn_parts.append(X_sub_syn)

    X_syn = np.vstack(syn_parts) if syn_parts else np.empty((0, X.shape[1]))
    X_res = np.vstack([X, X_syn])
    y_res = np.concatenate([y, np.ones(len(X_syn), dtype=int)])
    return X_res, y_res, len(X_syn), X_syn


def compute_class_weights_and_kish_ess(y: np.ndarray):
    """
    Công thức Trọng số lớp cân bằng (Nhánh M3) và Cỡ mẫu hiệu dụng Kish (1965):
        w_1 = N / (2 * N_1),   w_0 = N / (2 * N_0)
        ESS_Kish = (sum w_i)^2 / sum(w_i^2)
    """
    n_total = len(y)
    n_pos = int(np.sum(y == 1))
    n_neg = n_total - n_pos
    w1 = n_total / (2.0 * max(1, n_pos))
    w0 = n_total / (2.0 * max(1, n_neg))
    weights = np.where(y == 1, w1, w0)
    ess_kish = (np.sum(weights) ** 2) / np.sum(weights ** 2)
    ess_ratio = (ess_kish / float(n_total)) * 100.0
    return w0, w1, weights, ess_kish, ess_ratio


def solve_irls_logistic(X_const: np.ndarray, y: np.ndarray, sample_weights: np.ndarray = None, max_iter: int = 100, tol: float = 1e-8):
    """
    Giải phương trình Hợp lý cực đại (MLE) cho Hồi quy Logistic bằng thuật toán
    Newton–Raphson / IRLS (Iteratively Reweighted Least Squares):
        β^(t+1) = β^(t) + (X^T W X)^(-1) X^T [w * (y - p)]
    Trả về nghiệm β, sai số chuẩn SE (dùng ma trận Sandwich Huber–White nếu có sample_weights).
    """
    n, k = X_const.shape
    y = np.asarray(y, dtype=float)
    w = np.ones(n, dtype=float) if sample_weights is None else np.asarray(sample_weights, dtype=float)
    beta = np.zeros(k, dtype=float)
    p_init = np.clip(np.average(y, weights=w), 1e-4, 1.0 - 1e-4)
    beta[0] = math.log(p_init / (1.0 - p_init))

    for _ in range(max_iter):
        eta = X_const @ beta
        p = expit(eta)
        v = np.clip(p * (1.0 - p), 1e-10, None)
        wv = w * v
        grad = X_const.T @ (w * (y - p))
        hess = X_const.T @ (X_const * wv[:, None])
        try:
            step = np.linalg.solve(hess, grad)
        except np.linalg.LinAlgError:
            step = np.linalg.pinv(hess) @ grad
        beta_new = beta + step
        if np.max(np.abs(step)) < tol:
            beta = beta_new
            break
        beta = beta_new

    p_final = expit(X_const @ beta)
    v_final = np.clip(p_final * (1.0 - p_final), 1e-10, None)
    hess_final = X_const.T @ (X_const * (w * v_final)[:, None])
    bread = np.linalg.pinv(hess_final)

    if sample_weights is not None:
        # Ma trận hiệp phương sai vững Huber–White Sandwich: V = Bread * Meat * Bread
        resid_sq = (w * (y - p_final)) ** 2
        meat = X_const.T @ (X_const * resid_sq[:, None])
        cov_mat = bread @ meat @ bread
    else:
        cov_mat = bread

    bse = np.sqrt(np.maximum(1e-15, np.diag(cov_mat)))
    return beta, bse


def fit_logistic_mle(X_raw: np.ndarray, y: np.ndarray, feature_names: list, sample_weights: np.ndarray = None):
    """
    Ước lượng Hợp lý cực đại (MLE) cho Hồi quy Logistic (Tuần 9 - Cổng 4).
    """
    X_const = np.column_stack([np.ones(len(X_raw)), np.asarray(X_raw, dtype=float)])
    params, bse = solve_irls_logistic(X_const, y, sample_weights=sample_weights)
    z_vals = params / bse
    p_vals = 2.0 * (1.0 - stats.norm.cdf(np.abs(z_vals)))
    ci_low = params - 1.959964 * bse
    ci_high = params + 1.959964 * bse

    step_map = {"Age": 10.0, "Gender_Male": 1.0, "BMI": 5.0}
    names = ["Intercept (β₀)"] + list(feature_names)
    rows = []
    for idx, nm in enumerate(names):
        b_i = float(params[idx])
        se_i = float(bse[idx])
        z_i = float(z_vals[idx])
        p_i = float(p_vals[idx])
        l_i = float(ci_low[idx])
        u_i = float(ci_high[idx])

        if idx == 0:
            or_1 = np.nan
            or_1_l, or_1_u = np.nan, np.nan
            step_val = np.nan
            or_step, or_step_l, or_step_u = np.nan, np.nan, np.nan
        else:
            or_1 = math.exp(b_i)
            or_1_l, or_1_u = math.exp(l_i), math.exp(u_i)
            f_key = feature_names[idx - 1]
            step_val = step_map.get(f_key, 1.0)
            or_step = math.exp(b_i * step_val)
            or_step_l = math.exp(l_i * step_val)
            or_step_u = math.exp(u_i * step_val)

        rows.append({
            "Tham số": nm,
            "Beta (β)": round(b_i, 6),
            "SE": round(se_i, 6),
            "Wald Z": round(z_i, 4),
            "p-value": p_i,
            "OR (1 đơn vị)": round(or_1, 4) if not np.isnan(or_1) else None,
            "OR_1_CI95_Low": round(or_1_l, 4) if not np.isnan(or_1_l) else None,
            "OR_1_CI95_High": round(or_1_u, 4) if not np.isnan(or_1_u) else None,
            "Bước nhảy lâm sàng": step_val if not np.isnan(step_val) else None,
            "OR (Bước nhảy)": round(or_step, 4) if not np.isnan(or_step) else None,
            "OR_Step_CI95_Low": round(or_step_l, 4) if not np.isnan(or_step_l) else None,
            "OR_Step_CI95_High": round(or_step_u, 4) if not np.isnan(or_step_u) else None,
        })

    return {
        "intercept": float(params[0]),
        "coefs": [float(c) for c in params[1:]],
        "bse": [float(s) for s in bse],
        "pvalues": [float(pv) for pv in p_vals],
        "table": pd.DataFrame(rows),
    }


def predict_prob_from_params(X_raw: np.ndarray, intercept: float, coefs: list, delta_beta0_correction: float = 0.0):
    """
    Dự báo logit và xác suất P(Y=1|X):
        Logit(x) = (β₀ - Δβ₀) + β₁*Age + β₂*Gender_Male + β₃*BMI
        P(Y=1|X) = 1 / (1 + exp(-Logit(x)))
    Khi delta_beta0_correction = ln[(1 - π_train)/π_train], đây chính là công thức
    Hiệu chỉnh tiên nghiệm King & Zeng (2001) (Prior Correction).
    """
    coefs_arr = np.asarray(coefs, dtype=float)
    lin_pred = (float(intercept) - float(delta_beta0_correction)) + np.dot(X_raw, coefs_arr)
    probs = expit(lin_pred)
    return lin_pred, probs


def delong_roc_test(y_true: np.ndarray, p1: np.ndarray, p2: np.ndarray):
    """
    Kiểm định phi tham số cặp DeLong et al. (1988) so sánh 2 đường cong ROC
    trên cùng một tập mẫu kiểm tra (Tuần 10 - Cổng 5).
    """
    y_true = np.asarray(y_true, dtype=int)
    pos = y_true == 1
    neg = y_true == 0
    n_pos = int(np.sum(pos))
    n_neg = int(np.sum(neg))
    if n_pos < 2 or n_neg < 2:
        return 0.0, 1.0

    def structural_components(preds):
        x_pos = preds[pos]
        y_neg = preds[neg]
        diff = x_pos[:, None] - y_neg[None, :]
        mat = np.where(diff > 0, 1.0, np.where(diff == 0, 0.5, 0.0))
        auc_val = float(np.mean(mat))
        v10 = np.mean(mat, axis=1)
        v01 = np.mean(mat, axis=0)
        return auc_val, v10, v01

    auc1, v10_1, v01_1 = structural_components(np.asarray(p1, dtype=float))
    auc2, v10_2, v01_2 = structural_components(np.asarray(p2, dtype=float))

    d10 = v10_1 - v10_2
    d01 = v01_1 - v01_2
    var_d = (np.var(d10, ddof=1) / n_pos) + (np.var(d01, ddof=1) / n_neg)
    if var_d <= 1e-15:
        return 0.0, 1.0
    z_stat = (auc1 - auc2) / math.sqrt(var_d)
    p_val = 2.0 * (1.0 - stats.norm.cdf(abs(z_stat)))
    return float(z_stat), float(p_val)


def hosmer_lemeshow_test(y_true: np.ndarray, y_prob: np.ndarray, g: int = 10):
    """
    Kiểm định độ phù hợp hiệu chuẩn Hosmer–Lemeshow (chia 10 nhóm phân vị xác suất).
    p_HL > 0.05 chứng tỏ xác suất dự báo khớp tốt với tỷ lệ bệnh thực tế.
    """
    df_hl = pd.DataFrame({"y": y_true, "p": np.clip(y_prob, 1e-7, 1.0 - 1e-7)})
    try:
        df_hl["bin"] = pd.qcut(df_hl["p"], q=g, duplicates="drop")
    except Exception:
        df_hl["bin"] = pd.cut(df_hl["p"], bins=g)

    hl_stat = 0.0
    n_bins = 0
    for _, grp in df_hl.groupby("bin", observed=False):
        n_g = len(grp)
        if n_g == 0:
            continue
        n_bins += 1
        o_1 = float(grp["y"].sum())
        e_1 = float(grp["p"].sum())
        o_0 = n_g - o_1
        e_0 = n_g - e_1
        if e_1 > 1e-9:
            hl_stat += ((o_1 - e_1) ** 2) / e_1
        if e_0 > 1e-9:
            hl_stat += ((o_0 - e_0) ** 2) / e_0

    dof = max(1, n_bins - 2)
    p_val = 1.0 - stats.chi2.cdf(hl_stat, dof)
    return float(hl_stat), int(dof), float(p_val)


def compute_calibration_slope_intercept(y_true: np.ndarray, y_prob: np.ndarray):
    """Tính độ dốc hiệu chuẩn (Calibration Slope) và hệ số chặn hiệu chuẩn (CITL)."""
    p_clip = np.clip(y_prob, 1e-6, 1.0 - 1e-6)
    lp = logit(p_clip)
    try:
        # Calibration Slope: hồi quy logistic Y theo [1, logit(p)]
        X_sl = np.column_stack([np.ones(len(lp)), lp])
        beta_sl, _ = solve_irls_logistic(X_sl, y_true)
        cal_slope = float(beta_sl[1])
        # Calibration-in-the-large (CITL): giải sum(y - expit(gamma + lp)) = 0
        gamma = 0.0
        for _ in range(30):
            p_g = expit(gamma + lp)
            grad = float(np.sum(y_true - p_g))
            hess = float(np.sum(np.clip(p_g * (1.0 - p_g), 1e-10, None)))
            step = grad / max(1e-10, hess)
            gamma += step
            if abs(step) < 1e-7:
                break
        citl = float(gamma)
    except Exception:
        cal_slope, citl = 1.0, 0.0
    return citl, cal_slope


def evaluate_predictions_all_metrics(
    model_label: str,
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float,
    ref_prob_m1: np.ndarray = None,
    dca_tau: float = 0.15
) -> dict:
    """
    Tính toàn bộ hệ thống chỉ số đánh giá 4 trụ cột TRIPOD+AI (Tuần 10 - Cổng 5):
    1. Phân biệt (Discrimination): ROC-AUC, DeLong p-value, PR-AUC.
    2. Phân loại tại ngưỡng τ: Accuracy, Sensitivity (Recall), Specificity, PPV, NPV, F1, Youden's J.
    3. Hiệu chuẩn (Calibration): Brier Score, Xác suất dự báo TB, CITL, Calibration Slope, Hosmer-Lemeshow p.
    4. Tính hữu dụng lâm sàng (Clinical Utility): Lợi ích ròng DCA tại ngưỡng τ = 0,0835 và τ = 0,15.
    """
    y_true = np.asarray(y_true, dtype=int)
    y_prob = np.asarray(y_prob, dtype=float)
    n_total = len(y_true)

    roc_auc = float(roc_auc_score_np(y_true, y_prob))
    pr_auc = pr_auc_score_np(y_true, y_prob)

    if ref_prob_m1 is not None:
        z_delong, p_delong = delong_roc_test(y_true, y_prob, ref_prob_m1)
    else:
        z_delong, p_delong = 0.0, 1.0

    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix_np(y_true, y_pred)

    acc = (tp + tn) / float(n_total)
    sens = tp / float(max(1, tp + fn))
    spec = tn / float(max(1, tn + fp))
    ppv = tp / float(max(1, tp + fp))
    npv = tn / float(max(1, tn + fn))
    f1 = (2.0 * ppv * sens) / float(max(1e-9, ppv + sens))
    bal_acc = 0.5 * (sens + spec)
    youden_j = sens + spec - 1.0

    brier = float(brier_score_np(y_true, y_prob))
    mean_prob = float(np.mean(y_prob))
    actual_prev = float(np.mean(y_true))
    citl, cal_slope = compute_calibration_slope_intercept(y_true, y_prob)
    hl_chi2, hl_df, hl_p = hosmer_lemeshow_test(y_true, y_prob)

    # Lợi ích ròng DCA tại ngưỡng dca_tau (mặc định 0.15)
    pred_dca = (y_prob >= dca_tau).astype(int)
    tn_d, fp_d, fn_d, tp_d = confusion_matrix_np(y_true, pred_dca)
    nb_dca = (tp_d / float(n_total)) - (fp_d / float(n_total)) * (dca_tau / (1.0 - dca_tau))

    return {
        "Mô hình & Cấu hình ngưỡng": model_label,
        "Ngưỡng cắt (τ)": round(threshold, 4),
        "ROC-AUC": round(roc_auc, 4),
        "DeLong Z": round(z_delong, 4),
        "DeLong p-value": round(p_delong, 4),
        "PR-AUC": round(pr_auc, 4),
        "Accuracy (%)": round(acc * 100, 2),
        "Sensitivity / Recall (%)": round(sens * 100, 2),
        "Specificity (%)": round(spec * 100, 2),
        "Precision / PPV (%)": round(ppv * 100, 2),
        "NPV (%)": round(npv * 100, 2),
        "F1-Score (%)": round(f1 * 100, 2),
        "Balanced Accuracy (%)": round(bal_acc * 100, 2),
        "Youden's J": round(youden_j, 4),
        "TP": int(tp), "FP": int(fp), "TN": int(tn), "FN": int(fn),
        "Xác suất dự báo TB (%)": round(mean_prob * 100, 2),
        "Tỷ lệ bệnh thực tế (%)": round(actual_prev * 100, 2),
        "Brier Score": round(brier, 4),
        "Calibration Intercept (CITL)": round(citl, 4),
        "Calibration Slope": round(cal_slope, 4),
        "Hosmer-Lemeshow Chi²": round(hl_chi2, 4),
        "Hosmer-Lemeshow p-value": round(hl_p, 4),
        "Net Benefit DCA (τ=0,15)": round(nb_dca, 4),
    }


def classify_clinical_triage_3tiers(prob_m1: np.ndarray, tau_bayes: float = 0.0835, tau_high: float = 0.15):
    """
    Phác đồ phân luồng sàng lọc lâm sàng 3 tầng (Tuần 12 - Cổng 6):
    - Tầng 1 (Nguy cơ thấp: p < τ*): Loại trừ an toàn tại trạm y tế xã (NPV ~ 98,4%).
    - Tầng 2 (Nguy cơ trung bình: τ* <= p < 0,15): Khám tai mũi họng cơ bản, hẹn đo định kỳ.
    - Tầng 3 (Nguy cơ cao: p >= 0,15): Ưu tiên chuyển tuyến đo thính lực đơn âm trong buồng cách âm.
    """
    tiers = []
    actions = []
    for p in prob_m1:
        if p < tau_bayes:
            tiers.append("Tầng 1: Nguy cơ thấp")
            actions.append(f"Loại trừ an toàn tại tuyến cơ sở (p < {tau_bayes*100:.2f}%)")
        elif p < tau_high:
            tiers.append("Tầng 2: Nguy cơ trung bình")
            actions.append("Khám Tai Mũi Họng cơ bản, kiểm tra ống tai & theo dõi định kỳ")
        else:
            tiers.append("Tầng 3: Nguy cơ cao")
            actions.append("Chỉ định chuyển tuyến đo thính lực đơn âm trong buồng cách âm")
    return tiers, actions


# ==============================================================================
# PHẦN 2: BỘ NHẬN DIỆN THÔNG MINH & CHUẨN HÓA FILE EXCEL ĐẦU VÀO (CỔNG 1)
# ==============================================================================

def detect_and_prepare_input_excel(filepath: str):
    """
    Tự động nhận diện file Excel / CSV người dùng đưa vào thuộc 1 trong 3 dạng:
    - Dạng 1 ("RAW_AUDIOMETRY"): Có các cột tần số thính lực 500, 1000, 2000, 4000 Hz
      (AUXU... hoặc L500, R500...) còn chứa mã lỗi 666, 888, NaN.
    - Dạng 2 ("LABELED_DATASET"): Đã có cột Tuổi, Giới tính, BMI kèm theo cột
      PTA4_better hoặc cột nhãn nhị phân Hearing_Loss / Y.
    - Dạng 3 ("NEW_PATIENTS_UNLABELED"): Chỉ có 3 cột Tuổi, Giới tính, BMI (chưa có nhãn).
    """
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".csv":
        df_in = pd.read_csv(filepath)
    else:
        df_in = pd.read_excel(filepath)

    orig_rows = len(df_in)
    col_map_lower = {str(c).strip().lower(): c for c in df_in.columns}

    def find_col(candidates):
        for cand in candidates:
            if cand.lower() in col_map_lower:
                return col_map_lower[cand.lower()]
        for k_low, orig_c in col_map_lower.items():
            for cand in candidates:
                if cand.lower() in k_low:
                    return orig_c
        return None

    # 1. Tìm cột ID, Tuổi, Giới tính, BMI
    id_col = find_col(["SEQN", "ID", "Ma_BN", "Patient_ID", "STT", "Ma_so"])
    age_col = find_col(["Age", "RIDAGEYR", "Tuoi", "Tuổi", "Age_num", "Nam_tuoi"])
    gender_col = find_col(["Gender_Male", "RIAGENDR", "Gender", "Sex", "Gioi_tinh", "Giới tính", "Gioi", "Nam"])
    bmi_col = find_col(["BMI", "BMXBMI", "Chi_so_khoi", "Chỉ số khối"])

    if age_col is None or gender_col is None or bmi_col is None:
        raise ValueError(
            f"File Excel '{os.path.basename(filepath)}' thiếu một trong 3 cột cơ bản (Tuổi, Giới tính, BMI). "
            f"Các cột hiện có trong file: {list(df_in.columns)}"
        )

    df_work = df_in.copy()
    if id_col is not None:
        df_work["SEQN"] = df_work[id_col]
    else:
        df_work["SEQN"] = np.arange(1, len(df_work) + 1)

    # Chuẩn hóa Tuổi & BMI sang số thực
    df_work["Age"] = pd.to_numeric(df_work[age_col], errors="coerce")
    df_work["BMI"] = pd.to_numeric(df_work[bmi_col], errors="coerce")
    # Khử mã lỗi 666/888 nếu lỡ xuất hiện ở cột BMI hoặc Age
    df_work.loc[df_work["BMI"].isin([666, 888, 999]) | (df_work["BMI"] > 100) | (df_work["BMI"] < 10), "BMI"] = np.nan

    # Chuẩn hóa Giới tính về Gender_Male (1 = Nam, 0 = Nữ)
    raw_g = df_work[gender_col]
    if pd.api.types.is_numeric_dtype(raw_g):
        uniq_g = set(raw_g.dropna().unique())
        # Chuẩn NHANES: 1 = Nam, 2 = Nữ
        if uniq_g.issubset({1, 2, 1.0, 2.0}) and 2 in uniq_g:
            df_work["Gender_Male"] = np.where(raw_g == 1, 1, np.where(raw_g == 2, 0, np.nan))
        else:
            df_work["Gender_Male"] = pd.to_numeric(raw_g, errors="coerce")
    else:
        g_str = raw_g.astype(str).str.strip().str.lower()
        df_work["Gender_Male"] = np.where(
            g_str.isin(["1", "1.0", "nam", "male", "m"]), 1,
            np.where(g_str.isin(["0", "0.0", "2", "2.0", "nu", "nữ", "female", "f"]), 0, np.nan)
        )

    # 2. Kiểm tra xem có phải DẠNG 1 (Dữ liệu thô có các cột tần số thính lực AUXU...) không
    aux_cols_r = {
        500: find_col(["AUXU500R", "R500", "Right_500"]),
        1000: find_col(["AUXU1K1R", "AUXU1000R", "R1000", "Right_1000"]),
        1001: find_col(["AUXU1K2R", "R1000_2"]),
        2000: find_col(["AUXU2KR", "AUXU2000R", "R2000", "Right_2000"]),
        4000: find_col(["AUXU4KR", "AUXU4000R", "R4000", "Right_4000"]),
    }
    aux_cols_l = {
        500: find_col(["AUXU500L", "L500", "Left_500"]),
        1000: find_col(["AUXU1K1L", "AUXU1000L", "L1000", "Left_1000"]),
        1001: find_col(["AUXU1K2L", "L1000_2"]),
        2000: find_col(["AUXU2KL", "AUXU2000L", "L2000", "Left_2000"]),
        4000: find_col(["AUXU4KL", "AUXU4000L", "L4000", "Left_4000"]),
    }
    has_raw_audiometry = all(aux_cols_r[f] is not None for f in [500, 1000, 2000, 4000]) and all(
        aux_cols_l[f] is not None for f in [500, 1000, 2000, 4000]
    )

    gate1_audit = {
        "input_file": os.path.basename(filepath),
        "total_raw_rows": orig_rows,
        "codes_666_888_cleaned": 0,
        "retest_1khz_r_right": None,
        "retest_1khz_r_left": None,
    }

    if has_raw_audiometry:
        mode_detected = "RAW_AUDIOMETRY"
        all_aud_cols = [c for c in list(aux_cols_r.values()) + list(aux_cols_l.values()) if c is not None]
        cnt_666_888 = 0
        for ac in all_aud_cols:
            s_num = pd.to_numeric(df_work[ac], errors="coerce")
            mask_err = s_num.isin([666, 888, 999, -666, -888]) | (s_num > 130) | (s_num < -20)
            cnt_666_888 += int(mask_err.sum())
            df_work[ac] = s_num.mask(mask_err, np.nan)
        gate1_audit["codes_666_888_cleaned"] = cnt_666_888

        # Kiểm định độ tin cậy đo lặp 1 kHz (Test-Retest Reliability)
        if aux_cols_r[1001] is not None:
            valid_r = df_work[[aux_cols_r[1000], aux_cols_r[1001]]].dropna()
            if len(valid_r) > 5:
                gate1_audit["retest_1khz_r_right"] = round(float(valid_r.iloc[:, 0].corr(valid_r.iloc[:, 1])), 4)
            r_1k = df_work[[aux_cols_r[1000], aux_cols_r[1001]]].mean(axis=1)
        else:
            r_1k = df_work[aux_cols_r[1000]]

        if aux_cols_l[1001] is not None:
            valid_l = df_work[[aux_cols_l[1000], aux_cols_l[1001]]].dropna()
            if len(valid_l) > 5:
                gate1_audit["retest_1khz_r_left"] = round(float(valid_l.iloc[:, 0].corr(valid_l.iloc[:, 1])), 4)
            l_1k = df_work[[aux_cols_l[1000], aux_cols_l[1001]]].mean(axis=1)
        else:
            l_1k = df_work[aux_cols_l[1000]]

        df_work["PTA4_Right"] = (df_work[aux_cols_r[500]] + r_1k + df_work[aux_cols_r[2000]] + df_work[aux_cols_r[4000]]) / 4.0
        df_work["PTA4_Left"] = (df_work[aux_cols_l[500]] + l_1k + df_work[aux_cols_l[2000]] + df_work[aux_cols_l[4000]]) / 4.0
        df_work["PTA4_better"] = np.minimum(df_work["PTA4_Right"], df_work["PTA4_Left"])
        df_work["Hearing_Loss"] = np.where(
            df_work["PTA4_better"].notna(),
            (df_work["PTA4_better"] > 25.0).astype(int),
            np.nan
        )

    else:
        # Kiểm tra xem có cột PTA4 hoặc cột nhãn Hearing_Loss không
        pta4_col = find_col(["PTA4_better", "PTA4", "Nguong_nghe_PTA4"])
        label_col = find_col(["Hearing_Loss", "Suy_giam_thinh_luc", "Benh", "Label", "Target", "Y"])

        if pta4_col is not None:
            s_pta = pd.to_numeric(df_work[pta4_col], errors="coerce")
            mask_err = s_pta.isin([666, 888, 999]) | (s_pta > 130) | (s_pta < -20)
            gate1_audit["codes_666_888_cleaned"] = int(mask_err.sum())
            df_work["PTA4_better"] = s_pta.mask(mask_err, np.nan)
        else:
            df_work["PTA4_better"] = np.nan

        if label_col is not None:
            raw_y = df_work[label_col]
            if pd.api.types.is_numeric_dtype(raw_y):
                df_work["Hearing_Loss"] = pd.to_numeric(raw_y, errors="coerce")
            else:
                y_str = raw_y.astype(str).str.strip().str.lower()
                df_work["Hearing_Loss"] = np.where(
                    y_str.isin(["1", "1.0", "co", "có", "benh", "bệnh", "yes", "true", "suy giảm"]), 1,
                    np.where(y_str.isin(["0", "0.0", "khong", "không", "khoe", "khỏe", "no", "false", "bình thường"]), 0, np.nan)
                )
            mode_detected = "LABELED_DATASET"
        elif pta4_col is not None and df_work["PTA4_better"].notna().sum() > 0:
            df_work["Hearing_Loss"] = np.where(
                df_work["PTA4_better"].notna(),
                (df_work["PTA4_better"] > 25.0).astype(int),
                np.nan
            )
            mode_detected = "LABELED_DATASET"
        else:
            df_work["Hearing_Loss"] = np.nan
            mode_detected = "NEW_PATIENTS_UNLABELED"

    gate1_audit["mode_detected"] = mode_detected
    return df_work, mode_detected, gate1_audit


# ==============================================================================
# PHẦN 3: QUY TRÌNH CHẠY XUYÊN SUỐT 6 CỔNG (FULL PIPELINE TUẦN 1 -> TUẦN 12)
# ==============================================================================

def run_full_12_week_pipeline(
    input_excel_path: str,
    output_dir: str = None,
    n_bootstrap: int = 1200,
    random_state: int = 42
):
    """
    Hàm điều phối trung tâm xử lý bất kỳ file Excel nào được đưa vào:
    - Nếu file Excel có nhãn (Dạng 1 hoặc Dạng 2 với đủ số mẫu >= 50 ca và >= 10 ca bệnh):
      Chạy toàn bộ 6 cổng (Tuần 1 đến Tuần 12), huấn luyện 4 nhánh M1, M2a, M2b, M3,
      kiểm định giả thuyết H1, H2, H3, chạy 5-fold CV, chấm điểm tập Test, chạy
      Bootstrap phân tầng, đối chiếu độ nhạy Complete-Case, lưu tham số mô hình
      và xuất Báo cáo Excel tổng hợp đa sheet + 8 Biểu đồ 300 DPI.
    - Nếu file Excel là danh sách bệnh nhân mới chưa có nhãn (Dạng 3) hoặc cỡ mẫu nhỏ:
      Tự động tải bộ tham số chuẩn của Nhóm 2 (học từ 3.426 ca NHANES) để dự báo
      xác suất suy giảm thính lực trên cả 4 nhánh (trước & sau hiệu chỉnh King-Zeng)
      và phân loại theo Phác đồ 3 tầng.
    """
    t0 = time.time()
    if output_dir is None:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = os.path.splitext(os.path.basename(input_excel_path))[0]
        output_dir = os.path.join(BASE_DIR, "ket_qua_xu_ly_excel", f"{base_name}_{ts}")
    os.makedirs(output_dir, exist_ok=True)
    charts_dir = os.path.join(output_dir, "bieu_do_300dpi")
    os.makedirs(charts_dir, exist_ok=True)

    print("=" * 80)
    print("HỆ THỐNG MÔ HÌNH TỔNG HỢP 12 TUẦN (6 CỔNG KIỂM TRA) — NHÓM 2 ĐHBK HÀ NỘI")
    print(f"• File đầu vào : {input_excel_path}")
    print(f"• Thư mục xuất : {output_dir}")
    print("=" * 80)

    df_work, mode_detected, gate1_audit = detect_and_prepare_input_excel(input_excel_path)
    valid_labeled = df_work.dropna(subset=["Age", "Gender_Male", "Hearing_Loss"]).copy()
    n_labeled = len(valid_labeled)
    n_pos_labeled = int((valid_labeled["Hearing_Loss"] == 1).sum()) if n_labeled > 0 else 0

    can_run_full_training = (mode_detected in ("RAW_AUDIOMETRY", "LABELED_DATASET")) and (n_labeled >= 50) and (n_pos_labeled >= 10)

    if not can_run_full_training:
        print(f"[CHẾ ĐỘ DỰ BÁO BỆNH NHÂN MỚI - INFERENCE MODE] Phát hiện {len(df_work)} bản ghi cần dự báo sàng lọc.")
        return run_inference_on_new_patients(df_work, input_excel_path, output_dir, charts_dir)

    print(f"[CHẾ ĐỘ HUẤN LUYỆN & KIỂM ĐỊNH 6 CỔNG] Định dạng: {mode_detected} | Mẫu hợp lệ: N = {n_labeled} ({n_pos_labeled} ca bệnh = {n_pos_labeled/n_labeled*100:.2f}%)")

    # --------------------------------------------------------------------------
    # CỔNG 1 (TUẦN 1–5): LỌC MẪU SẠCH, TẠO NHÃN PTA4 & THỐNG KÊ MÔ TẢ (BẢNG 1)
    # --------------------------------------------------------------------------
    # Nếu là dữ liệu thô có фильтр tuổi 20-69, áp dụng bộ lọc tuổi 20-69 như NHANES
    if mode_detected == "RAW_AUDIOMETRY":
        valid_labeled = valid_labeled[(valid_labeled["Age"] >= 20) & (valid_labeled["Age"] <= 69)].copy()

    valid_labeled["Hearing_Loss"] = valid_labeled["Hearing_Loss"].astype(int)
    valid_labeled["Gender_Male"] = valid_labeled["Gender_Male"].astype(int)
    N_total = len(valid_labeled)
    N_pos = int((valid_labeled["Hearing_Loss"] == 1).sum())
    N_neg = N_total - N_pos
    prev_total = N_pos / float(N_total)

    # Bảng 1: Thống kê mô tả & Kiểm định đơn biến (Welch t-test & Chi-square)
    grp0 = valid_labeled[valid_labeled["Hearing_Loss"] == 0]
    grp1 = valid_labeled[valid_labeled["Hearing_Loss"] == 1]

    t_age, p_age = stats.ttest_ind(grp1["Age"].dropna(), grp0["Age"].dropna(), equal_var=False)
    t_bmi, p_bmi = stats.ttest_ind(grp1["BMI"].dropna(), grp0["BMI"].dropna(), equal_var=False)
    ct_gender = pd.crosstab(valid_labeled["Gender_Male"], valid_labeled["Hearing_Loss"])
    chi2_g, p_g, _, _ = stats.chi2_contingency(ct_gender)

    desc_rows = [
        {
            "Biến số": "Tuổi — Age (năm)",
            "Toàn mẫu (Mean ± SD)": f"{valid_labeled['Age'].mean():.2f} ± {valid_labeled['Age'].std():.2f}",
            "Toàn mẫu (Median [IQR])": f"{valid_labeled['Age'].median():.2f} [{valid_labeled['Age'].quantile(0.25):.2f} – {valid_labeled['Age'].quantile(0.75):.2f}]",
            f"Nhóm Khỏe Y=0 (n={N_neg})": f"{grp0['Age'].mean():.2f} ± {grp0['Age'].std():.2f}",
            f"Nhóm Bệnh Y=1 (n={N_pos})": f"{grp1['Age'].mean():.2f} ± {grp1['Age'].std():.2f}",
            "Thống kê kiểm định": f"t = {t_age:.4f}",
            "p-value": float(p_age),
        },
        {
            "Biến số": "Giới tính Nam — Gender_Male (%)",
            "Toàn mẫu (Mean ± SD)": f"{valid_labeled['Gender_Male'].mean()*100:.2f}% ({int(valid_labeled['Gender_Male'].sum())} ca)",
            "Toàn mẫu (Median [IQR])": "Biến nhị phân (0=Nữ, 1=Nam)",
            f"Nhóm Khỏe Y=0 (n={N_neg})": f"{grp0['Gender_Male'].mean()*100:.2f}% ({int(grp0['Gender_Male'].sum())} ca)",
            f"Nhóm Bệnh Y=1 (n={N_pos})": f"{grp1['Gender_Male'].mean()*100:.2f}% ({int(grp1['Gender_Male'].sum())} ca)",
            "Thống kê kiểm định": f"Chi² = {chi2_g:.4f}",
            "p-value": float(p_g),
        },
        {
            "Biến số": "Chỉ số khối — BMI (kg/m²)",
            "Toàn mẫu (Mean ± SD)": f"{valid_labeled['BMI'].mean():.2f} ± {valid_labeled['BMI'].std():.2f}",
            "Toàn mẫu (Median [IQR])": f"{valid_labeled['BMI'].median():.2f} [{valid_labeled['BMI'].quantile(0.25):.2f} – {valid_labeled['BMI'].quantile(0.75):.2f}]",
            f"Nhóm Khỏe Y=0 (n={N_neg})": f"{grp0['BMI'].mean():.2f} ± {grp0['BMI'].std():.2f}",
            f"Nhóm Bệnh Y=1 (n={N_pos})": f"{grp1['BMI'].mean():.2f} ± {grp1['BMI'].std():.2f}",
            "Thống kê kiểm định": f"t = {t_bmi:.4f}",
            "p-value": float(p_bmi),
        },
    ]
    if valid_labeled["PTA4_better"].notna().sum() > 10:
        t_pta, p_pta = stats.ttest_ind(grp1["PTA4_better"].dropna(), grp0["PTA4_better"].dropna(), equal_var=False)
        desc_rows.append({
            "Biến số": "Ngưỡng nghe PTA4 tai tốt hơn (dB HL)",
            "Toàn mẫu (Mean ± SD)": f"{valid_labeled['PTA4_better'].mean():.2f} ± {valid_labeled['PTA4_better'].std():.2f}",
            "Toàn mẫu (Median [IQR])": f"{valid_labeled['PTA4_better'].median():.2f} [{valid_labeled['PTA4_better'].quantile(0.25):.2f} – {valid_labeled['PTA4_better'].quantile(0.75):.2f}]",
            f"Nhóm Khỏe Y=0 (n={N_neg})": f"{grp0['PTA4_better'].mean():.2f} ± {grp0['PTA4_better'].std():.2f}",
            f"Nhóm Bệnh Y=1 (n={N_pos})": f"{grp1['PTA4_better'].mean():.2f} ± {grp1['PTA4_better'].std():.2f}",
            "Thống kê kiểm định": f"t = {t_pta:.4f}",
            "p-value": float(p_pta),
        })
    df_table1_desc = pd.DataFrame(desc_rows)

    # --------------------------------------------------------------------------
    # CỔNG 2 (TUẦN 6–7): CHIA TÁCH PHÂN TẦNG 80/20, MA TRẬN TƯƠNG QUAN & BẢNG VIF
    # --------------------------------------------------------------------------
    y_all = valid_labeled["Hearing_Loss"].values
    train_idx, test_idx = stratified_train_test_split_np(y_all, test_size=0.20, random_state=random_state)

    df_train = valid_labeled.iloc[train_idx].copy().reset_index(drop=True)
    df_test = valid_labeled.iloc[test_idx].copy().reset_index(drop=True)

    # Kiểm định tính đồng nhất giữa Train và Test
    _, p_split_age = stats.ttest_ind(df_train["Age"].dropna(), df_test["Age"].dropna(), equal_var=False)
    _, p_split_bmi = stats.ttest_ind(df_train["BMI"].dropna(), df_test["BMI"].dropna(), equal_var=False)

    # --------------------------------------------------------------------------
    # CỔNG 3 (TUẦN 8): KIỂM TOÁN DỮ LIỆU KHUYẾT MAR, CHUẨN HÓA 1 CHIỀU, SMOTE & KISH ESS
    # --------------------------------------------------------------------------
    n_miss_train = int(df_train["BMI"].isna().sum())
    n_miss_test = int(df_test["BMI"].isna().sum())
    bmi_median_train = float(df_train["BMI"].median())

    if n_miss_train >= 2:
        age_miss = df_train.loc[df_train["BMI"].isna(), "Age"]
        age_obs = df_train.loc[df_train["BMI"].notna(), "Age"]
        _, p_mar_age = stats.ttest_ind(age_miss, age_obs, equal_var=False)
        prev_miss = float(df_train.loc[df_train["BMI"].isna(), "Hearing_Loss"].mean())
        prev_obs = float(df_train.loc[df_train["BMI"].notna(), "Hearing_Loss"].mean())
    else:
        p_mar_age = 1.0
        prev_miss = 0.0
        prev_obs = float(df_train["Hearing_Loss"].mean())

    # Điền trung vị một chiều từ tập Train
    df_train["BMI_clean"] = df_train["BMI"].fillna(bmi_median_train)
    df_test["BMI_clean"] = df_test["BMI"].fillna(bmi_median_train)

    # Tính Ma trận tương quan & Bảng VIF trên tập Train sạch
    feature_cols_clean = ["Age", "Gender_Male", "BMI_clean"]
    df_vif = calculate_vif(df_train[feature_cols_clean].rename(columns={"BMI_clean": "BMI"}))
    corr_cols = ["Age", "Gender_Male", "BMI_clean", "Hearing_Loss"]
    if df_train["PTA4_better"].notna().sum() > 10:
        corr_cols.insert(3, "PTA4_better")
    df_corr = df_train[corr_cols].rename(columns={"BMI_clean": "BMI"}).corr().round(4)

    # Chuẩn hóa Z-score một chiều từ tập Train
    age_mean_tr, age_std_tr = float(df_train["Age"].mean()), float(df_train["Age"].std())
    bmi_mean_tr, bmi_std_tr = float(df_train["BMI_clean"].mean()), float(df_train["BMI_clean"].std())

    X_train = df_train[["Age", "Gender_Male", "BMI_clean"]].values.astype(float)
    y_train = df_train["Hearing_Loss"].values.astype(int)
    X_test = df_test[["Age", "Gender_Male", "BMI_clean"]].values.astype(float)
    y_test = df_test["Hearing_Loss"].values.astype(int)

    pi_train = float(np.mean(y_train))
    pi_test = float(np.mean(y_test))
    delta_beta0_theory = math.log((1.0 - pi_train) / pi_train)

    # Nhánh M2a: SMOTE cổ điển (k=5) & Kiểm toán điểm lai giới tính
    X_m2a, y_m2a, n_syn_m2a, X_syn_m2a = smote_classic_knn(X_train, y_train, k=5, random_state=random_state)
    if n_syn_m2a > 0:
        g_syn_m2a = X_syn_m2a[:, 1]
        n_hybrid_m2a = int(np.sum((g_syn_m2a > 1e-6) & (g_syn_m2a < 1.0 - 1e-6)))
        pct_hybrid_m2a = (n_hybrid_m2a / float(n_syn_m2a)) * 100.0
    else:
        n_hybrid_m2a, pct_hybrid_m2a = 0, 0.0

    # Nhánh M2b: SMOTE phân tầng giới tính (k=5) -> Khử điểm lai về 0%
    X_m2b, y_m2b, n_syn_m2b, X_syn_m2b = smote_stratified_gender(X_train, y_train, gender_col_idx=1, k=5, random_state=random_state)
    if n_syn_m2b > 0:
        g_syn_m2b = X_syn_m2b[:, 1]
        n_hybrid_m2b = int(np.sum((g_syn_m2b > 1e-6) & (g_syn_m2b < 1.0 - 1e-6)))
        pct_hybrid_m2b = (n_hybrid_m2b / float(n_syn_m2b)) * 100.0
    else:
        n_hybrid_m2b, pct_hybrid_m2b = 0, 0.0

    # Nhánh M3: Trọng số lớp & Cỡ mẫu hiệu dụng Kish
    w0_m3, w1_m3, weights_m3, ess_kish_m3, ess_ratio_m3 = compute_class_weights_and_kish_ess(y_train)

    df_gate3_audit = pd.DataFrame([
        {"Hạng mục kiểm toán Cổng 3": "Số ca khuyết BMI (Train / Test)", "Giá trị": f"{n_miss_train} ca / {n_miss_test} ca", "Ý nghĩa phương pháp": f"Kiểm định MAR theo tuổi p = {p_mar_age:.4f}; điền trung vị Train = {bmi_median_train:.2f} kg/m²"},
        {"Hạng mục kiểm toán Cổng 3": "Tỷ lệ hiện mắc tập Train (π_train)", "Giá trị": f"{pi_train*100:.2f}% ({int(y_train.sum())}/{len(y_train)} ca)", "Ý nghĩa phương pháp": f"Ngưỡng quyết định Bayes tối ưu τ* = {pi_train:.4f}"},
        {"Hạng mục kiểm toán Cổng 3": "Hằng số dịch lý thuyết King & Zeng (Δβ₀)", "Giá trị": f"+{delta_beta0_theory:.4f}", "Ý nghĩa phương pháp": "Δβ₀ = ln[(1 − π_train) / π_train] khi cân bằng lớp về 1 : 1"},
        {"Hạng mục kiểm toán Cổng 3": "SMOTE cổ điển (M2a - Chawla 2002)", "Giá trị": f"Sinh {n_syn_m2a} ca giả -> {len(y_m2a)} ca (1:1)", "Ý nghĩa phương pháp": f"Phát hiện {n_hybrid_m2a} điểm lai giới tính ({pct_hybrid_m2a:.2f}%) do nối nhầm Nam-Nữ"},
        {"Hạng mục kiểm toán Cổng 3": "SMOTE phân tầng giới tính (M2b - Nhóm 2)", "Giá trị": f"Sinh {n_syn_m2b} ca giả -> {len(y_m2b)} ca (1:1)", "Ý nghĩa phương pháp": f"Số điểm lai giới tính = {n_hybrid_m2b} ca ({pct_hybrid_m2b:.2f}%) — Khử sạch 100% lỗi lai"},
        {"Hạng mục kiểm toán Cổng 3": "Trọng số lớp M3 & Cỡ mẫu hiệu dụng Kish", "Giá trị": f"w₁ = {w1_m3:.4f} ; w₀ = {w0_m3:.4f}", "Ý nghĩa phương pháp": f"Cỡ mẫu hiệu dụng Kish ESS = {ess_kish_m3:.1f} / {len(y_train)} ca ({ess_ratio_m3:.1f}%)"},
    ])

    # --------------------------------------------------------------------------
    # CỔNG 4 (TUẦN 9): HUẤN LUYỆN 4 NHÁNH (MLE), ĐỘ DỊCH HỆ SỐ CHẶN & 5-FOLD CV
    # --------------------------------------------------------------------------
    feat_names = ["Age", "Gender_Male", "BMI"]
    fit_m1 = fit_logistic_mle(X_train, y_train, feat_names)
    fit_m2a = fit_logistic_mle(X_m2a, y_m2a, feat_names)
    fit_m2b = fit_logistic_mle(X_m2b, y_m2b, feat_names)
    fit_m3 = fit_logistic_mle(X_train, y_train, feat_names, sample_weights=weights_m3)

    # Bảng tổng hợp so sánh hệ số β, OR và độ dịch hệ số chặn Δβ₀ giữa 4 nhánh
    model_fits = [
        ("M1: Logistic Gốc (MLE)", fit_m1),
        ("M2a: SMOTE cổ điển (1:1)", fit_m2a),
        ("M2b: SMOTE phân tầng giới tính (1:1)", fit_m2b),
        ("M3: Trọng số lớp (Sandwich SE)", fit_m3),
    ]
    comp_coef_rows = []
    b0_m1 = fit_m1["intercept"]
    for m_label, m_res in model_fits:
        b0 = m_res["intercept"]
        shift_emp = b0 - b0_m1
        tb = m_res["table"].set_index("Tham số")
        comp_coef_rows.append({
            "Nhánh mô hình": m_label,
            "Hệ số chặn β₀": round(b0, 4),
            "Độ dịch thực nghiệm Δβ₀": round(shift_emp, 4),
            "Độ dịch lý thuyết King-Zeng": round(0.0 if "M1" in m_label else delta_beta0_theory, 4),
            "Sai lệch so với lý thuyết": round(0.0 if "M1" in m_label else (shift_emp - delta_beta0_theory), 4),
            "β_Age (1 năm)": round(m_res["coefs"][0], 4),
            "OR_Age (+10 năm) [KTC 95%]": f"{tb.loc['Age', 'OR (Bước nhảy)']:.2f} [{tb.loc['Age', 'OR_Step_CI95_Low']:.2f}–{tb.loc['Age', 'OR_Step_CI95_High']:.2f}]",
            "β_Gender_Male": round(m_res["coefs"][1], 4),
            "OR_Gender_Male [KTC 95%]": f"{tb.loc['Gender_Male', 'OR (Bước nhảy)']:.2f} [{tb.loc['Gender_Male', 'OR_Step_CI95_Low']:.2f}–{tb.loc['Gender_Male', 'OR_Step_CI95_High']:.2f}]",
            "β_BMI (1 kg/m²)": round(m_res["coefs"][2], 4),
            "OR_BMI (+5 kg/m²) [KTC 95%]": f"{tb.loc['BMI', 'OR (Bước nhảy)']:.2f} [{tb.loc['BMI', 'OR_Step_CI95_Low']:.2f}–{tb.loc['BMI', 'OR_Step_CI95_High']:.2f}]",
        })
    df_coef_comparison = pd.DataFrame(comp_coef_rows)

    # Kiểm chứng chéo 5 khối phân tầng (5-fold Stratified CV trên tập Train)
    cv_records = {k: {"auc": [], "brier_raw": [], "brier_corr": []} for k in ["M1", "M2a", "M2b", "M3"]}
    for fold_i, (tr_f, val_f) in enumerate(stratified_kfold_np(y_train, n_splits=5, random_state=random_state), 1):
        Xf_tr, yf_tr = X_train[tr_f], y_train[tr_f]
        Xf_val, yf_val = X_train[val_f], y_train[val_f]
        pif_tr = float(np.mean(yf_tr))
        dbf_theory = math.log((1.0 - pif_tr) / pif_tr)

        f_m1 = fit_logistic_mle(Xf_tr, yf_tr, feat_names)
        Xf_2a, yf_2a, _, _ = smote_classic_knn(Xf_tr, yf_tr, k=5, random_state=random_state + fold_i)
        f_m2a = fit_logistic_mle(Xf_2a, yf_2a, feat_names)
        Xf_2b, yf_2b, _, _ = smote_stratified_gender(Xf_tr, yf_tr, gender_col_idx=1, k=5, random_state=random_state + fold_i)
        f_m2b = fit_logistic_mle(Xf_2b, yf_2b, feat_names)
        _, _, wf_m3, _, _ = compute_class_weights_and_kish_ess(yf_tr)
        f_m3 = fit_logistic_mle(Xf_tr, yf_tr, feat_names, sample_weights=wf_m3)

        for key, f_obj, is_bal in [("M1", f_m1, False), ("M2a", f_m2a, True), ("M2b", f_m2b, True), ("M3", f_m3, True)]:
            _, p_raw = predict_prob_from_params(Xf_val, f_obj["intercept"], f_obj["coefs"], 0.0)
            _, p_cor = predict_prob_from_params(Xf_val, f_obj["intercept"], f_obj["coefs"], dbf_theory if is_bal else 0.0)
            cv_records[key]["auc"].append(roc_auc_score_np(yf_val, p_raw))
            cv_records[key]["brier_raw"].append(brier_score_np(yf_val, p_raw))
            cv_records[key]["brier_corr"].append(brier_score_np(yf_val, p_cor))

    cv_rows = []
    for key, label in [("M1", "M1: Logistic Gốc"), ("M2a", "M2a: SMOTE cổ điển"), ("M2b", "M2b: SMOTE phân tầng"), ("M3", "M3: Trọng số lớp")]:
        cv_rows.append({
            "Nhánh mô hình (5-fold CV)": label,
            "CV ROC-AUC (Mean ± SD)": f"{np.mean(cv_records[key]['auc']):.4f} ± {np.std(cv_records[key]['auc']):.4f}",
            "CV Brier Thô (Mean ± SD)": f"{np.mean(cv_records[key]['brier_raw']):.4f} ± {np.std(cv_records[key]['brier_raw']):.4f}",
            "CV Brier Sau trừ Δβ₀ (Mean ± SD)": f"{np.mean(cv_records[key]['brier_corr']):.4f} ± {np.std(cv_records[key]['brier_corr']):.4f}",
        })
    df_cv_summary = pd.DataFrame(cv_rows)

    # --------------------------------------------------------------------------
    # CỔNG 5 (TUẦN 10): ĐÁNH GIÁ ĐỘC LẬP TRÊN TẬP TEST (4 TRỤ CỘT TRIPOD+AI)
    # --------------------------------------------------------------------------
    _, prob_test_m1 = predict_prob_from_params(X_test, fit_m1["intercept"], fit_m1["coefs"], 0.0)
    _, prob_test_m2a_raw = predict_prob_from_params(X_test, fit_m2a["intercept"], fit_m2a["coefs"], 0.0)
    _, prob_test_m2b_raw = predict_prob_from_params(X_test, fit_m2b["intercept"], fit_m2b["coefs"], 0.0)
    _, prob_test_m3_raw = predict_prob_from_params(X_test, fit_m3["intercept"], fit_m3["coefs"], 0.0)

    _, prob_test_m2a_corr = predict_prob_from_params(X_test, fit_m2a["intercept"], fit_m2a["coefs"], delta_beta0_theory)
    _, prob_test_m2b_corr = predict_prob_from_params(X_test, fit_m2b["intercept"], fit_m2b["coefs"], delta_beta0_theory)
    _, prob_test_m3_corr = predict_prob_from_params(X_test, fit_m3["intercept"], fit_m3["coefs"], delta_beta0_theory)

    eval_configs = [
        ("1. M1 Gốc (Ngưỡng mặc định 0,50)", prob_test_m1, 0.50),
        (f"2. M1 Gốc (Ngưỡng Bayes τ* = {pi_train:.4f} — TỐI ƯU)", prob_test_m1, pi_train),
        ("3. M2a SMOTE cổ điển (Thô, ngưỡng 0,50)", prob_test_m2a_raw, 0.50),
        ("4. M2b SMOTE phân tầng (Thô, ngưỡng 0,50)", prob_test_m2b_raw, 0.50),
        ("5. M3 Trọng số lớp (Thô, ngưỡng 0,50)", prob_test_m3_raw, 0.50),
        (f"6. M2b SMOTE phân tầng (Đã trừ Δβ₀ = +{delta_beta0_theory:.4f}, τ*)", prob_test_m2b_corr, pi_train),
        (f"7. M3 Trọng số lớp (Đã trừ Δβ₀ = +{delta_beta0_theory:.4f}, τ*)", prob_test_m3_corr, pi_train),
    ]
    test_eval_rows = [
        evaluate_predictions_all_metrics(lbl, y_test, prb, thr, ref_prob_m1=prob_test_m1)
        for lbl, prb, thr in eval_configs
    ]
    df_test_metrics = pd.DataFrame(test_eval_rows)

    # Phân tích đường cong quyết định DCA trên lưới ngưỡng τ từ 0.01 đến 0.45
    tau_grid = np.linspace(0.01, 0.45, 45)
    dca_rows = []
    for t_val in tau_grid:
        w_odds = t_val / (1.0 - t_val)
        nb_all = pi_test - (1.0 - pi_test) * w_odds
        row_d = {"Ngưỡng xác suất (τ)": round(float(t_val), 3), "Chiến lược Đo tất cả (Treat All)": round(float(nb_all), 5), "Chiến lược Không đo ai (Treat None)": 0.0}
        for c_name, prb in [
            ("M1 Gốc", prob_test_m1),
            ("M2b SMOTE Thô", prob_test_m2b_raw),
            ("M3 Trọng số Thô", prob_test_m3_raw),
            ("M2b Sau trừ Δβ₀", prob_test_m2b_corr),
            ("M3 Sau trừ Δβ₀", prob_test_m3_corr),
        ]:
            pred_t = (prb >= t_val).astype(int)
            _, fp_t, _, tp_t = confusion_matrix_np(y_test, pred_t)
            nb_m = (tp_t / float(len(y_test))) - (fp_t / float(len(y_test))) * w_odds
            row_d[c_name] = round(float(nb_m), 5)
        dca_rows.append(row_d)
    df_dca_curve = pd.DataFrame(dca_rows)

    # Kiểm toán phân nhóm tuổi & giới tính trên tập Test
    df_test_sub = df_test.copy()
    df_test_sub["p_M1"] = prob_test_m1
    df_test_sub["p_M2b_raw"] = prob_test_m2b_raw
    df_test_sub["p_M2b_corr"] = prob_test_m2b_corr
    df_test_sub["Age_Group"] = pd.cut(df_test_sub["Age"], bins=[0, 39, 59, 120], labels=["20–39 tuổi", "40–59 tuổi", "60–69 tuổi"])

    sub_rows = []
    for grp_type, col_g in [("Nhóm tuổi", "Age_Group"), ("Giới tính", "Gender_Male")]:
        for g_val, g_df in df_test_sub.groupby(col_g, observed=False):
            if len(g_df) < 5:
                continue
            y_g = g_df["Hearing_Loss"].values
            p_g_m1 = g_df["p_M1"].values
            p_g_raw = g_df["p_M2b_raw"].values
            auc_g = roc_auc_score_np(y_g, p_g_m1) if len(np.unique(y_g)) > 1 else np.nan
            pred_g = (p_g_m1 >= pi_train).astype(int)
            tn_g, fp_g, fn_g, tp_g = confusion_matrix_np(y_g, pred_g)
            lbl_g = ("Nam giới" if g_val == 1 else "Nữ giới") if col_g == "Gender_Male" else str(g_val)
            sub_rows.append({
                "Phân tầng": grp_type,
                "Nhóm con": lbl_g,
                "Cỡ mẫu (n)": len(g_df),
                "Số ca bệnh": int(y_g.sum()),
                "Tỷ lệ bệnh thực tế (%)": round(float(y_g.mean() * 100), 2),
                "Xác suất TB M1 (%)": round(float(p_g_m1.mean() * 100), 2),
                "Xác suất TB SMOTE Thô (%)": round(float(p_g_raw.mean() * 100), 2),
                "ROC-AUC (M1)": round(float(auc_g), 4) if not np.isnan(auc_g) else None,
                "Recall tại τ* (%)": round(tp_g / float(max(1, tp_g + fn_g)) * 100, 2),
                "Specificity tại τ* (%)": round(tn_g / float(max(1, tn_g + fp_g)) * 100, 2),
                "Brier M1": round(float(brier_score_np(y_g, p_g_m1)), 4),
                "Brier SMOTE Thô": round(float(brier_score_np(y_g, p_g_raw)), 4),
            })
    df_subgroup_audit = pd.DataFrame(sub_rows)

    # --------------------------------------------------------------------------
    # CỔNG 6 (TUẦN 11–12): BOOTSTRAP PHÂN TẦNG & ĐỘ NHẠY NHÁNH CA HOÀN CHỈNH
    # --------------------------------------------------------------------------
    rng_boot = np.random.default_rng(random_state)
    pos_idx_test = np.where(y_test == 1)[0]
    neg_idx_test = np.where(y_test == 0)[0]
    n_pos_t, n_neg_t = len(pos_idx_test), len(neg_idx_test)

    boot_diffs = {
        "d_auc_m2b": [], "d_auc_m3": [],
        "d_brier_m2b_raw": [], "d_brier_m3_raw": [],
        "d_brier_m2b_corr": [], "d_brier_m3_corr": [],
    }
    for _ in range(n_bootstrap):
        b_pos = rng_boot.choice(pos_idx_test, size=n_pos_t, replace=True)
        b_neg = rng_boot.choice(neg_idx_test, size=n_neg_t, replace=True)
        b_idx = np.concatenate([b_pos, b_neg])
        yb = y_test[b_idx]

        p1_b = prob_test_m1[b_idx]
        p2b_raw_b = prob_test_m2b_raw[b_idx]
        p3_raw_b = prob_test_m3_raw[b_idx]
        p2b_cor_b = prob_test_m2b_corr[b_idx]
        p3_cor_b = prob_test_m3_corr[b_idx]

        auc1_b = roc_auc_score_np(yb, p1_b)
        boot_diffs["d_auc_m2b"].append(roc_auc_score_np(yb, p2b_raw_b) - auc1_b)
        boot_diffs["d_auc_m3"].append(roc_auc_score_np(yb, p3_raw_b) - auc1_b)

        br1_b = brier_score_np(yb, p1_b)
        boot_diffs["d_brier_m2b_raw"].append(brier_score_np(yb, p2b_raw_b) - br1_b)
        boot_diffs["d_brier_m3_raw"].append(brier_score_np(yb, p3_raw_b) - br1_b)
        boot_diffs["d_brier_m2b_corr"].append(brier_score_np(yb, p2b_cor_b) - br1_b)
        boot_diffs["d_brier_m3_corr"].append(brier_score_np(yb, p3_cor_b) - br1_b)

    boot_summary_rows = []
    for k_b, lbl_b in [
        ("d_auc_m2b", "ΔAUC (M2b SMOTE phân tầng − M1 Gốc)"),
        ("d_auc_m3", "ΔAUC (M3 Trọng số lớp − M1 Gốc)"),
        ("d_brier_m2b_raw", "ΔBrier Thô (M2b SMOTE chưa hiệu chỉnh − M1 Gốc)"),
        ("d_brier_m3_raw", "ΔBrier Thô (M3 Trọng số chưa hiệu chỉnh − M1 Gốc)"),
        ("d_brier_m2b_corr", "ΔBrier Sau trừ Δβ₀ (M2b SMOTE đã hiệu chỉnh − M1 Gốc)"),
        ("d_brier_m3_corr", "ΔBrier Sau trừ Δβ₀ (M3 Trọng số đã hiệu chỉnh − M1 Gốc)"),
    ]:
        arr_b = np.asarray(boot_diffs[k_b], dtype=float)
        pct_pos = float(np.mean(arr_b > 0) * 100.0)
        p_emp = 2.0 * min(float(np.mean(arr_b <= 0)), float(np.mean(arr_b >= 0)))
        boot_summary_rows.append({
            f"Chỉ số kiểm định cặp ({n_bootstrap} vòng Bootstrap)": lbl_b,
            "Trung bình hiệu số": round(float(np.mean(arr_b)), 6),
            "KTC 95% Thực nghiệm (2,5% ; 97,5%)": f"[{np.percentile(arr_b, 2.5):+.6f} ; {np.percentile(arr_b, 97.5):+.6f}]",
            "Tỷ lệ vòng lặp > 0 (%)": round(pct_pos, 2),
            "p-value hai phía": round(min(1.0, p_emp), 4),
        })
    df_bootstrap_summary = pd.DataFrame(boot_summary_rows)

    # Phân tích độ nhạy (Sensitivity Analysis): Nhánh bỏ hoàn toàn ca khuyết BMI (Complete-Case)
    df_cc = valid_labeled.dropna(subset=["Age", "Gender_Male", "BMI", "Hearing_Loss"]).copy().reset_index(drop=True)
    tr_cc_idx, te_cc_idx = stratified_train_test_split_np(df_cc["Hearing_Loss"].values, test_size=0.20, random_state=random_state)
    X_tr_cc = df_cc.iloc[tr_cc_idx][["Age", "Gender_Male", "BMI"]].values.astype(float)
    y_tr_cc = df_cc.iloc[tr_cc_idx]["Hearing_Loss"].values.astype(int)
    X_te_cc = df_cc.iloc[te_cc_idx][["Age", "Gender_Male", "BMI"]].values.astype(float)
    y_te_cc = df_cc.iloc[te_cc_idx]["Hearing_Loss"].values.astype(int)

    pi_tr_cc = float(np.mean(y_tr_cc))
    db0_cc = math.log((1.0 - pi_tr_cc) / pi_tr_cc)
    fit_m1_cc = fit_logistic_mle(X_tr_cc, y_tr_cc, feat_names)
    _, _, w_m3_cc, _, _ = compute_class_weights_and_kish_ess(y_tr_cc)
    fit_m3_cc = fit_logistic_mle(X_tr_cc, y_tr_cc, feat_names, sample_weights=w_m3_cc)
    _, p_te_m1_cc = predict_prob_from_params(X_te_cc, fit_m1_cc["intercept"], fit_m1_cc["coefs"], 0.0)
    _, p_te_m3_raw_cc = predict_prob_from_params(X_te_cc, fit_m3_cc["intercept"], fit_m3_cc["coefs"], 0.0)
    _, p_te_m3_cor_cc = predict_prob_from_params(X_te_cc, fit_m3_cc["intercept"], fit_m3_cc["coefs"], db0_cc)

    df_sensitivity = pd.DataFrame([
        {
            "Nhánh phân tích độ nhạy": f"1. Nhánh chính (Điền trung vị BMI = {bmi_median_train:.2f})",
            "Tổng mẫu (Train / Test)": f"N = {N_total} ({len(y_train)} / {len(y_test)})",
            "Hằng số dịch Δβ₀": round(delta_beta0_theory, 4),
            "OR Tuổi (+10t) / Nam / BMI (+5)": f"{math.exp(fit_m1['coefs'][0]*10):.2f} / {math.exp(fit_m1['coefs'][1]):.2f} / {math.exp(fit_m1['coefs'][2]*5):.2f}",
            "ROC-AUC Test (M1)": round(float(roc_auc_score_np(y_test, prob_test_m1)), 4),
            "Brier M1 Gốc": round(float(brier_score_np(y_test, prob_test_m1)), 4),
            "Brier M3 Thô": round(float(brier_score_np(y_test, prob_test_m3_raw)), 4),
            "Brier M3 Sau trừ Δβ₀": round(float(brier_score_np(y_test, prob_test_m3_corr)), 4),
        },
        {
            "Nhánh phân tích độ nhạy": f"2. Nhánh Ca hoàn chỉnh (Loại bỏ {N_total - len(df_cc)} ca khuyết BMI)",
            "Tổng mẫu (Train / Test)": f"N = {len(df_cc)} ({len(y_tr_cc)} / {len(y_te_cc)})",
            "Hằng số dịch Δβ₀": round(db0_cc, 4),
            "OR Tuổi (+10t) / Nam / BMI (+5)": f"{math.exp(fit_m1_cc['coefs'][0]*10):.2f} / {math.exp(fit_m1_cc['coefs'][1]):.2f} / {math.exp(fit_m1_cc['coefs'][2]*5):.2f}",
            "ROC-AUC Test (M1)": round(float(roc_auc_score_np(y_te_cc, p_te_m1_cc)), 4),
            "Brier M1 Gốc": round(float(brier_score_np(y_te_cc, p_te_m1_cc)), 4),
            "Brier M3 Thô": round(float(brier_score_np(y_te_cc, p_te_m3_raw_cc)), 4),
            "Brier M3 Sau trừ Δβ₀": round(float(brier_score_np(y_te_cc, p_te_m3_cor_cc)), 4),
        },
    ])

    # --------------------------------------------------------------------------
    # DỰ BÁO CÁ THỂ & PHÂN TẦNG 3 MỨC CHO TOÀN BỘ DỮ LIỆU ĐẦU VÀO
    # --------------------------------------------------------------------------
    X_all_clean = np.column_stack([
        valid_labeled["Age"].values.astype(float),
        valid_labeled["Gender_Male"].values.astype(float),
        valid_labeled["BMI"].fillna(bmi_median_train).values.astype(float),
    ])
    logit_all_m1, prob_all_m1 = predict_prob_from_params(X_all_clean, fit_m1["intercept"], fit_m1["coefs"], 0.0)
    _, prob_all_m2b_raw = predict_prob_from_params(X_all_clean, fit_m2b["intercept"], fit_m2b["coefs"], 0.0)
    _, prob_all_m2b_corr = predict_prob_from_params(X_all_clean, fit_m2b["intercept"], fit_m2b["coefs"], delta_beta0_theory)
    _, prob_all_m3_raw = predict_prob_from_params(X_all_clean, fit_m3["intercept"], fit_m3["coefs"], 0.0)
    _, prob_all_m3_corr = predict_prob_from_params(X_all_clean, fit_m3["intercept"], fit_m3["coefs"], delta_beta0_theory)

    tiers_all, actions_all = classify_clinical_triage_3tiers(prob_all_m1, tau_bayes=pi_train, tau_high=0.15)
    df_patient_predictions = pd.DataFrame({
        "SEQN": valid_labeled["SEQN"].values,
        "Tuổi (năm)": valid_labeled["Age"].values,
        "Giới tính": np.where(valid_labeled["Gender_Male"].values == 1, "Nam (1)", "Nữ (0)"),
        "BMI (kg/m²)": valid_labeled["BMI"].fillna(bmi_median_train).round(2).values,
        "PTA4_better (dB HL)": valid_labeled["PTA4_better"].round(2).values if "PTA4_better" in valid_labeled else np.nan,
        "Nhãn thực tế (Y)": valid_labeled["Hearing_Loss"].values,
        "Logit(p) - M1 Gốc": np.round(logit_all_m1, 4),
        "Xác suất M1 Gốc (%)": np.round(prob_all_m1 * 100, 2),
        "Xác suất M2b SMOTE Thô (%) [Bị thổi phồng]": np.round(prob_all_m2b_raw * 100, 2),
        "Xác suất M2b Sau trừ Δβ₀ (%) [Khôi phục]": np.round(prob_all_m2b_corr * 100, 2),
        "Xác suất M3 Trọng số Thô (%) [Bị thổi phồng]": np.round(prob_all_m3_raw * 100, 2),
        "Xác suất M3 Sau trừ Δβ₀ (%) [Khôi phục]": np.round(prob_all_m3_corr * 100, 2),
        f"Dự báo tại ngưỡng Bayes ({pi_train*100:.2f}%)": np.where(prob_all_m1 >= pi_train, "1 - Nguy cơ giảm thính lực", "0 - Bình thường"),
        "Phân tầng phác đồ 3 mức": tiers_all,
        "Khuyến nghị lâm sàng": actions_all,
    })

    # Lưu bộ tham số mô hình đã học ra JSON để dùng cho dự báo bệnh nhân mới (Chế độ 2)
    model_artifact = {
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source_file": os.path.basename(input_excel_path),
        "n_train": int(len(y_train)),
        "n_test": int(len(y_test)),
        "pi_train_bayes_threshold": round(pi_train, 6),
        "delta_beta0_king_zeng": round(delta_beta0_theory, 6),
        "bmi_median_train": round(bmi_median_train, 4),
        "age_mean_train": round(age_mean_tr, 4),
        "age_std_train": round(age_std_tr, 4),
        "bmi_mean_train": round(bmi_mean_tr, 4),
        "bmi_std_train": round(bmi_std_tr, 4),
        "models": {
            "M1": {"intercept": fit_m1["intercept"], "coefs": fit_m1["coefs"]},
            "M2a": {"intercept": fit_m2a["intercept"], "coefs": fit_m2a["coefs"]},
            "M2b": {"intercept": fit_m2b["intercept"], "coefs": fit_m2b["coefs"]},
            "M3": {"intercept": fit_m3["intercept"], "coefs": fit_m3["coefs"]},
        },
    }
    with open(SAVED_MODEL_JSON, "w", encoding="utf-8") as jf:
        json.dump(model_artifact, jf, ensure_ascii=False, indent=2)
    with open(os.path.join(output_dir, "tham_so_mo_hinh_da_huan_luyen.json"), "w", encoding="utf-8") as jf:
        json.dump(model_artifact, jf, ensure_ascii=False, indent=2)

    # --------------------------------------------------------------------------
    # VẼ TRỌN BỘ BIỂU ĐỒ 300 DPI VÀ XUẤT BÁO CÁO EXCEL ĐA SHEET
    # --------------------------------------------------------------------------
    generate_all_pipeline_charts(
        charts_dir=charts_dir,
        valid_labeled=valid_labeled,
        df_coef_comparison=df_coef_comparison,
        fit_m1=fit_m1, fit_m2a=fit_m2a, fit_m2b=fit_m2b, fit_m3=fit_m3,
        delta_beta0_theory=delta_beta0_theory,
        y_test=y_test,
        prob_test_m1=prob_test_m1,
        prob_test_m2b_raw=prob_test_m2b_raw,
        prob_test_m2b_corr=prob_test_m2b_corr,
        prob_test_m3_raw=prob_test_m3_raw,
        prob_test_m3_corr=prob_test_m3_corr,
        df_dca_curve=df_dca_curve,
        boot_diffs=boot_diffs,
        pi_train=pi_train,
    )

    out_excel_path = os.path.join(output_dir, "Bao_cao_ket_qua_6_cong_12_tuan.xlsx")
    with pd.ExcelWriter(out_excel_path, engine="openpyxl") as writer:
        df_table1_desc.to_excel(writer, sheet_name="1_Thong_ke_mo_ta_Cong1", index=False)
        df_corr.to_excel(writer, sheet_name="2_Tuong_quan_Pearson_Cong2")
        df_vif.to_excel(writer, sheet_name="3_Da_cong_tuyen_VIF_Cong2", index=False)
        df_gate3_audit.to_excel(writer, sheet_name="4_Kiem_toan_SMOTE_Kish_Cong3", index=False)
        fit_m1["table"].to_excel(writer, sheet_name="5_Chi_tiet_M1_Goc_Cong4", index=False)
        df_coef_comparison.to_excel(writer, sheet_name="6_So_sanh_Beta_OR_4Nhanh", index=False)
        df_cv_summary.to_excel(writer, sheet_name="7_Kiem_chung_cheo_5Fold", index=False)
        df_test_metrics.to_excel(writer, sheet_name="8_Danh_gia_Test_TRIPOD_Cong5", index=False)
        df_dca_curve.to_excel(writer, sheet_name="9_Loi_ich_rong_DCA_Cong5", index=False)
        df_subgroup_audit.to_excel(writer, sheet_name="10_Phan_nhom_Tuoi_Gioi_Cong5", index=False)
        df_bootstrap_summary.to_excel(writer, sheet_name="11_Bootstrap_1200_vong_Cong6", index=False)
        df_sensitivity.to_excel(writer, sheet_name="12_Do_nhay_Khuyet_BMI_Cong6", index=False)
        df_patient_predictions.to_excel(writer, sheet_name="13_Du_bao_va_Phac_do_3_Tang", index=False)

    elapsed = time.time() - t0
    print(f"✓ Hoàn tất xử lý 6 cổng (12 tuần) trong {elapsed:.2f} giây!")
    print(f"  - Báo cáo Excel 13 Sheet : {out_excel_path}")
    print(f"  - Bộ biểu đồ 300 DPI     : {charts_dir}")
    print(f"  - Mã băm SHA-256 kết quả : {compute_sha256(out_excel_path)}")
    return {
        "mode": "FULL_6_GATES_PIPELINE",
        "output_dir": output_dir,
        "excel_report": out_excel_path,
        "charts_dir": charts_dir,
        "n_total": N_total,
        "n_train": len(y_train),
        "n_test": len(y_test),
        "pi_train": pi_train,
        "delta_beta0_theory": delta_beta0_theory,
        "test_metrics": df_test_metrics,
    }


# ==============================================================================
# PHẦN 4: CHẾ ĐỘ DỰ BÁO & PHÂN LUỒNG 3 TẦNG CHO FILE BỆNH NHÂN MỚI (INFERENCE)
# ==============================================================================

def ensure_pretrained_nhanes_model():
    """Đảm bảo luôn có sẵn bộ tham số chuẩn học từ 3.426 ca Train NHANES của Nhóm 2."""
    if os.path.exists(SAVED_MODEL_JSON):
        with open(SAVED_MODEL_JSON, "r", encoding="utf-8") as f:
            return json.load(f)

    # Nếu chưa có file JSON, khớp nhanh từ tập dữ liệu sạch 4.282 ca của Nhóm 2
    if os.path.exists(DEFAULT_REF_CLEAN):
        run_full_12_week_pipeline(DEFAULT_REF_CLEAN, output_dir=os.path.join(BASE_DIR, "ho_so_huan_luyen_goc_NHANES"), n_bootstrap=200)
        with open(SAVED_MODEL_JSON, "r", encoding="utf-8") as f:
            return json.load(f)

    # Hằng số chuẩn đã khóa của Nhóm 2 (trên 3.426 ca Train NHANES)
    return {
        "trained_at": "2026-11-26",
        "source_file": "CDC_NHANES_Train_3426_ca",
        "n_train": 3426,
        "n_test": 856,
        "pi_train_bayes_threshold": 0.083479,
        "delta_beta0_king_zeng": 2.396005,
        "bmi_median_train": 28.70,
        "models": {
            "M1": {"intercept": -9.0176, "coefs": [0.1051, 0.9081, 0.0218]},
            "M2a": {"intercept": -6.6806, "coefs": [0.1062, 0.9012, 0.0195]},
            "M2b": {"intercept": -6.7090, "coefs": [0.1061, 0.8998, 0.0194]},
            "M3": {"intercept": -6.5900, "coefs": [0.1045, 0.9001, 0.0191]},
        },
    }


def run_inference_on_new_patients(df_work: pd.DataFrame, input_excel_path: str, output_dir: str, charts_dir: str):
    """
    Chế độ 2: Khi người dùng đưa vào một file Excel chứa danh sách bệnh nhân mới
    (chỉ có Tuổi, Giới tính, BMI), hệ thống tự động tính xác suất suy giảm thính lực
    theo cả 4 nhánh (trước và sau hiệu chỉnh King & Zeng +2,3960) và phân tầng
    vào Phác đồ sàng lọc 3 mức.
    """
    model_art = ensure_pretrained_nhanes_model()
    tau_bayes = float(model_art["pi_train_bayes_threshold"])
    db0 = float(model_art["delta_beta0_king_zeng"])
    bmi_med = float(model_art["bmi_median_train"])

    df_valid = df_work.dropna(subset=["Age", "Gender_Male"]).copy().reset_index(drop=True)
    df_valid["BMI_filled"] = df_valid["BMI"].fillna(bmi_med)
    X_new = df_valid[["Age", "Gender_Male", "BMI_filled"]].values.astype(float)

    m1_p = model_art["models"]["M1"]
    m2a_p = model_art["models"]["M2a"]
    m2b_p = model_art["models"]["M2b"]
    m3_p = model_art["models"]["M3"]

    logit_m1, prob_m1 = predict_prob_from_params(X_new, m1_p["intercept"], m1_p["coefs"], 0.0)
    _, prob_m2a_raw = predict_prob_from_params(X_new, m2a_p["intercept"], m2a_p["coefs"], 0.0)
    _, prob_m2b_raw = predict_prob_from_params(X_new, m2b_p["intercept"], m2b_p["coefs"], 0.0)
    _, prob_m3_raw = predict_prob_from_params(X_new, m3_p["intercept"], m3_p["coefs"], 0.0)

    _, prob_m2b_corr = predict_prob_from_params(X_new, m2b_p["intercept"], m2b_p["coefs"], db0)
    _, prob_m3_corr = predict_prob_from_params(X_new, m3_p["intercept"], m3_p["coefs"], db0)

    tiers, actions = classify_clinical_triage_3tiers(prob_m1, tau_bayes=tau_bayes, tau_high=0.15)

    df_pred = pd.DataFrame({
        "Mã cá thể (SEQN/ID)": df_valid["SEQN"].values,
        "Tuổi (năm)": df_valid["Age"].values,
        "Giới tính": np.where(df_valid["Gender_Male"].values == 1, "Nam (1)", "Nữ (0)"),
        "BMI (kg/m²)": df_valid["BMI_filled"].round(2).values,
        "Logit(p) - M1 Gốc": np.round(logit_m1, 4),
        "Xác suất M1 Gốc (%) [Chuẩn khuyến nghị]": np.round(prob_m1 * 100, 2),
        "Xác suất M2a SMOTE Thô (%) [Phóng đại]": np.round(prob_m2a_raw * 100, 2),
        "Xác suất M2b SMOTE Phân tầng Thô (%) [Phóng đại]": np.round(prob_m2b_raw * 100, 2),
        "Xác suất M2b Sau trừ Δβ₀ (+2,3960) (%) [Khôi phục]": np.round(prob_m2b_corr * 100, 2),
        "Xác suất M3 Trọng số Thô (%) [Phóng đại]": np.round(prob_m3_raw * 100, 2),
        "Xác suất M3 Sau trừ Δβ₀ (+2,3960) (%) [Khôi phục]": np.round(prob_m3_corr * 100, 2),
        f"Kết luận tại ngưỡng Bayes ({tau_bayes*100:.2f}%)": np.where(
            prob_m1 >= tau_bayes, "DƯƠNG TÍNH SÀNG LỌC (Nguy cơ cao)", "ÂM TÍNH SÀNG LỌC (Nguy cơ thấp)"
        ),
        "Phân tầng Phác đồ 3 mức": tiers,
        "Chỉ định lâm sàng": actions,
    })

    # Thống kê tổng hợp theo 3 tầng nguy cơ
    triage_counts = df_pred["Phân tầng Phác đồ 3 mức"].value_counts().reset_index()
    triage_counts.columns = ["Phân tầng nguy cơ", "Số lượng bệnh nhân"]
    triage_counts["Tỷ lệ (%)"] = (triage_counts["Số lượng bệnh nhân"] / float(len(df_pred)) * 100.0).round(2)

    # Vẽ biểu đồ trực quan so sánh xác suất dự báo cho các bệnh nhân mới
    fig, ax = plt.subplots(figsize=(11.5, 5.6), dpi=300)
    n_show = min(15, len(df_pred))
    x_pos = np.arange(n_show)
    w_bar = 0.26
    ax.bar(x_pos - w_bar, df_pred["Xác suất M1 Gốc (%) [Chuẩn khuyến nghị]"].iloc[:n_show], width=w_bar, color=CLR_TEAL, label="M1 Gốc (Xác suất chuẩn)")
    ax.bar(x_pos, df_pred["Xác suất M2b SMOTE Phân tầng Thô (%) [Phóng đại]"].iloc[:n_show], width=w_bar, color=CLR_RED, label="M2b SMOTE Thô (Bị dịch +2,3960)")
    ax.bar(x_pos + w_bar, df_pred["Xác suất M2b Sau trừ Δβ₀ (+2,3960) (%) [Khôi phục]"].iloc[:n_show], width=w_bar, color=CLR_NAVY, label="M2b Sau trừ +2,3960 (Khôi phục)")
    ax.axhline(tau_bayes * 100, color=CLR_GOLD, linestyle="--", linewidth=1.8, label=f"Ngưỡng Bayes τ* = {tau_bayes*100:.2f}%")
    ax.axhline(15.0, color=CLR_RED, linestyle=":", linewidth=1.8, label="Ngưỡng Tầng 3 (15,0%)")
    lbls = [f"ID {r['Mã cá thể (SEQN/ID)']}\n({int(r['Tuổi (năm)'])}t, {r['Giới tính'][:3]})" for _, r in df_pred.iloc[:n_show].iterrows()]
    ax.set_xticks(x_pos)
    ax.set_xticklabels(lbls, fontsize=9)
    ax.set_ylabel("Xác suất dự báo suy giảm thính lực (%)", fontsize=11, fontweight="bold")
    ax.set_title("Kết quả dự báo xác suất suy giảm thính lực và đối chứng hiệu chỉnh King–Zeng trên bệnh nhân mới", fontsize=12.5, fontweight="bold", color=CLR_NAVY)
    ax.legend(loc="upper left", frameon=True, fontsize=9.5)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    plt.tight_layout()
    chart_path = os.path.join(charts_dir, "fig_du_bao_benh_nhan_moi.png")
    fig.savefig(chart_path, dpi=300, facecolor="white")
    plt.close(fig)

    out_excel_path = os.path.join(output_dir, "Ket_qua_du_bao_va_Phac_do_3_tang_Benh_nhan_moi.xlsx")
    with pd.ExcelWriter(out_excel_path, engine="openpyxl") as writer:
        df_pred.to_excel(writer, sheet_name="1_Du_bao_chi_tiet_Benh_nhan", index=False)
        triage_counts.to_excel(writer, sheet_name="2_Thong_ke_Phac_do_3_Tang", index=False)

    print(f"✓ Đã dự báo xong cho {len(df_pred)} bệnh nhân mới!")
    print(f"  - File Excel kết quả dự báo : {out_excel_path}")
    print(f"  - Biểu đồ dự báo 300 DPI    : {chart_path}")
    return {
        "mode": "NEW_PATIENTS_INFERENCE",
        "output_dir": output_dir,
        "excel_report": out_excel_path,
        "charts_dir": charts_dir,
        "n_patients": len(df_pred),
        "predictions": df_pred,
    }


# ==============================================================================
# PHẦN 5: XUẤT BỘ BIỂU ĐỒ KHOA HỌC 300 DPI TỰ ĐỘNG CHO MỌI BỘ DỮ LIỆU MỚI
# ==============================================================================

def generate_all_pipeline_charts(
    charts_dir: str,
    valid_labeled: pd.DataFrame,
    df_coef_comparison: pd.DataFrame,
    fit_m1: dict, fit_m2a: dict, fit_m2b: dict, fit_m3: dict,
    delta_beta0_theory: float,
    y_test: np.ndarray,
    prob_test_m1: np.ndarray,
    prob_test_m2b_raw: np.ndarray,
    prob_test_m2b_corr: np.ndarray,
    prob_test_m3_raw: np.ndarray,
    prob_test_m3_corr: np.ndarray,
    df_dca_curve: pd.DataFrame,
    boot_diffs: dict,
    pi_train: float,
):
    """Vẽ 4 biểu đồ tổng hợp 300 DPI đại diện cho 6 cổng kiểm tra trên bộ dữ liệu mới."""
    # Hình 1: Hệ số góc (OR) bất biến & Độ dịch hệ số chặn β₀ (+2,3960)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.2), dpi=300)
    m_names = ["M1 Gốc", "M2a SMOTE", "M2b Phân tầng", "M3 Trọng số"]
    fits = [fit_m1, fit_m2a, fit_m2b, fit_m3]
    x_idx = np.arange(3)
    w = 0.19
    clrs = [CLR_TEAL, CLR_GOLD, CLR_NAVY, CLR_RED]
    for i, (m_lbl, f_obj, c) in enumerate(zip(m_names, fits, clrs)):
        ors = [math.exp(f_obj["coefs"][0] * 10), math.exp(f_obj["coefs"][1]), math.exp(f_obj["coefs"][2] * 5)]
        ax1.bar(x_idx + (i - 1.5) * w, ors, width=w, color=c, label=m_lbl)
    ax1.axhline(1.0, color="black", linestyle="--", linewidth=1.0)
    ax1.set_xticks(x_idx)
    ax1.set_xticklabels(["Tuổi (+10 năm)", "Giới tính (Nam vs Nữ)", "BMI (+5 kg/m²)"], fontweight="bold")
    ax1.set_ylabel("Tỷ số chênh OR", fontweight="bold")
    ax1.set_title("A. Sự bất biến của Tỷ số chênh (OR) qua 4 nhánh", fontweight="bold", color=CLR_NAVY)
    ax1.legend(frameon=True, fontsize=9)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)

    b0_vals = [f["intercept"] for f in fits]
    bars = ax2.bar(m_names, b0_vals, color=clrs, width=0.52)
    ax2.axhline(fit_m1["intercept"] + delta_beta0_theory, color=CLR_RED, linestyle="--", linewidth=1.8,
                label=f"Mức dịch lý thuyết King–Zeng (+{delta_beta0_theory:.2f})")
    for b in bars:
        h = b.get_height()
        ax2.text(b.get_x() + b.get_width() / 2, h * 0.52, f"{h:.2f}", ha="center", va="center", color="white", fontweight="bold", fontsize=10)
    ax2.set_ylabel("Hệ số chặn $\\beta_0$ (Log-Odds)", fontweight="bold")
    ax2.set_title("B. Độ dịch hệ số chặn $\\beta_0$ khi cân bằng lớp 1:1", fontweight="bold", color=CLR_NAVY)
    ax2.legend(loc="lower right", frameon=True, fontsize=9)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    plt.tight_layout()
    fig.savefig(os.path.join(charts_dir, "1_Bat_bien_OR_va_Do_dich_He_so_chan.png"), dpi=300, facecolor="white")
    plt.close(fig)

    # Hình 2: Đường cong ROC & Đường cong hiệu chuẩn (Calibration Plot) trên tập Test
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.4), dpi=300)
    for lbl, prb, clr, ls in [
        ("M1 Gốc", prob_test_m1, CLR_TEAL, "-"),
        ("M2b SMOTE phân tầng", prob_test_m2b_raw, CLR_RED, "--"),
        ("M3 Trọng số lớp", prob_test_m3_raw, CLR_NAVY, ":"),
    ]:
        fpr, tpr, _ = roc_curve_np(y_test, prb)
        auc_v = roc_auc_score_np(y_test, prb)
        ax1.plot(fpr, tpr, color=clr, linestyle=ls, linewidth=2.2, label=f"{lbl} (AUC = {auc_v:.4f})")
    ax1.plot([0, 1], [0, 1], color="gray", linestyle="--", linewidth=1.0)
    ax1.set_xlabel("1 − Độ đặc hiệu (False Positive Rate)", fontweight="bold")
    ax1.set_ylabel("Độ nhạy (True Positive Rate / Recall)", fontweight="bold")
    ax1.set_title("A. Đường cong ROC trên tập Test độc lập", fontweight="bold", color=CLR_NAVY)
    ax1.legend(loc="lower right", frameon=True, fontsize=9.5)
    ax1.grid(True, linestyle="--", alpha=0.35)

    # Calibration curve (chia 8 bins phân vị)
    ax2.plot([0, 0.85], [0, 0.85], color="gray", linestyle="--", linewidth=1.5, label="Đường hiệu chuẩn lý tưởng (45°)")
    for lbl, prb, clr, mk in [
        (f"M1 Gốc (Brier = {brier_score_np(y_test, prob_test_m1):.4f})", prob_test_m1, CLR_TEAL, "o"),
        (f"M2b SMOTE Thô (Brier = {brier_score_np(y_test, prob_test_m2b_raw):.4f})", prob_test_m2b_raw, CLR_RED, "s"),
        (f"M2b Sau trừ $\\Delta\\beta_0$ (Brier = {brier_score_np(y_test, prob_test_m2b_corr):.4f})", prob_test_m2b_corr, CLR_NAVY, "^"),
    ]:
        df_c = pd.DataFrame({"y": y_test, "p": prb})
        df_c["bin"] = pd.qcut(df_c["p"], q=min(8, max(3, len(y_test)//40)), duplicates="drop")
        grp_c = df_c.groupby("bin", observed=False).agg(p_mean=("p", "mean"), y_mean=("y", "mean")).dropna()
        ax2.plot(grp_c["p_mean"], grp_c["y_mean"], color=clr, marker=mk, linewidth=2.0, label=lbl)
    ax2.set_xlabel("Xác suất dự báo trung bình", fontweight="bold")
    ax2.set_ylabel("Tỷ lệ mắc bệnh thực tế quan sát", fontweight="bold")
    ax2.set_title("B. Đường cong hiệu chuẩn trước và sau trừ $\\Delta\\beta_0$", fontweight="bold", color=CLR_NAVY)
    ax2.legend(loc="upper left", frameon=True, fontsize=9)
    ax2.grid(True, linestyle="--", alpha=0.35)
    plt.tight_layout()
    fig.savefig(os.path.join(charts_dir, "2_ROC_va_Hieu_chuan_Brier_Test.png"), dpi=300, facecolor="white")
    plt.close(fig)

    # Hình 3: Đường cong quyết định DCA & Kiểm định cặp Bootstrap
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.2), dpi=300)
    taus = df_dca_curve["Ngưỡng xác suất (τ)"].values
    ax1.plot(taus, df_dca_curve["Chiến lược Đo tất cả (Treat All)"], color="gray", linestyle=":", linewidth=1.8, label="Đo tất cả (Treat All)")
    ax1.axhline(0.0, color="black", linestyle="-", linewidth=1.0, label="Không đo ai (Treat None)")
    ax1.plot(taus, df_dca_curve["M1 Gốc"], color=CLR_TEAL, linewidth=2.4, label="M1 Gốc")
    ax1.plot(taus, df_dca_curve["M2b SMOTE Thô"], color=CLR_RED, linestyle="--", linewidth=2.2, label="M2b SMOTE Thô (Chưa hiệu chỉnh)")
    ax1.plot(taus, df_dca_curve["M2b Sau trừ Δβ₀"], color=CLR_NAVY, linestyle="-.", linewidth=2.0, label="M2b Sau trừ $\\Delta\\beta_0$")
    ax1.set_ylim(-0.04, max(0.09, float(np.mean(y_test)) + 0.02))
    ax1.set_xlabel("Ngưỡng xác suất chỉ định chuyển tuyến (τ)", fontweight="bold")
    ax1.set_ylabel("Lợi ích ròng lâm sàng (Net Benefit)", fontweight="bold")
    ax1.set_title("A. Phân tích đường cong quyết định (DCA)", fontweight="bold", color=CLR_NAVY)
    ax1.legend(loc="upper right", frameon=True, fontsize=8.8)
    ax1.grid(True, linestyle="--", alpha=0.35)

    # Forest plot Bootstrap
    b_keys = [
        ("d_auc_m2b", "ΔAUC (M2b − M1)", CLR_TEAL),
        ("d_auc_m3", "ΔAUC (M3 − M1)", CLR_TEAL),
        ("d_brier_m2b_raw", "ΔBrier Thô (M2b − M1)", CLR_RED),
        ("d_brier_m3_raw", "ΔBrier Thô (M3 − M1)", CLR_RED),
        ("d_brier_m2b_corr", "ΔBrier Sau trừ $\\Delta\\beta_0$ (M2b − M1)", CLR_NAVY),
        ("d_brier_m3_corr", "ΔBrier Sau trừ $\\Delta\\beta_0$ (M3 − M1)", CLR_NAVY),
    ]
    y_pos = np.arange(len(b_keys))
    for idx, (bk, blbl, bclr) in enumerate(b_keys):
        arr = np.asarray(boot_diffs[bk], dtype=float)
        m_v = float(np.mean(arr))
        l_v, u_v = float(np.percentile(arr, 2.5)), float(np.percentile(arr, 97.5))
        ax2.errorbar(m_v, idx, xerr=[[m_v - l_v], [u_v - m_v]], fmt="o", color=bclr, ecolor=bclr, elinewidth=2.2, capsize=4)
        ax2.text(u_v + 0.003, idx, f"{m_v:+.4f} [{l_v:+.4f}; {u_v:+.4f}]", va="center", fontsize=8.8, color=bclr, fontweight="bold")
    ax2.axvline(0.0, color="black", linestyle="--", linewidth=1.2)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([x[1] for x in b_keys], fontweight="bold", fontsize=9)
    ax2.set_xlim(-0.035, 0.235)
    ax2.set_xlabel("Hiệu số kiểm định cặp so với M1 Gốc (KTC 95%)", fontweight="bold")
    ax2.set_title("B. Kiểm định cặp qua Bootstrap phân tầng", fontweight="bold", color=CLR_NAVY)
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    plt.tight_layout()
    fig.savefig(os.path.join(charts_dir, "3_DCA_va_Kiem_dinh_Bootstrap.png"), dpi=300, facecolor="white")
    plt.close(fig)


# ==============================================================================
# PHẦN 6: TẠO 3 FILE EXCEL MẪU THỬ NGHIỆM & GIAO DIỆN DÒNG LỆNH / MENU
# ==============================================================================

def create_3_sample_excel_files():
    """Tạo sẵn 3 file Excel mẫu thuộc 3 định dạng trong thư mục du_lieu_mau_thu_nghiem/."""
    sample_dir = os.path.join(BASE_DIR, "du_lieu_mau_thu_nghiem")
    os.makedirs(sample_dir, exist_ok=True)

    # 1. Dạng 1: File dữ liệu thô có các cột tần số nghe + mã lỗi 666/888
    rng = np.random.default_rng(42)
    n_raw = 300
    ages = rng.integers(20, 70, size=n_raw)
    genders_nhanes = rng.choice([1, 2], size=n_raw)  # 1=Nam, 2=Nữ
    bmis = np.round(rng.normal(28.5, 6.0, size=n_raw), 1)
    bmis[rng.choice(n_raw, size=5, replace=False)] = np.nan

    base_hearing = 6.0 + 0.35 * (ages - 20) + 4.5 * (genders_nhanes == 1) + 0.18 * ( np.nan_to_num(bmis, nan=28.5) - 25)
    df_raw_sample = pd.DataFrame({
        "SEQN": np.arange(90001, 90001 + n_raw),
        "RIDAGEYR": ages,
        "RIAGENDR": genders_nhanes,
        "BMXBMI": bmis,
        "AUXU500R": np.round(base_hearing + rng.normal(0, 6, n_raw), 0),
        "AUXU1K1R": np.round(base_hearing + rng.normal(1, 6, n_raw), 0),
        "AUXU1K2R": np.round(base_hearing + rng.normal(1, 6, n_raw), 0),
        "AUXU2KR": np.round(base_hearing + rng.normal(3, 8, n_raw), 0),
        "AUXU4KR": np.round(base_hearing + rng.normal(7, 10, n_raw), 0),
        "AUXU500L": np.round(base_hearing + rng.normal(0, 6, n_raw), 0),
        "AUXU1K1L": np.round(base_hearing + rng.normal(1, 6, n_raw), 0),
        "AUXU1K2L": np.round(base_hearing + rng.normal(1, 6, n_raw), 0),
        "AUXU2KL": np.round(base_hearing + rng.normal(3, 8, n_raw), 0),
        "AUXU4KL": np.round(base_hearing + rng.normal(7, 10, n_raw), 0),
    })
    # Cài mã lỗi 888 và 666 vào một số ô để kiểm chứng bộ lọc Cổng 1
    df_raw_sample.loc[0:4, "AUXU4KR"] = 888
    df_raw_sample.loc[5:8, "AUXU2KL"] = 666
    path_sample1 = os.path.join(sample_dir, "1_Mau_du_lieu_tho_do_thinh_luc_co_ma_666_888.xlsx")
    df_raw_sample.to_excel(path_sample1, index=False)

    # 2. Dạng 2: Bản sao bộ dữ liệu chuẩn 4.282 ca CDC NHANES
    path_sample2 = os.path.join(sample_dir, "2_Mau_du_lieu_NHANES_4282_ca_co_nhan.xlsx")
    if os.path.exists(DEFAULT_REF_CLEAN):
        import shutil
        shutil.copy2(DEFAULT_REF_CLEAN, path_sample2)

    # 3. Dạng 3: Danh sách 12 bệnh nhân mới đến khám tại trạm y tế (chỉ có Tuổi, Giới tính, BMI)
    df_new_patients = pd.DataFrame({
        "Ma_BN": [f"BN_{i:03d}" for i in range(1, 13)],
        "Tuổi": [25, 32, 38, 45, 48, 52, 55, 58, 60, 62, 65, 68],
        "Giới tính": ["Nữ", "Nam", "Nữ", "Nam", "Nữ", "Nam", "Nữ", "Nam", "Nam", "Nam", "Nữ", "Nam"],
        "BMI": [21.5, 24.2, 27.8, 26.4, 31.0, 28.9, 25.3, 30.2, 23.6, 29.4, 32.1, 31.5],
    })
    path_sample3 = os.path.join(sample_dir, "3_Mau_danh_sach_benh_nhan_moi_can_du_bao.xlsx")
    df_new_patients.to_excel(path_sample3, index=False)
    return path_sample1, path_sample2, path_sample3


def main():
    parser = argparse.ArgumentParser(
        description="Mô hình tổng hợp 12 tuần (6 cổng) xử lý file Excel mới - Nhóm 2 ĐHBK Hà Nội"
    )
    parser.add_argument(
        "--input", "-i", type=str, default=None,
        help="Đường dẫn tới file Excel (.xlsx, .xls, .csv) cần đưa vào xử lý."
    )
    parser.add_argument(
        "--output", "-o", type=str, default=None,
        help="Thư mục lưu kết quả đầu ra (bảng Excel + biểu đồ 300 DPI)."
    )
    parser.add_argument(
        "--bootstrap", "-b", type=int, default=1200,
        help="Số vòng lặp Bootstrap phân tầng tại Cổng 6 (mặc định: 1200)."
    )
    args = parser.parse_args()

    s1, s2, s3 = create_3_sample_excel_files()

    if args.input is not None:
        if not os.path.exists(args.input):
            print(f"[LỖI] Không tìm thấy file Excel: {args.input}")
            sys.exit(1)
        run_full_12_week_pipeline(args.input, output_dir=args.output, n_bootstrap=args.bootstrap)
        return

    # Nếu chạy không truyền tham số: hiển thị hướng dẫn và chạy thử nghiệm cả 2 chế độ
    print("\n[CHẠY KIỂM ĐỊNH TỰ ĐỘNG TRÊN DỮ LIỆU GỐC 4.282 CA & FILE BỆNH NHÂN MỚI]")
    if os.path.exists(s2):
        run_full_12_week_pipeline(
            s2,
            output_dir=os.path.join(BASE_DIR, "ket_qua_xu_ly_excel", "1_Ket_qua_Full_6_Cong_NHANES_4282_ca"),
            n_bootstrap=args.bootstrap
        )
    run_full_12_week_pipeline(
        s3,
        output_dir=os.path.join(BASE_DIR, "ket_qua_xu_ly_excel", "2_Ket_qua_Du_bao_12_Benh_nhan_moi"),
        n_bootstrap=200
    )
    run_full_12_week_pipeline(
        s1,
        output_dir=os.path.join(BASE_DIR, "ket_qua_xu_ly_excel", "3_Ket_qua_Tu_Du_lieu_tho_co_ma_666_888"),
        n_bootstrap=200
    )


if __name__ == "__main__":
    main()
