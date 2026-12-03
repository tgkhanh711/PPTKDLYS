# 04. Kế hoạch tái lập

| Mục đích | Người khác chạy lại được và ra cùng kết quả |
|---|---|
| Chuẩn đầu ra | CLO3 |
| Hạn | Kế hoạch ở M2; kết quả chạy lại ở M3 |

## Quản lý

**Quy ước nhánh và commit** (theo CONTRIBUTING hoặc quy ước riêng)

Nhánh chính `main` luôn ở trạng thái chạy được. Mỗi mốc có một nhánh `m1`…`m4`; mỗi tuần một nhánh `tuan-XX`. Thông điệp commit theo dạng `tuần XX: <việc đã làm>`, ví dụ `tuần 10: thêm DeLong và đường cong quyết định`. Không commit trực tiếp tệp kết quả lớn; chỉ commit mã sinh ra chúng.

**Môi trường** (phiên bản Python, tệp khoá phiên bản)

Python 3.12 trở lên. Toàn bộ phiên bản thư viện khoá trong `requirements.txt` (pandas 2.3.3, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, scikit-learn 1.9.1, matplotlib 3.11.2, openpyxl 3.1.5, pyyaml 6.0.4, nbformat 5.11.1, nbclient 0.11.0, ipykernel 7.4.0, pytest 9.2.0). Cài bằng `python run.py setup`, tạo môi trường ảo cục bộ `.venv`, không cần quyền quản trị.

**Từ điển dữ liệu** (vị trí và người cập nhật; xem data/data_dictionary.csv)

`data/data_dictionary.csv` mô tả từng cột của ba tệp trong `data/processed/`: `nhanes_cohort.csv`, `model_metrics.csv`, `pairwise_contrasts.csv`. Người cập nhật: Tô Gia Khánh (dữ liệu), Đặng Thanh Huyền (kết quả mô hình). Mọi cột mới phải được mô tả trước khi commit, nếu không `python run.py check` sẽ báo lỗi.

## Thực thi

**Trình tự chạy** (lệnh và notebook theo thứ tự)

```bash
python run.py setup                       # tạo .venv và cài phiên bản khoá
python run.py data                        # kiểm tra ba tệp trong data/processed
python run.py analysis                    # chạy 01_cleaning → 02_eda → 03_inference
python run.py check M4                    # tám mục kiểm tra của mốc M4
```

Chuỗi phân tích gốc nằm ở `src/Code_tuan_6…12` của repo, chạy theo thứ tự tuần:

| Bước | Tệp | Đầu vào | Đầu ra |
|---|---|---|---|
| Ghép và làm sạch | `src/Code_tuan_6/Code_tuan_3.py` | Ba tệp XPT của CDC trong `data/raw/` | Bảng phân tích 4.582 ca |
| Khóa sổ và chia tập | `src/Code_tuan_7/Code_tuan_4.py` | Bảng phân tích | `train_*.csv`, `test_*.csv`, Table 1 |
| Cân bằng dữ liệu | `src/Code_tuan_8/Code_tuan_8.py` | Tập huấn luyện | Hai tập cân bằng 6.280 ca, trọng số lớp |
| Ước lượng bốn nhánh | `src/Code_tuan_9/Code_tuan_9.py` | Ba tệp huấn luyện | Hệ số, OR, KTC, chẩn đoán |
| Đánh giá độc lập | `src/Code_tuan_10/Code_tuan_10.py` | Tập kiểm tra 856 ca | AUROC, DeLong, hiệu chuẩn, DCA |
| Tái lấy mẫu | `src/Code_tuan_11/Code_tuan_11.py` | Dự đoán 856 ca | 1.200 vòng, 17 hiệu số cặp |
| Tổng hợp và hình | `src/Code_tuan_12/Code_tuan_12.py` | Kết quả tuần 9–11 | Tám hình, hai bảng, sổ JSON |

**Hạt giống ngẫu nhiên** (mặc định 42)

Toàn bộ đồ án dùng một hạt giống duy nhất `20261016` cho: chia tập 80/20, SMOTE (k = 5), kiểm chứng chéo 5 khối và 1.200 vòng tái lấy mẫu. Hạt giống được ghi trong mỗi tệp JSON kết quả và trong tiêu đề hàm sinh dữ liệu, không phải giá trị mặc định của thư viện.

**Kết quả chạy lại trên máy sạch** (ai chạy, ngày, kết quả, khác biệt)

Ngày 03/12/2026, toàn bộ chuỗi tuần 9–12 được chạy lại từ đầu trên máy của nhóm (Windows 11, Python 3.12, không dùng môi trường ảo của lần chạy trước):

- Mã băm SHA-256 của tập kiểm tra trùng khớp: `709d5f9a…75526`.
- SMOTE tái lập 2.840 trên 2.854 điểm của M2A trong sai số 1e-4. Mười ba điểm còn lại lệch do hoà khoảng cách trong KD-tree (cùng khoảng cách tới nhiều láng giềng) — đã ghi nhận, không ép buộc khớp.
- AUROC, Brier, lợi ích ròng và 17 hiệu số cặp trùng tới chữ số thứ tư so với lần chạy đầu.

**Chưa làm:** chưa có lần chạy độc lập trên máy thứ hai của người khác. Đây là việc còn lại trước khi công bố kết quả ra ngoài nhóm.

## Tiêu chí đạt

- Có lệnh chạy lại từ đầu đến cuối và tệp khoá phiên bản.
- Có ít nhất một lần chạy lại trên máy sạch với khác biệt được ghi rõ.

## Lỗi thường gặp

- Dựa vào thư viện không khoá phiên bản.
- Đổi hạt giống giữa các bước rồi không giải thích.
