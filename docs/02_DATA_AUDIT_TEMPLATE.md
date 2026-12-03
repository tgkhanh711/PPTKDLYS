# 02. Kiểm toán dữ liệu

| Mục đích | Biết dữ liệu có dùng được không, trước khi phân tích |
|---|---|
| Chuẩn đầu ra | CLO2 |
| Hạn | M2 (tuần 8); cập nhật nhật ký làm sạch ở M3 |

## Danh mục và nguồn gốc

**Danh mục dữ liệu** (tệp, định dạng, dung lượng, số bản ghi, số biến)

| Tệp gốc | Nội dung | Định dạng | Bản ghi | Biến |
|---|---|---|---|---|
| DEMO_I.XPT | Nhân khẩu, tuổi, giới, trọng số khảo sát | SAS XPORT | 9.971 | 22 |
| BMX_I.XPT | Nhân trắc, chiều cao, cân nặng, BMI | SAS XPORT | 9.544 | 21 |
| AUX_I.XPT | Đo thính lực 8 tần số hai tai | SAS XPORT | 4.582 | 27 |
| ALQ_I.XPT | Tiền sử sử dụng rượu | SAS XPORT | 5.736 | 7 |

Dữ liệu sau xử lý nằm ở `data/processed/`: `nhanes_cohort.csv` (4.282 bản ghi, 7 biến), `model_metrics.csv` (4 bản ghi, 7 biến) và `pairwise_contrasts.csv` (17 bản ghi, 7 biến). Từ điển đầy đủ ở `data/data_dictionary.csv`.

**Nguồn gốc** (nơi thu thập, thời gian, cách lấy)

Cục Quản lý Thực phẩm và Dược phẩm Hoa Kỳ, Trung tâm Thống kê Y tế Quốc gia (CDC/NCHS) thực hiện chu kỳ NHANES 2015–2016; dữ liệu công bố công khai tại wwwn.cdc.gov/Nchs/Nhanes, tải trực tiếp dạng tệp XPORT, không cần đăng ký. Thời gian thu thập thực địa: 2015–2016. Nhóm tải lại toàn bộ tệp gốc trong tuần 4 và lưu bản sao ngoài repo.

**Giấy phép và quyền phân phối lại** (giấy phép, DUA; khai cả trong data/manifest.yml)

Dữ liệu liên bang Hoa Kỳ, thuộc phạm vi công cộng, không có thoả thuận sử dụng dữ liệu (DUA), không hạn chế tái phân phối. Nhóm khai `redistributable: true` cho cả ba tệp đã xử lý trong `data/manifest.yml`.

**Tình trạng ẩn danh** (đã loại định danh nào, ai xác nhận)

NHANES đã loại bỏ họ tên, địa chỉ, ngày sinh chính xác và các định danh trực tiếp trước khi công bố; chỉ còn mã `SEQN` (5 chữ số) do CDC gán. Nhóm không bổ sung bất kỳ biến nhận diện nào, không ghép với nguồn ngoài. Cả hai thành viên đã rà lại tệp trước khi đưa vào repo.

## FAIR

**Findable** (định danh, DOI, mô tả)

Bộ dữ liệu có trang chủ cố định theo chu kỳ khảo sát và tài liệu mã hoá chính thức; mỗi tệp có tên chuẩn (DEMO_I, BMX_I, AUX_I). Bản sao của nhóm được mô tả trong `data/manifest.yml` kèm số bản ghi và số biến.

**Accessible** (cách truy cập, điều kiện)

Truy cập mở, không cần tài khoản, giao thức HTTPS công khai. Không có dữ liệu hạn chế truy cập trong đồ án.

**Interoperable** (định dạng mở, đơn vị, từ điển biến)

Tệp gốc là SAS XPORT, đọc được bằng thư viện mã nguồn mở; nhóm chuyển sang CSV UTF-8. Đơn vị được ghi rõ: tuổi tính bằng năm, BMI bằng kg/m², ngưỡng nghe bằng dB HL. Mã đặc biệt của thiết bị (666, 888) được ghi thành giá trị thiếu có nhãn thay vì số.

**Reusable** (siêu dữ liệu, điều kiện tái sử dụng)

Có từ điển biến, kế hoạch phân tích (SAP) và mã nguồn tái lập. Điều kiện tái sử dụng: ghi nguồn CDC/NCHS và trích dẫn đồ án.

## Chất lượng

**Dữ liệu thiếu** (tỷ lệ theo biến, cơ chế MCAR, MAR, MNAR và căn cứ)

Sau khi loại 300 ca không đo đủ 8 ngưỡng, mẫu sạch còn 4.282 ca. Chỉ `BMXBMI` còn khuyết: 23 ca (0,54%), trong đó 19 ca ở tập huấn luyện và 4 ca ở tập kiểm tra. Cơ chế được xem là MAR: khả năng thiếu BMI gắn với nhóm tuổi và việc không hoàn thành phần nhân trắc, không gắn với giá trị BMI thật. Nhóm điền bằng trung vị tập huấn luyện 28,70 và kiểm tra lại bằng phương án điền trung bình 29,87 — AUROC đổi từ 0,8449 xuống 0,8448, không đáng kể.

**Ngoại lai và lỗi thiết bị** (cách phát hiện và quyết định xử lý)

Máy đo ghi mã 666 khi tín hiệu vượt ngưỡng và 888 khi không thể đo. Nhóm không coi đây là số mà coi là thiếu, rồi loại cả ca nếu thiếu bất kỳ tần số nào trong 8 tần số, vì PTA4 cần đủ bốn tần số mỗi tai. Ngoại lai số thực được phát hiện bằng ngưỡng vật lý (tuổi 20–69, BMI 12–70, PTA4 từ −10 đến 120 dB HL); không có ca nào vượt ngưỡng sau khi lọc.

**Nhật ký làm sạch** (mỗi quy tắc, số bản ghi bị ảnh hưởng)

| Quy tắc | Số ca bị ảnh hưởng |
|---|---|
| Ghép DEMO_I với BMX_I theo SEQN | 9.544 ca còn lại |
| Ghép với AUX_I (chỉ 20–69 tuổi được đo) | 4.582 ca |
| Loại ca thiếu toàn bộ 8 tần số | 247 |
| Loại ca không thể đo cả hai tai (mã 888) | 20 |
| Loại ca thiếu một phần tần số | 20 |
| Loại ca hỗn hợp NaN, 888 và 666 | 6 |
| Loại ca chỉ có mã 888 ở một phần tần số | 4 |
| Loại ca chỉ có mã 666 vượt ngưỡng máy đo | 3 |
| **Tổng loại** | **300** |
| Mẫu sạch khóa sổ | **4.282** |

## Tiêu chí đạt

- Nêu được nguồn, giấy phép, quyền phân phối lại và tình trạng ẩn danh.
- Mỗi quy tắc làm sạch có số bản ghi bị ảnh hưởng.

## Lỗi thường gặp

- Coi mã 666/888 là giá trị số hợp lệ.
- Không ghi lại số ca bị loại ở từng bước.
