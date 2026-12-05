# HỆ THỐNG MÔ HÌNH TỔNG HỢP XỬ LÝ XUYÊN SUỐT 12 TUẦN (6 CỔNG KIỂM TRA) — NHÓM 2

**Đề tài:** Ảnh hưởng của kỹ thuật cân bằng dữ liệu đến mô hình hồi quy logistic trong dự đoán suy giảm thính lực  
**Học phần:** Phương pháp thống kê dữ liệu y sinh (`ET3168`) — Đại học Bách khoa Hà Nội  
**Giảng viên hướng dẫn:** TS. Trần Anh Vũ – ThS. Hoàng Quang Huy  
**Nhóm thực hiện:** Nhóm 2 — Đặng Thanh Huyền (`202414520`), Tô Gia Khánh (`202414523`)

---

## 1. Cấu trúc thư mục `Mo_hinh_tong_hop_Nhom2/`

1. **`mo_hinh_tong_hop_12_tuan.py`**: Lõi mô hình tích hợp toàn bộ công thức toán học và thuật toán của 12 tuần (6 cổng kiểm tra chất lượng) viết thuần trên `NumPy` + `SciPy` + `Pandas` + `Matplotlib`.
2. **`chay_mo_hinh_chon_file_excel.py`**: Giao diện tương tác trực quan cho phép mở cửa sổ chọn file Excel bất kỳ trên máy tính, chạy 3 bộ dữ liệu mẫu hoặc nhập trực tiếp `Tuổi, Giới tính, BMI` của 1 bệnh nhân mới trên màn hình.
3. **`mo_hinh_chuan_nhom2_da_khoa.json`**: Tệp lưu trữ bộ tham số đã khóa của 4 nhánh mô hình (`M1 Gốc`, `M2a SMOTE cổ điển`, `M2b SMOTE phân tầng giới tính`, `M3 Trọng số lớp`), ngưỡng quyết định Bayes ($\tau^* = 0,0835$) và hằng số dịch hệ số chặn lý thuyết King & Zeng ($\Delta\beta_0 = +2,3960$).
4. **`du_lieu_mau_thu_nghiem/`**: Chứa 3 file Excel mẫu đại diện cho 3 định dạng đầu vào:
   - `1_Mau_du_lieu_tho_do_thinh_luc_co_ma_666_888.xlsx` (Dữ liệu thô có các cột tần số nghe `AUXU...` còn chứa mã lỗi `666/888` và `NaN`).
   - `2_Mau_du_lieu_NHANES_4282_ca_co_nhan.xlsx` (Bộ dữ liệu chuẩn $N = 4.282$ ca CDC NHANES).
   - `3_Mau_danh_sach_benh_nhan_moi_can_du_bao.xlsx` (Danh sách bệnh nhân mới chỉ có `Tuổi`, `Giới tính`, `BMI` cần dự báo xác suất và phân tầng 3 mức).
5. **`ket_qua_xu_ly_excel/`**: Thư mục tự động lưu trữ Báo cáo Excel đa sheet (`13 sheets` cho chế độ Full 6 cổng, `2 sheets` cho chế độ Dự báo bệnh nhân mới) kèm thư mục biểu đồ `bieu_do_300dpi/`.

---

## 2. Cách sử dụng nhanh

### Cách 1: Chạy giao diện chọn file Excel hoặc nhập bệnh nhân mới
```bash
python3 chay_mo_hinh_chon_file_excel.py
```

### Cách 2: Đưa trực tiếp một file Excel bất kỳ vào xử lý qua dòng lệnh
```bash
python3 mo_hinh_tong_hop_12_tuan.py --input "duong_dan_toi_file_excel_moi.xlsx"
```
*(Tùy chọn thêm `--output "thu_muc_ket_qua"` và `--bootstrap 1200` để chỉ định số vòng lặp Bootstrap tại Cổng 6).*
