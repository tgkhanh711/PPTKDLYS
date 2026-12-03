# 05. Kế hoạch phân tích thống kê (SAP)

| Mục đích | Chốt trước cách phân tích để không tự do chọn sau khi thấy dữ liệu |
|---|---|
| Chuẩn đầu ra | CLO3 |
| Hạn | M2 (tuần 8); cập nhật ở M3 nếu có thay đổi |

## Biến và phương pháp

**Biến kết cục** (tên cột, kiểu, đơn vị)

`Y` — nhị phân, 1 nếu PTA4 của tai tốt hơn từ 25 dB HL trở lên. PTA4 là trung bình số học của ngưỡng nghe tại 500, 1000, 2000 và 4000 Hz, tính riêng cho từng tai rồi chọn tai có PTA4 nhỏ hơn. Đơn vị dB HL; ngưỡng 25 dB HL theo định nghĩa của bài 10 và 11 trong ma trận y văn.

**Biến giải thích và gây nhiễu** (lý do chọn)

Ba biến, tất cả đo trước khi biết kết cục:

| Biến | Kiểu | Lý do chọn |
|---|---|---|
| `RIDAGEYR` (tuổi) | liên tục, năm | Yếu tố dự báo mạnh nhất và ổn định nhất trong toàn bộ y văn (bài 01, 04, 11) |
| `Male` (giới tính) | nhị phân | Khác biệt giới đã được báo cáo ở bài 01 và 11 |
| `BMXBMI` (BMI) | liên tục, kg/m² | Đại diện cho tình trạng chuyển hoá, có sẵn ở mọi ca, không cần xét nghiệm |

Cố ý không đưa phơi nhiễm tiếng ồn, hút thuốc hay bệnh đồng mắc vào mô hình: mục tiêu là mô hình tối giản dùng được ở tuyến cơ sở, và ba biến này đã tiêu tốn gần hết ngân sách biến theo quy tắc 10 biến cố mỗi biến.

**Phương pháp chính** (kiểm định hoặc mô hình, cỡ hiệu ứng, khoảng tin cậy)

Hồi quy logistic nhị phân, ước lượng hợp lý cực đại có điều chuẩn bậc hai (C = 1,0) để ổn định khi tách biệt, bộ giải L-BFGS. Bốn nhánh:

| Nhánh | Dữ liệu huấn luyện | Vai trò |
|---|---|---|
| M1 | 3.426 ca gốc | Đối chứng |
| M2A | 6.280 ca, SMOTE liên tục k = 5 | Can thiệp cấp dữ liệu |
| M2B | 6.280 ca, SMOTE bảo toàn giới tính | Sửa lỗi giới tính lai của M2A |
| M3 | 3.426 ca, trọng số lớp 0,5455 và 5,9895 | Can thiệp cấp hàm mục tiêu |

Cỡ hiệu ứng báo cáo dưới dạng tỷ số chênh kèm khoảng tin cậy 95% (sai số chuẩn vững HC0 cho M1 và M3; sai số chuẩn theo cụm ca gốc cho M2A và M2B vì các điểm nội suy không độc lập).

**Giả định và cách kiểm tra** (độc lập, phân phối, phương sai, tỷ lệ nguy cơ)

| Giả định | Cách kiểm tra | Kết quả thực tế |
|---|---|---|
| Tuyến tính của logit theo biến liên tục | Box–Tidwell | χ² = 2,7783; p = 0,2493 → không vi phạm |
| Không đa cộng tuyến | VIF | Lớn nhất 1,0156 (BMI) → an toàn |
| Không có tương tác bắt buộc phải giữ | Kiểm định tương tác Tuổi × Nam | β = 0,0790; SE = 0,2027; p = 0,6977 → bỏ |
| Đủ biến cố mỗi biến | EPV = số ca bệnh / số biến | 286 / 3 = 95,33 → rất thoải mái |
| Các quan sát độc lập | Thiết kế và kiểm chứng theo cụm PSU | Vi phạm nhẹ trong M2A/M2B → xử lý bằng sai số chuẩn theo cụm |

## Cỡ mẫu và dự phòng

**Cỡ mẫu và lực kiểm định** (alpha, lực, cỡ hiệu ứng và nguồn; hoặc độ rộng khoảng tin cậy mục tiêu)

Đây là nghiên cứu mô hình dự báo nên cỡ mẫu được đánh giá bằng độ chính xác của ước lượng chứ không bằng lực kiểm định của một phép kiểm định đơn lẻ. Với 856 ca kiểm tra và 71 ca bệnh, khoảng tin cậy 95% của AUROC rộng 0,078 (từ 0,8060 đến 0,8837). Độ rộng này đủ để phát hiện chênh lệch AUROC từ 0,05 trở lên, nhưng không đủ để loại trừ chênh lệch nhỏ hơn 0,01 — đây chính là lý do nhóm bổ sung 1.200 vòng tái lấy mẫu thay vì chỉ dựa vào một lần chia tập.

**Phân tích thay thế và độ nhạy** (phương án khi vi phạm giả định)

Bốn nhánh độ nhạy đã tiền định: (1) chỉ dùng ca không khuyết BMI (852 ca kiểm tra); (2) đổi ngưỡng bệnh sang 20 dB HL và 30 dB HL; (3) điền khuyết bằng trung bình thay trung vị; (4) ước lượng có trọng số khảo sát WTMEC2YR với sai số chuẩn theo cụm PSU. Kết luận chỉ được coi là bền nếu cả bốn nhánh giữ nguyên chiều của hiệu số.

**Đa so sánh** (cách kiểm soát)

Mười bảy phép so sánh cặp được khai báo trước khi mở tập kiểm tra: 3 ΔAUROC, 3 ΔAUPRC, 5 Δđộ chính xác cân bằng tại điểm vận hành tương ứng, 3 ΔBrier thô, 3 Δlợi ích ròng tại ngưỡng 0,15. Hiệu chỉnh Holm trong từng họ và trên toàn bộ 17 phép. So sánh "bù nhìn" M2A@0,50 với M1@0,50 được báo cáo riêng như một bảng cảnh báo, không tính vào 17 phép.

## Thay đổi so với kế hoạch

**Thay đổi và lý do** (ngày, nội dung, lý do; không sửa đè kế hoạch cũ)

| Ngày | Thay đổi | Lý do |
|---|---|---|
| 20/10/2026 | Thêm M2B (SMOTE bảo toàn giới tính) | M2A sinh ra 36 ca có giới tính lai; cần nhánh sửa lỗi này để tách tác động của cân bằng khỏi tác động của lỗi sinh mẫu |
| 27/10/2026 | Thêm 5 phép Δđộ chính xác cân bằng tại điểm tương ứng | Phát hiện so sánh tại ngưỡng 0,50 bị thổi phồng vì M1@0,50 có độ nhạy 0,00% |
| 03/11/2026 | Thêm nhánh trọng số khảo sát | Phản biện nội bộ chỉ ra mẫu không đại diện dân số; nhánh này chỉ bổ sung, không thay phân tích chính |

Không có thay đổi nào liên quan đến biến kết cục, ba biến dự báo hay cách chia tập.

## Tiêu chí đạt

- Ngưỡng, phép so sánh và cách hiệu chỉnh được chốt trước khi xem kết quả.
- Mọi thay đổi so với kế hoạch có ngày và lý do.

## Lỗi thường gặp

- Đổi ngưỡng sau khi thấy kết quả.
- Báo cáo nhiều phép so sánh mà không hiệu chỉnh.
