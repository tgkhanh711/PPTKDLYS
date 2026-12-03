# Ảnh hưởng của kỹ thuật cân bằng dữ liệu đến mô hình hồi quy logistic trong dự đoán suy giảm thính lực

Đồ án học phần **Thống kê Y sinh và Khoa học Dữ liệu (ET3168)** — Nhóm 2, Trường Điện – Điện tử, Đại học Bách khoa Hà Nội.

> Việc theo từng mốc: [M1](docs/milestones/M1.md) · [M2](docs/milestones/M2.md) · [M3](docs/milestones/M3.md) · [M4](docs/milestones/M4.md) | [Lỗi thường gặp](docs/FAQ.md)

Kho mã ở chế độ công khai; giảng viên có quyền truy cập trực tiếp. Dữ liệu trong `data/processed/` là dữ liệu khảo sát công cộng đã ẩn danh, không chứa thông tin cá nhân.

## 1. Mục tiêu dự án

Câu hỏi chính: ở người 20–69 tuổi trong NHANES 2015–2016, việc **cân bằng lớp** trước khi ước lượng hồi quy logistic có cải thiện năng lực phân biệt, độ chính xác hiệu chuẩn hoặc lợi ích ròng lâm sàng so với mô hình ước lượng trên dữ liệu gốc hay không?

Bốn mục tiêu cụ thể:

1. Ước lượng bốn nhánh mô hình trên cùng ba biến dự báo (tuổi, giới tính, BMI): đối chứng gốc (M1), SMOTE liên tục (M2A), SMOTE bảo toàn giới tính (M2B) và trọng số lớp (M3).
2. So sánh 17 hiệu số cặp đã tiền định — phân biệt, độ chính xác cân bằng tại điểm vận hành tương ứng, Brier và lợi ích ròng — với khoảng tin cậy từ 1.200 vòng tái lấy mẫu và hiệu chỉnh Holm.
3. Tách phần "cải thiện thật" khỏi phần "chỉ là phép dịch ngưỡng" bằng cách so sánh tại điểm vận hành tương ứng thay vì tại ngưỡng 0,50.
4. Đóng gói toàn bộ quy trình thành repo tái lập được, kèm sổ tuyên bố và khai báo AI.

Kết luận ngắn: cân bằng lớp **không** cải thiện năng lực phân biệt, **làm hỏng** hiệu chuẩn xác suất nếu dùng trực tiếp, và **không còn khác biệt** sau khi trừ độ dịch tiên nghiệm.

## 2. Mô tả dữ liệu

Nguồn: CDC/NCHS, National Health and Nutrition Examination Survey 2015–2016 (công khai, thuộc phạm vi công cộng, được tái phân phối).

| Tệp CDC | Nội dung | Bản ghi |
|---|---|---|
| DEMO_I.XPT | Nhân khẩu, tuổi, giới, trọng số khảo sát | 9.971 |
| BMX_I.XPT | Nhân trắc, BMI | 9.544 |
| AUX_I.XPT | Đo thính lực 8 tần số hai tai (chỉ 20–69 tuổi) | 4.582 |

Sau khi loại 300 ca không đo đủ 8 ngưỡng nghe, mẫu sạch còn **4.282 ca**, chia 80/20 theo SEQN: tập huấn luyện 3.426 ca (286 bệnh, 8,35%) và tập kiểm tra 856 ca (71 bệnh, 8,29%).

Biến chính: `Y` (PTA4 tai tốt hơn từ 25 dB HL trở lên), `RIDAGEYR` (tuổi), `Male`, `BMXBMI`. Từ điển đầy đủ ở [`data/data_dictionary.csv`](data/data_dictionary.csv), khai báo nguồn ở [`data/manifest.yml`](data/manifest.yml).

Ba tệp trong repo:

- `data/processed/nhanes_cohort.csv` — 4.282 ca, 7 cột (dữ liệu phân tích).
- `data/processed/model_metrics.csv` — AUROC, AUPRC, Brier của bốn nhánh.
- `data/processed/pairwise_contrasts.csv` — 17 hiệu số cặp kèm khoảng tin cậy và p hiệu chỉnh Holm.

## 3. Quy trình làm việc

Dữ liệu thô → `notebooks/01_cleaning` → `02_eda` → `03_inference` → `reports/`.

Các bước riêng của nhóm, tương ứng với chuỗi phân tích gốc ở thư mục `src/`:

1. **Làm sạch (tuần 4–6).** Ghép ba tệp XPT theo SEQN, thay mã 666 (vượt ngưỡng máy đo) và 888 (không thể đo) bằng giá trị thiếu, loại ca thiếu bất kỳ tần số nào, tính PTA4 cho từng tai rồi chọn tai tốt hơn.
2. **Khóa sổ và chia tập (tuần 7).** Table 1, kiểm định hai mẫu, chẩn đoán VIF và Box–Tidwell, chia 80/20 theo SEQN với hạt giống 20261016.
3. **Cân bằng dữ liệu (tuần 8).** Điền BMI bằng trung vị 28,70 của tập huấn luyện; sinh 2.854 điểm SMOTE (k = 5) cho hai bản M2A/M2B; tính trọng số lớp 0,5455 và 5,9895 cho M3.
4. **Ước lượng (tuần 9).** Bốn phương trình logistic có điều chuẩn bậc hai, sai số chuẩn vững HC0 hoặc theo cụm ca gốc.
5. **Đánh giá (tuần 10).** Mở 856 ca một lần: AUROC kèm DeLong, AUPRC, sáu cấu hình quyết định, hiệu chuẩn, đường cong quyết định, phân nhóm.
6. **Tái lấy mẫu (tuần 11).** 1.200 vòng phân tầng giữ đúng 71 ca bệnh, 17 hiệu số cặp, hiệu chỉnh Holm, bốn nhánh độ nhạy.
7. **Tổng hợp (tuần 12).** Tám hình xuất bản, sơ đồ STROBE, sổ kết quả JSON/Excel.

Quy ước khoa học: 17 phép so sánh chốt trước khi mở tập kiểm tra; mọi so sánh giữa các nhánh thực hiện tại **điểm vận hành tương ứng**; so sánh tại ngưỡng 0,50 với M1 chỉ báo cáo như bảng cảnh báo.

## 4. Cài đặt và thực thi

Cần Python 3.12 trở lên và Git (hoặc dùng GitHub Codespaces). Chạy được trên Windows, macOS, Linux.

```bash
python run.py setup       # cài đặt, chạy một lần
python run.py data        # tải dữ liệu thô còn thiếu và kiểm tra data/processed
python run.py analysis    # chạy notebook theo thứ tự
python run.py check M4    # kiểm tra tám mục của mốc M4
python run.py report      # sinh báo cáo tiến độ
python run.py test        # chạy test của bộ công cụ
```

Kết quả mỗi mục kiểm tra là `ĐẠT`, `LỖI` hoặc `CHƯA KIỂM TRA`.

Dữ liệu thô không nằm trong Git: chạy `python data/scripts/01_tai_du_lieu_NHANES.py` để tải `DEMO_I`, `BMX_I`, `AUX_I` từ CDC vào `data/raw/` trước khi chạy lại chuỗi `src/Code_tuan_6` → `src/Code_tuan_12`.

Môi trường đã khoá phiên bản trong `requirements.txt`. Hạt giống ngẫu nhiên dùng chung: `20261016`. Kế hoạch tái lập chi tiết ở [`docs/04`](docs/04_REPRODUCIBILITY_PLAN_TEMPLATE.md).

## 5. Giới hạn của nghiên cứu

- **Cỡ mẫu và độ chính xác.** 856 ca kiểm tra với 71 ca bệnh cho khoảng tin cậy AUROC rộng 0,078; đủ để phát hiện chênh lệch từ 0,05 nhưng không đủ để loại trừ chênh lệch dưới 0,01.
- **Ba biến dự báo.** Thiếu phơi nhiễm tiếng ồn, hút thuốc, đái tháo đường và tiền sử gia đình; mô hình là công cụ minh hoạ phương pháp, không phải công cụ sàng lọc.
- **Một lát cắt dữ liệu.** NHANES 2015–2016, người 20–69 tuổi Hoa Kỳ; không suy rộng cho trẻ em, người từ 70 tuổi trở lên hay dân số Việt Nam.
- **Sai lệch theo phân nhóm.** Ở nhóm 60–69 tuổi AUROC chỉ còn 0,5879 và độ đặc hiệu 0,00%; ở nhóm 20–39 tuổi độ nhạy 0,00% vì chỉ có 3 ca bệnh.
- **Mẫu nhân tạo không độc lập.** 2.854 điểm SMOTE nằm trong bao lồi của 286 ca bệnh, nên sai số chuẩn của M2A/M2B phải đọc theo cụm.
- **Phân tích chính không trọng số.** Ước lượng mô tả mẫu phân tích; nhánh trọng số khảo sát chỉ bổ sung.
- **Một lần chia tập.** Kết quả phụ thuộc phân hoạch 80/20; kiểm chứng chéo 5 khối phần nào bù đắp nhưng không thay thế kiểm chứng ngoài.

---

## Lộ trình nộp

| Mốc | Tuần | Biểu mẫu và sản phẩm |
|---|---|---|
| M1 | 4 | `01` bản ý tưởng |
| M2 | 8 | `01`, `02`, `03`, `05`, kế hoạch `04`, sàng lọc đạo đức `07` phần A |
| M3 | 12 | Cập nhật `04`, `05`; nháp `06`; phát hành `v0.5.0` |
| M4 | 15 | `06`, `07` đầy đủ, `08`, khai báo AI, sổ tuyên bố; phát hành `v1.0.0` |

Xem [CONTRIBUTING.md](CONTRIBUTING.md), [rubric](docs/RUBRIC.md) và [checklist nộp bài](docs/SUBMISSION_CHECKLIST.md).

## Giấy phép

Mã nguồn: MIT (`LICENSE`). Biểu mẫu và tài liệu: CC BY 4.0 (`LICENSE-docs`). Chi tiết: [LICENSE_NOTES.md](LICENSE_NOTES.md).
