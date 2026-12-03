#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HỌC PHẦN: PHƯƠNG PHÁP THỐNG KÊ DỮ LIỆU Y SINH — ĐẠI HỌC BÁCH KHOA HÀ NỘI
ĐỀ TÀI: Ảnh hưởng của kỹ thuật cân bằng dữ liệu đến hiệu suất mô hình hồi quy logistic nhị phân
        trong dự đoán suy giảm thính lực trên dữ liệu Khảo sát Sức khỏe và Dinh dưỡng Quốc gia Hoa Kỳ 2015–2016
NHÓM THỰC HIỆN: Nhóm 2
GIẢNG VIÊN HƯỚNG DẪN: Tiến sĩ Trần Anh Vũ – Thạc sĩ Hoàng Quang Huy

TỆP MÃ NGUỒN: Code_tuan_12.py
MÔ TẢ: Mã nguồn tổng hợp tuần 12 — chốt toàn bộ bằng chứng của đồ án:
       1. Dựng sơ đồ người tham gia (participant flow) TRỰC TIẾP từ ba tệp CDC gốc và nhật ký loại trừ.
       2. Tổng hợp bảng kết quả chủ đạo từ hồ sơ tuần 9, 10, 11 (không tính lại bằng tay, không suy diễn).
       3. Xuất tám hình xuất bản: lưu đồ chọn mẫu, đường cong ROC, hiệu chuẩn trước/sau hiệu chỉnh,
          đường cong quyết định, phân bố tái lấy mẫu, forest plot 17 hiệu số cặp, forest plot tỷ số chênh,
          và hiệu suất theo phân nhóm.
       4. Xuất bảng tổng hợp Excel và hồ sơ JSON phục vụ quyển báo cáo cuối kỳ và bộ trang chiếu bảo vệ.
"""

import os
import json
import argparse
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
from sklearn.metrics import roc_curve, roc_auc_score

FEATS = ["Z_Age", "Male", "Z_BMI"]


def main():
    parser = argparse.ArgumentParser(description="Tổng hợp kết quả và hình — tuần 12")
    parser.add_argument("--output", type=str, default="ket_qua_tuan_12")
    parser.add_argument("--goc", type=str, default=os.path.join("..", ".."))
    args = parser.parse_args()

    base = os.path.dirname(os.path.abspath(__file__))
    out_dir = args.output if os.path.isabs(args.output) else os.path.join(base, args.output)
    goc = os.path.abspath(os.path.join(base, args.goc))
    hinh_dir = os.path.join(out_dir, "Hinh")
    os.makedirs(hinh_dir, exist_ok=True)

    k9 = json.load(open(os.path.join(base, "..", "Code_tuan_9", "ket_qua_tuan_9", "Ho_so_kiem_dinh_Tuan9.json"), encoding="utf-8"))
    k10 = json.load(open(os.path.join(base, "..", "Code_tuan_10", "ket_qua_tuan_10", "Ho_so_kiem_dinh_Tuan10.json"), encoding="utf-8"))
    k11 = json.load(open(os.path.join(base, "..", "Code_tuan_11", "ket_qua_tuan_11", "Ho_so_kiem_dinh_Tuan11.json"), encoding="utf-8"))
    pred = pd.read_csv(os.path.join(base, "..", "Code_tuan_10", "ket_qua_tuan_10", "du_doan_856_ca_tuan10.csv"))
    y = pred.Y.to_numpy(int)

    print("=" * 90)
    print("  TỔNG HỢP TUẦN 12 — CHỐT BẰNG CHỨNG VÀ DỰNG HÌNH XUẤT BẢN")
    print("=" * 90)

    # ------------------------------------------------------------------
    # 1. LƯU ĐỒ NGƯỜI THAM GIA — TÍNH TRỰC TIẾP TỪ TỆP GỐC CDC
    # ------------------------------------------------------------------
    print("\n--- 1. DỰNG LƯU ĐỒ NGƯỜI THAM GIA TỪ TỆP GỐC ---")
    raw = os.path.join(goc, "data", "raw")
    n_demo = len(pd.read_sas(os.path.join(raw, "DEMO_I.XPT"), format="xport"))
    n_bmx = len(pd.read_sas(os.path.join(raw, "BMX_I.XPT"), format="xport"))
    n_aux = len(pd.read_sas(os.path.join(raw, "AUX_I.XPT"), format="xport"))
    log = pd.read_csv(os.path.join(base, "..", "Code_tuan_6", "ket_qua_tuan_3",
                                   "Nhat_ky_loai_tru_300_ca_Tuan3.csv"))
    dem_loai = {str(k): int(v) for k, v in log["Exclusion_Category"].value_counts().items()}
    n_loai = len(log)
    n_sach = n_aux - n_loai
    print(f"  + DEMO_I = {n_demo:,d} ca; BMX_I = {n_bmx:,d} ca; AUX_I (20–69 tuổi có đo thính lực) = {n_aux:,d} ca")
    print(f"  + Nhật ký loại trừ = {n_loai:,d} ca; mẫu sạch = {n_sach:,d} ca")
    for k, v in dem_loai.items():
        print(f"      - {k}: {v} ca")
    assert n_sach == 4282 and n_loai == 300

    luu_do = pd.DataFrame([
        {"Buoc": 1, "Noi_dung": "Người tham gia NHANES 2015–2016 có dữ liệu nhân khẩu", "So_ca": n_demo},
        {"Buoc": 2, "Noi_dung": "Có dữ liệu nhân trắc (BMX_I)", "So_ca": n_bmx},
        {"Buoc": 3, "Noi_dung": "20–69 tuổi và hoàn thành đo thính lực thuần âm tại MEC (AUX_I)", "So_ca": n_aux},
    ] + [{"Buoc": 4, "Noi_dung": f"Loại trừ — {k}", "So_ca": -v} for k, v in dem_loai.items()] + [
        {"Buoc": 5, "Noi_dung": "Mẫu phân tích khóa sổ (đủ 8/8 ngưỡng nghe)", "So_ca": n_sach},
        {"Buoc": 6, "Noi_dung": "Tập huấn luyện (80%)", "So_ca": int(3426)},
        {"Buoc": 7, "Noi_dung": "Tập kiểm tra độc lập (20%)", "So_ca": int(856)},
    ])
    luu_do.to_csv(os.path.join(out_dir, "Bang_1_Luu_do_nguoi_tham_gia_Tuan12.csv"), index=False, encoding="utf-8-sig")

    NHAN_LOAI = {
        "1": "Thiếu toàn bộ 8 tần số",
        "2": "Không thể đo cả hai tai (mã 888)",
        "3": "Mã 666 — vượt ngưỡng máy đo",
        "4": "Mã 888 một phần tần số",
        "5": "Thiếu một phần tần số",
        "6": "Hỗn hợp NaN / 888 / 666",
    }
    fig, ax = plt.subplots(figsize=(11.5, 7.8), dpi=200)
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)

    def hop(x0, y0, w, h, ten, so):
        ax.add_patch(plt.Rectangle((x0, y0), w, h, facecolor="#F4F6F8",
                                   edgecolor="#BF1E32", linewidth=1.6))
        ax.text(x0 + w / 2, y0 + h * 0.62, ten, ha="center", va="center", fontsize=9.2, color="#19242C")
        ax.text(x0 + w / 2, y0 + h * 0.26, so, ha="center", va="center",
                fontsize=9.6, color="#BF1E32", fontweight="bold")

    muc = [
        ("Người tham gia NHANES 2015–2016 (DEMO_I)", f"n = {n_demo:,}", 0.875),
        ("Có dữ liệu nhân trắc (BMX_I)", f"n = {n_bmx:,}", 0.700),
        ("20–69 tuổi, hoàn thành đo thính lực tại MEC (AUX_I)", f"n = {n_aux:,}", 0.525),
        ("Mẫu phân tích khóa sổ (đủ 8/8 ngưỡng nghe, PTA4 tính được)", f"n = {n_sach:,}", 0.320),
    ]
    for ten, so, yy in muc:
        hop(0.20, yy, 0.60, 0.105, ten, so)
    for yy in [0.875, 0.700, 0.525]:
        ax.annotate("", xy=(0.50, yy - 0.070), xytext=(0.50, yy),
                    arrowprops=dict(arrowstyle="-|>", color="#19242C", lw=1.4))

    # Loại trừ nằm bên phải, nối bằng mũi tên vào bước AUX_I -> mẫu sạch
    ax.annotate("", xy=(0.80, 0.372), xytext=(0.875, 0.372),
                arrowprops=dict(arrowstyle="-|>", color="#5B6770", lw=1.2, ls="--"))
    dong = [f"Loại trừ {n_loai} ca:"]
    for k, v in dem_loai.items():
        dong.append(f"• {NHAN_LOAI.get(str(k)[0], k)}: {v}")
    ax.text(0.885, 0.44, "\n".join(dong), fontsize=7.8, color="#19242C", va="top", linespacing=1.5)

    # Tách hai nhánh train / test
    ax.annotate("", xy=(0.30, 0.175), xytext=(0.50, 0.320),
                arrowprops=dict(arrowstyle="-|>", color="#19242C", lw=1.4))
    ax.annotate("", xy=(0.70, 0.175), xytext=(0.50, 0.320),
                arrowprops=dict(arrowstyle="-|>", color="#19242C", lw=1.4))
    hop(0.06, 0.06, 0.38, 0.115, "Tập huấn luyện (80%)", "n = 3.426 — 286 ca bệnh (8,35%)")
    hop(0.56, 0.06, 0.38, 0.115, "Tập kiểm tra độc lập (20%)", "n = 856 — 71 ca bệnh (8,29%)")

    ax.text(0.5, 0.985, "Sơ đồ người tham gia (STROBE) — NHANES 2015–2016", ha="center",
            fontsize=13, fontweight="bold", color="#BF1E32")
    plt.tight_layout()
    fig.savefig(os.path.join(hinh_dir, "Hinh_1_Luu_do_nguoi_tham_gia.png"), bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # 2. ĐƯỜNG CONG ROC
    # ------------------------------------------------------------------
    print("\n--- 2. VẼ ĐƯỜNG CONG ROC VÀ HIỆU CHUẨN ---")
    fig, ax = plt.subplots(figsize=(6.6, 6.0), dpi=200)
    for ma, ten, mau in [("M1", "M1 — Đối chứng gốc", "#19242C"), ("M2A", "M2A — Nội suy liên tục", "#BF1E32"),
                         ("M2B", "M2B — Bảo toàn giới tính", "#E08A3C"), ("M3", "M3 — Trọng số lớp", "#2E6F9E")]:
        fpr, tpr, _ = roc_curve(y, pred[f"p_{ma}"])
        ax.plot(fpr, tpr, color=mau, lw=1.8, label=f"{ten} (AUROC = {roc_auc_score(y, pred[f'p_{ma}']):.4f})")
    ax.plot([0, 1], [0, 1], "--", color="grey", lw=1)
    ax.set_xlabel("1 − độ đặc hiệu", fontsize=10)
    ax.set_ylabel("Độ nhạy", fontsize=10)
    ax.set_title("Đường cong ROC trên tập kiểm tra độc lập (856 ca)", fontsize=11, fontweight="bold", color="#BF1E32")
    ax.legend(loc="lower right", fontsize=8.4, frameon=False)
    ax.grid(alpha=0.25)
    plt.tight_layout()
    fig.savefig(os.path.join(hinh_dir, "Hinh_2_Duong_cong_ROC.png"), bbox_inches="tight")
    plt.close(fig)

    # Hiệu chuẩn thập phân vị trước và sau hiệu chỉnh
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.0), dpi=200)
    for ax, cot, tieu_de in [(axes[0], "p_M2A", "Trước hiệu chỉnh (xác suất thô)"),
                             (axes[1], "p_M2A_hieu_chinh", "Sau phép trừ độ dịch +2,3960")]:
        bins = pd.qcut(pred[cot].rank(method="first"), 10, labels=False)
        xs = [pred.loc[bins == g, cot].mean() for g in range(10)]
        ys_ = [y[(bins == g).to_numpy()].mean() for g in range(10)]
        ax.plot([0, 0.9], [0, 0.9], "--", color="grey", lw=1, label="Đường lý tưởng")
        ax.plot(xs, ys_, "o-", color="#BF1E32", lw=1.8, ms=5, label="M2A")
        ax.set_xlim(0, 0.9)
        ax.set_ylim(0, 0.9)
        ax.set_xlabel("Xác suất dự báo trung bình", fontsize=10)
        ax.set_ylabel("Tỷ lệ bệnh quan sát", fontsize=10)
        ax.set_title(tieu_de, fontsize=10.5)
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8.4, frameon=False)
    fig.suptitle("Hiệu chuẩn theo mười nhóm thập phân vị — M2A trên 856 ca", fontsize=12,
                 fontweight="bold", color="#BF1E32")
    plt.tight_layout()
    fig.savefig(os.path.join(hinh_dir, "Hinh_3_Hieu_chuan_truoc_sau.png"), bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # 3. ĐƯỜNG CONG QUYẾT ĐỊNH
    # ------------------------------------------------------------------
    print("--- 3. VẼ ĐƯỜNG CONG LỢI ÍCH RÒNG ---")
    dca = pd.read_csv(os.path.join(base, "..", "Code_tuan_10", "ket_qua_tuan_10",
                                   "duong_cong_quyet_dinh_DCA_Tuan10.csv"))
    fig, ax = plt.subplots(figsize=(7.4, 5.2), dpi=200)
    ax.plot(dca.Nguong, dca.M1, color="#19242C", lw=2.0, label="M1 (xác suất đã hiệu chuẩn)")
    ax.plot(dca.Nguong, dca.M3_sau_hieu_chinh, color="#2E6F9E", lw=1.7, ls="-.", label="M3 sau hiệu chỉnh")
    ax.plot(dca.Nguong, dca.M2A_tho, color="#BF1E32", lw=1.7, ls="--", label="M2A thô (chưa hiệu chỉnh)")
    ax.plot(dca.Nguong, dca.Sang_loc_toan_bo, color="grey", lw=1.2, ls=":", label="Sàng lọc toàn bộ")
    ax.axhline(0, color="black", lw=0.9, label="Không can thiệp")
    ax.set_ylim(-0.10, 0.10)
    ax.set_xlabel("Ngưỡng ưu tiên lâm sàng", fontsize=10)
    ax.set_ylabel("Lợi ích ròng", fontsize=10)
    ax.set_title("Đường cong quyết định trên 856 ca kiểm tra", fontsize=11, fontweight="bold", color="#BF1E32")
    ax.legend(fontsize=8.2, frameon=False)
    ax.grid(alpha=0.25)
    plt.tight_layout()
    fig.savefig(os.path.join(hinh_dir, "Hinh_4_Duong_cong_quyet_dinh.png"), bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # 4. PHÂN BỐ TÁI LẤY MẪU
    # ------------------------------------------------------------------
    print("--- 4. VẼ PHÂN BỐ 1.200 VÒNG TÁI LẤY MẪU ---")
    boot = pd.read_csv(os.path.join(base, "..", "Code_tuan_11", "ket_qua_tuan_11", "tai_lay_mau_1200_vong_tuan11.csv"))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), dpi=200)
    d_auc = boot.auc_M2A - boot.auc_M1
    axes[0].hist(d_auc, bins=40, color="#2E6F9E", alpha=0.85)
    axes[0].axvline(0, color="#BF1E32", lw=1.6, ls="--")
    axes[0].set_title(f"Hiệu số AUROC (M2A − M1)\ntrung vị = {np.median(d_auc):+.5f}", fontsize=10)
    axes[0].set_xlabel("ΔAUROC", fontsize=9.5)
    axes[0].set_ylabel("Số vòng lặp", fontsize=9.5)
    d_brier = boot.brier_M2A - boot.brier_M1
    axes[1].hist(d_brier, bins=40, color="#BF1E32", alpha=0.85)
    axes[1].axvline(0, color="#19242C", lw=1.6, ls="--")
    axes[1].set_title(f"Hiệu số Brier thô (M2A − M1)\ntrung vị = {np.median(d_brier):+.4f}", fontsize=10)
    axes[1].set_xlabel("ΔBrier", fontsize=9.5)
    for ax in axes:
        ax.grid(alpha=0.22)
    fig.suptitle("Phân bố 1.200 vòng tái lấy mẫu phân tầng (71 ca bệnh + 785 ca không bệnh mỗi vòng)",
                 fontsize=11, fontweight="bold", color="#BF1E32")
    plt.tight_layout()
    fig.savefig(os.path.join(hinh_dir, "Hinh_5_Phan_bo_tai_lay_mau.png"), bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # 5. FOREST PLOT 17 HIỆU SỐ
    # ------------------------------------------------------------------
    print("--- 5. VẼ FOREST PLOT 17 HIỆU SỐ CẶP ---")
    ss = pd.read_csv(os.path.join(base, "..", "Code_tuan_11", "ket_qua_tuan_11",
                                  "Bang_1_Muoi_bay_hieu_so_cap_va_Holm_Tuan11.csv"))
    fig, ax = plt.subplots(figsize=(9.2, 6.4), dpi=200)
    ss2 = ss.iloc[::-1].reset_index(drop=True)
    ys_ = np.arange(len(ss2))
    for i, r in ss2.iterrows():
        mau = "#BF1E32" if r.Y_nghia_sau_Holm == "Có" else "#5B6770"
        ax.plot([r.CI95_thap, r.CI95_cao], [i, i], color=mau, lw=2.0)
        ax.plot(r.Diem_trung_vi, i, "o", color=mau, ms=5)
    ax.axvline(0, color="black", lw=1.0)
    ten_ngan = {
        "A1": "ΔAUROC (M2A − M1)", "A2": "ΔAUROC (M2B − M1)",
        "A3": "ΔAUROC (M3 − M1)",
        "B1": "ΔAUPRC (M2A − M1)", "B2": "ΔAUPRC (M2B − M1)",
        "B3": "ΔAUPRC (M3 − M1)",
        "C1": "ΔBA: M2A@0,50 − M1@Bayes",
        "C2": "ΔBA: M2B@0,50 − M1@Bayes",
        "C3": "ΔBA: M3@0,50 − M1@Bayes",
        "C4": "ΔBA: M2A@0,50 − M1@Youden",
        "C5": "ΔBA: M1@Youden − M1@Bayes",
        "D1": "ΔBrier thô (M2A − M1)", "D2": "ΔBrier thô (M2B − M1)",
        "D3": "ΔBrier thô (M3 − M1)",
        "E1": "ΔNB@0,15 (M2A − M1)", "E2": "ΔNB@0,15 (M2B − M1)",
        "E3": "ΔNB@0,15 (M3 − M1)",
    }
    nhan = [f"{r.Ma_so_sanh}: {ten_ngan.get(r.Ma_so_sanh, r.Noi_dung[:40])}"
            for _, r in ss2.iterrows()]
    ax.set_yticks(ys_)
    ax.set_yticklabels(nhan, fontsize=7.2)
    ax.set_xlabel("Hiệu số (không cùng đơn vị giữa các nhóm chỉ số)", fontsize=9)
    ax.set_title("Mười bảy hiệu số cặp với khoảng tin cậy 95% (1.200 vòng)\n"
                 "đỏ = còn ý nghĩa sau hiệu chỉnh Holm; xám = không", fontsize=10.5,
                 fontweight="bold", color="#BF1E32")
    ax.grid(alpha=0.22, axis="x")
    plt.tight_layout()
    fig.savefig(os.path.join(hinh_dir, "Hinh_6_Forest_17_hieu_so.png"), bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # 6. FOREST PLOT TỶ SỐ CHÊNH
    # ------------------------------------------------------------------
    print("--- 6. VẼ FOREST PLOT TỶ SỐ CHÊNH ---")
    hs = pd.DataFrame(k9["he_so_mo_hinh"])
    rows = []
    for ma in ("M1", "M2A", "M2B", "M3"):
        for f, nhan_f, he_so in [("Z_Age", "Tuổi (+10 năm)", 10 / 14.1262),
                                 ("Male", "Nam so với nữ", 1.0),
                                 ("Z_BMI", "BMI (+5 kg/m²)", 5 / 7.2807)]:
            b = k9["he_so_mo_hinh"][ma]["coef_glm"][f] * he_so
            se = k9["he_so_mo_hinh"][ma]["se"][f] * he_so
            rows.append({"Mo_hinh": ma, "Bien": nhan_f, "OR": np.exp(b),
                         "lo": np.exp(b - 1.959964 * se), "hi": np.exp(b + 1.959964 * se)})
    df_or = pd.DataFrame(rows)
    fig, ax = plt.subplots(figsize=(7.6, 4.8), dpi=200)
    mau_map = {"M1": "#19242C", "M2A": "#BF1E32", "M2B": "#E08A3C", "M3": "#2E6F9E"}
    labels, ypos = [], 0
    for bien in ["Tuổi (+10 năm)", "Nam so với nữ", "BMI (+5 kg/m²)"]:
        for ma in ("M1", "M2A", "M2B", "M3"):
            r = df_or[(df_or.Bien == bien) & (df_or.Mo_hinh == ma)].iloc[0]
            ax.plot([r.lo, r.hi], [ypos, ypos], color=mau_map[ma], lw=2)
            ax.plot(r.OR, ypos, "o", color=mau_map[ma], ms=5)
            labels.append(f"{bien} — {ma}")
            ypos += 1
        ypos += 1
    ax.axvline(1.0, color="black", lw=1)
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=7.4)
    ax.set_xscale("log")
    ax.set_xticks([1.0, 1.5, 2.0, 3.0, 4.0, 5.0])
    ax.xaxis.set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlabel("Tỷ số chênh (thang lô-gít)", fontsize=9.5)
    ax.set_title("Tỷ số chênh của ba biến dự báo theo bốn nhánh mô hình", fontsize=11,
                 fontweight="bold", color="#BF1E32")
    ax.grid(alpha=0.22, axis="x")
    plt.tight_layout()
    fig.savefig(os.path.join(hinh_dir, "Hinh_7_He_so_OR.png"), bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # 7. PHÂN NHÓM
    # ------------------------------------------------------------------
    print("--- 7. VẼ HIỆU SUẤT THEO PHÂN NHÓM ---")
    nhom = pd.DataFrame(k10["phan_nhom"])
    fig, ax = plt.subplots(figsize=(7.8, 4.6), dpi=200)
    xpos = np.arange(len(nhom))
    ax.bar(xpos - 0.2, nhom.AUROC_M1, width=0.38, color="#BF1E32", label="AUROC M1")
    ax.bar(xpos + 0.2, nhom.M1_Se, width=0.38, color="#2E6F9E", label="Độ nhạy M1 @ Bayes")
    ax.set_xticks(xpos)
    ax.set_xticklabels(nhom.Phan_nhom, fontsize=8.6)
    ax.set_ylim(0, 1.05)
    ax.axhline(0.5, color="grey", lw=0.9, ls="--")
    ax.set_title("Hiệu suất M1 theo phân nhóm giới tính và tuổi (856 ca)", fontsize=11,
                 fontweight="bold", color="#BF1E32")
    ax.legend(fontsize=8.4, frameon=False)
    ax.grid(alpha=0.22, axis="y")
    plt.tight_layout()
    fig.savefig(os.path.join(hinh_dir, "Hinh_8_Phan_nhom.png"), bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # 8. BẢNG TỔNG HỢP CHỦ ĐẠO
    # ------------------------------------------------------------------
    print("\n--- 8. XUẤT BẢNG TỔNG HỢP CHỦ ĐẠO ---")
    tong_hop = pd.DataFrame([
        {"Chi_so": "AUROC M1 trên 856 ca", "Gia_tri": f"{k10['ket_qua_delong'][0]['AUROC']:.4f}",
         "CI95": f"[{k10['ket_qua_delong'][0]['AUROC_CI_thap']:.4f}; {k10['ket_qua_delong'][0]['AUROC_CI_cao']:.4f}]",
         "Nguon": "Code_tuan_10"},
        {"Chi_so": "AUROC M2A trên 856 ca", "Gia_tri": f"{k10['ket_qua_delong'][1]['AUROC']:.4f}",
         "CI95": f"[{k10['ket_qua_delong'][1]['AUROC_CI_thap']:.4f}; {k10['ket_qua_delong'][1]['AUROC_CI_cao']:.4f}]",
         "Nguon": "Code_tuan_10"},
        {"Chi_so": "ΔAUROC (M2A − M1), 1.200 vòng", "Gia_tri": f"{k11['hi_u_so_cap'][0]['Diem_trung_vi']:+.5f}",
         "CI95": f"[{k11['hi_u_so_cap'][0]['CI95_thap']:+.5f}; {k11['hi_u_so_cap'][0]['CI95_cao']:+.5f}]",
         "Nguon": "Code_tuan_11"},
        {"Chi_so": "Độ nhạy M1 @ Bayes", "Gia_tri": f"{k10['ket_qua_sau_cau_hinh'][4]['Do_nhay']*100:.2f}%",
         "CI95": f"[{k10['ket_qua_sau_cau_hinh'][4]['Se_CI_thap']*100:.2f}%; {k10['ket_qua_sau_cau_hinh'][4]['Se_CI_cao']*100:.2f}%]",
         "Nguon": "Code_tuan_10"},
        {"Chi_so": "Điểm Brier M1", "Gia_tri": f"{k10['hieu_chuan'][0]['Brier']:.4f}",
         "CI95": f"[{[r for r in k11['khoang_tin_cay'] if r['Chi_so']=='Brier M1'][0]['CI95_percentile_thap']:.4f}; "
                 f"{[r for r in k11['khoang_tin_cay'] if r['Chi_so']=='Brier M1'][0]['CI95_percentile_cao']:.4f}]",
         "Nguon": "Code_tuan_10/11"},
        {"Chi_so": "Điểm Brier M2A thô", "Gia_tri": f"{k10['hieu_chuan'][1]['Brier']:.4f}", "CI95": "—",
         "Nguon": "Code_tuan_10"},
        {"Chi_so": "Điểm Brier M2A sau trừ +2,3960", "Gia_tri": f"{k10['hieu_chuan'][2]['Brier']:.4f}", "CI95": "—",
         "Nguon": "Code_tuan_10"},
        {"Chi_so": "Lợi ích ròng M1 @ 0,0835", "Gia_tri": f"{k10['loi_ich_rong'][1]['M1_dong_goi']:+.4f}", "CI95": "—",
         "Nguon": "Code_tuan_10"},
        {"Chi_so": "Lợi ích ròng M3 thô @ 0,15", "Gia_tri": f"{k10['loi_ich_rong'][3]['M3_tho']:+.4f}", "CI95": "—",
         "Nguon": "Code_tuan_10"},
        {"Chi_so": "Số hiệu số cặp có CI chứa 0", "Gia_tri": f"{k11['so_CI_chua_0']}/17", "CI95": "—",
         "Nguon": "Code_tuan_11"},
        {"Chi_so": "Số hiệu số còn ý nghĩa sau Holm", "Gia_tri": f"{k11['so_y_nghia_sau_Holm']}/17", "CI95": "—",
         "Nguon": "Code_tuan_11"},
        {"Chi_so": "AUROC nhánh trường hợp đầy đủ (M1)", "Gia_tri": f"{k11['truong_hop_day_du'][0]['AUROC']:.4f}",
         "CI95": "—", "Nguon": "Code_tuan_11"},
        {"Chi_so": "AUROC tại ngưỡng bệnh 20 dB", "Gia_tri": f"{k11['nguong_benh'][0]['AUROC_M1']:.4f}", "CI95": "—",
         "Nguon": "Code_tuan_11"},
        {"Chi_so": "AUROC tại ngưỡng bệnh 30 dB", "Gia_tri": f"{k11['nguong_benh'][2]['AUROC_M1']:.4f}", "CI95": "—",
         "Nguon": "Code_tuan_11"},
        {"Chi_so": "EPV (286 biến cố / 3 biến)", "Gia_tri": f"{k9['chan_doan']['EPV']:.2f}", "CI95": "—",
         "Nguon": "Code_tuan_9"},
        {"Chi_so": "VIF lớn nhất", "Gia_tri": f"{max(k9['chan_doan']['VIF'].values()):.4f}", "CI95": "—",
         "Nguon": "Code_tuan_9"},
    ])
    tong_hop.to_csv(os.path.join(out_dir, "Bang_2_Tong_hop_chi_so_chu_dao_Tuan12.csv"), index=False, encoding="utf-8-sig")

    with pd.ExcelWriter(os.path.join(out_dir, "Tong_hop_bang_bieu_Tuan12.xlsx"), engine="openpyxl") as writer:
        luu_do.to_excel(writer, sheet_name="1_Luu_do_nguoi_tham_gia", index=False)
        tong_hop.to_excel(writer, sheet_name="2_Chi_so_chu_dao", index=False)
        ss.to_excel(writer, sheet_name="3_17_hieu_so", index=False)
        nhom.to_excel(writer, sheet_name="4_Phan_nhom", index=False)

    master = {
        "tuan_bao_cao": "Tổng hợp tuần 12",
        "luu_do": {"demo": n_demo, "bmx": n_bmx, "aux": n_aux, "loai_tru": n_loai,
                   "mau_sach": n_sach, "chi_tiet_loai_tru": dem_loai},
        "chi_so_chu_dao": tong_hop.to_dict(orient="records"),
        "hinh": sorted(os.listdir(hinh_dir)),
    }
    with open(os.path.join(out_dir, "Ho_so_tong_hop_Tuan12.json"), "w", encoding="utf-8") as jf:
        json.dump(master, jf, ensure_ascii=False, indent=2)

    print(f"  + Đã xuất 2 bảng, 8 hình và sổ tổng hợp tại:\n    {out_dir}")
    print(f"  + Hình: " + ", ".join(sorted(os.listdir(hinh_dir))))
    print("\n" + "=" * 90)
    print("  HOÀN TẤT TỔNG HỢP TUẦN 12!")
    print("=" * 90)


if __name__ == "__main__":
    main()
