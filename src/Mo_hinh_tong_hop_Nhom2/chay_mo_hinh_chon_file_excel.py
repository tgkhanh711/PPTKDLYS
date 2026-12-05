#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Giao diện tương tác trực quan chọn file Excel bất kỳ để đưa vào Mô hình Tổng hợp 12 tuần (6 cổng).
Hỗ trợ:
- Mở cửa sổ chọn file Excel (.xlsx / .xls / .csv) trên macOS hoặc chọn từ Menu.
- Nhập nhanh thông tin 1 bệnh nhân mới (Tuổi, Giới tính, BMI) để tính ngay xác suất
  suy giảm thính lực trên 4 nhánh và phân loại Phác đồ 3 tầng.
"""
import os
import sys
import subprocess
import pandas as pd

from mo_hinh_tong_hop_12_tuan import (
    BASE_DIR, create_3_sample_excel_files, run_full_12_week_pipeline,
    ensure_pretrained_nhanes_model, predict_prob_from_params, classify_clinical_triage_3tiers
)


def pick_excel_file_macos():
    """Mở hộp thoại chọn file Excel gốc của macOS bằng AppleScript (không phụ thuộc Tkinter)."""
    script = (
        'POSIX path of (choose file with prompt '
        '"Chọn file Excel (.xlsx, .xls, .csv) cần đưa vào Mô hình Nhóm 2:" '
        'of type {"xlsx", "xls", "csv", "org.openxmlformats.spreadsheetml.sheet"})'
    )
    try:
        res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, check=True)
        path = res.stdout.strip()
        if path and os.path.exists(path):
            return path
    except Exception:
        pass
    return None


def interactive_single_patient():
    """Cho phép nhập trực tiếp Tuổi, Giới tính, BMI của 1 bệnh nhân để xem ngay kết quả."""
    print("\n--- DỰ BÁO NHANH CHO 1 BỆNH NHÂN MỚI ---")
    try:
        age = float(input("• Nhập Tuổi (năm, ví dụ 60): ").strip())
        g_in = input("• Nhập Giới tính (Nam=1 / Nữ=0): ").strip().lower()
        gender_male = 1.0 if g_in in ("1", "nam", "male", "m") else 0.0
        bmi = float(input("• Nhập Chỉ số khối BMI (kg/m², ví dụ 28.5): ").strip())
    except Exception as e:
        print(f"[Lỗi nhập liệu]: {e}")
        return

    art = ensure_pretrained_nhanes_model()
    tau = float(art["pi_train_bayes_threshold"])
    db0 = float(art["delta_beta0_king_zeng"])
    import numpy as np
    X = np.array([[age, gender_male, bmi]], dtype=float)

    lp1, p1 = predict_prob_from_params(X, art["models"]["M1"]["intercept"], art["models"]["M1"]["coefs"], 0.0)
    _, p2b_raw = predict_prob_from_params(X, art["models"]["M2b"]["intercept"], art["models"]["M2b"]["coefs"], 0.0)
    _, p2b_cor = predict_prob_from_params(X, art["models"]["M2b"]["intercept"], art["models"]["M2b"]["coefs"], db0)
    _, p3_raw = predict_prob_from_params(X, art["models"]["M3"]["intercept"], art["models"]["M3"]["coefs"], 0.0)
    _, p3_cor = predict_prob_from_params(X, art["models"]["M3"]["intercept"], art["models"]["M3"]["coefs"], db0)
    tiers, actions = classify_clinical_triage_3tiers(p1, tau_bayes=tau, tau_high=0.15)

    print("\n" + "=" * 72)
    print(f"KẾT QUẢ DỰ BÁO: Tuổi = {age:.0f} | Giới = {'Nam' if gender_male==1 else 'Nữ'} | BMI = {bmi:.1f} kg/m²")
    print("-" * 72)
    print(f"• Logit(p) mô hình M1 gốc                    : {lp1[0]:+.4f}")
    print(f"• Xác suất M1 Gốc (Chuẩn khuyến nghị)        : {p1[0]*100:.2f}%")
    print(f"• Xác suất M2b SMOTE Thô (Bị dịch +{db0:.4f})   : {p2b_raw[0]*100:.2f}%  --> Sau trừ Δβ₀: {p2b_cor[0]*100:.2f}%")
    print(f"• Xác suất M3 Trọng số Thô (Bị dịch +{db0:.4f}) : {p3_raw[0]*100:.2f}%  --> Sau trừ Δβ₀: {p3_cor[0]*100:.2f}%")
    print(f"• Phân tầng Phác đồ 3 mức (τ* = {tau*100:.2f}%)      : {tiers[0]}")
    print(f"• Khuyến nghị lâm sàng                       : {actions[0]}")
    print("=" * 72)


def main_menu():
    s1, s2, s3 = create_3_sample_excel_files()
    print("=" * 78)
    print("  MÔ HÌNH TỔNG HỢP 12 TUẦN (6 CỔNG KIỂM TRA) XỬ LÝ FILE EXCEL MỚI — NHÓM 2")
    print("=" * 78)
    print("Chọn chế độ làm việc:")
    print("  [1] Mở cửa sổ chọn 1 file Excel bất kỳ từ máy tính để xử lý")
    print("  [2] Nhập đường dẫn file Excel trực tiếp từ bàn phím")
    print("  [3] Chạy thử Mẫu 1: File dữ liệu thô đo thính lực (còn mã lỗi 666/888)")
    print("  [4] Chạy thử Mẫu 2: Bộ dữ liệu chuẩn 4.282 ca CDC NHANES (Full 6 cổng)")
    print("  [5] Chạy thử Mẫu 3: File danh sách 12 bệnh nhân mới cần dự báo & phân tầng")
    print("  [6] Nhập nhanh Tuổi, Giới tính, BMI của 1 bệnh nhân trên màn hình")
    print("  [0] Thoát")
    choice = input("\nNhập lựa chọn của bạn (0–6): ").strip()

    if choice == "1":
        path = pick_excel_file_macos()
        if path:
            run_full_12_week_pipeline(path)
        else:
            print("Bạn chưa chọn file hoặc hộp thoại bị hủy. Vui lòng nhập đường dẫn:")
            p_manual = input("Đường dẫn file Excel: ").strip().strip('"').strip("'")
            if os.path.exists(p_manual):
                run_full_12_week_pipeline(p_manual)
    elif choice == "2":
        p_manual = input("Nhập đường dẫn file Excel (.xlsx/.csv): ").strip().strip('"').strip("'")
        if os.path.exists(p_manual):
            run_full_12_week_pipeline(p_manual)
        else:
            print(f"[Lỗi] Không tìm thấy file: {p_manual}")
    elif choice == "3":
        run_full_12_week_pipeline(s1, n_bootstrap=300)
    elif choice == "4":
        run_full_12_week_pipeline(s2, n_bootstrap=1200)
    elif choice == "5":
        run_full_12_week_pipeline(s3)
    elif choice == "6":
        interactive_single_patient()
    else:
        print("Đã thoát chương trình.")


if __name__ == "__main__":
    main_menu()
