# 06. Đánh giá kết quả và mô hình

| Mục đích | Báo cáo hiệu năng kèm bất định và hệ quả của sai lầm |
|---|---|
| Chuẩn đầu ra | CLO4 |
| Hạn | Nháp ở M3; hoàn thiện ở M4 |

Mọi con số dưới đây tính trên 856 ca kiểm tra độc lập (71 ca bệnh), chỉ mở một lần sau khi bốn nhánh đã ước lượng xong.

## Hiệu năng

**Chỉ số phù hợp** (ví dụ độ chệch và giới hạn đồng thuận; Se, Sp, PPV, NPV, AUC; RMSE, R²; tỷ số nguy cơ)

| Nhánh | Ngưỡng | AUROC (KTC 95%) | AUPRC | Độ nhạy | Độ đặc hiệu | BA | Brier thô |
|---|---|---|---|---|---|---|---|
| M1 (đối chứng) | 0,0835 | 0,8449 (0,8060–0,8837) | 0,2775 | 87,32% | 71,08% | 79,20% | 0,0659 |
| M2A (SMOTE liên tục) | 0,50 | 0,8451 (0,8064–0,8839) | 0,2773 | 87,32% | 71,97% | 79,65% | 0,1736 |
| M2B (SMOTE theo giới) | 0,50 | 0,8449 (0,8062–0,8837) | 0,2770 | 87,32% | 71,85% | 79,59% | 0,1736 |
| M3 (trọng số lớp) | 0,50 | 0,8449 (0,8062–0,8837) | 0,2775 | 87,32% | 71,34% | 79,33% | 0,1757 |

Cột ngưỡng ghi **điểm vận hành tương ứng** của từng nhánh: M1 dùng ngưỡng Bayes bằng tỷ lệ bệnh tiên nghiệm, ba nhánh cân bằng dùng ngưỡng 0,50 vì xác suất của chúng đã được đẩy về phía lớp bệnh.

Điểm tham chiếu: mô hình rỗng (luôn dự báo tỷ lệ bệnh) có Brier 0,0761; sàng lọc ngẫu nhiên có AUPRC bằng tỷ lệ bệnh 0,0829.

**Bất định** (khoảng tin cậy 95% cho mỗi chỉ số, cách tính)

- AUROC: phương pháp DeLong, dùng cấu trúc hiệp phương sai của 856 ca. Sai số chuẩn của AUROC khoảng 0,0198, do đó khoảng tin cậy rộng 0,078.
- Hiệu số giữa hai nhánh trên cùng 856 ca: DeLong cho cặp mô hình lồng nhau, p lần lượt 0,6200 (M2A−M1), 0,9078 (M2B−M1) và 0,8168 (M3−M1).
- Các hiệu số về Brier, độ chính xác cân bằng và lợi ích ròng: 1.200 vòng tái lấy mẫu phân tầng giữ đúng 71 ca bệnh mỗi vòng, khoảng tin cậy percentile 2,5%–97,5%, p hiệu chỉnh Holm.

**Chẩn đoán giả định** (đồ thị, kiểm tra và kết luận)

| Chẩn đoán | Kết quả | Kết luận |
|---|---|---|
| Box–Tidwell cho tuyến tính logit | p = 0,2493 | Không cần biến đổi tuổi hay BMI |
| VIF | 1,0089 / 1,0067 / 1,0156 | Không đa cộng tuyến |
| Tương tác Tuổi × Nam | p = 0,6977 | Không giữ tương tác |
| EPV | 95,33 | Không có nguy cơ quá khớp do thiếu biến cố |
| Kiểm chứng chéo 5 khối trên tập huấn luyện | AUROC OOF 0,8317, thấp hơn 0,0132 so với AUROC trên tập kiểm tra | Chênh lệch nhỏ, không có dấu hiệu quá khớp |

## Rủi ro

**Hiệu chuẩn** (với mô hình dự báo xác suất; nếu không có, ghi Không áp dụng và lý do)

| Nhánh | Xác suất trung bình | Điểm Brier | Hệ số chặn hiệu chuẩn | Độ dốc | p (Hosmer–Lemeshow) |
|---|---|---|---|---|---|
| M1 | 0,0861 | 0,0659 | +0,008 | 1,034 | 0,9130 |
| M2A thô | 0,3519 | 0,1736 | −2,425 | 1,021 | 0,0000 |
| M2A sau trừ độ dịch 2,3960 | 0,0839 | 0,0658 | +0,020 | 1,021 | 0,8236 |
| M3 thô | 0,3591 | 0,1757 | −2,457 | 1,070 | 0,0000 |
| M3 sau trừ độ dịch | 0,0838 | 0,0658 | +0,107 | 1,070 | 0,8060 |

Độ dốc hiệu chuẩn gần 1 ở mọi nhánh nghĩa là **thứ tự** rủi ro vẫn đúng; chỉ **mức** xác suất bị dịch. Đây là dấu hiệu đặc trưng của cân bằng lớp: phép biến đổi làm thay đổi tỷ lệ tiên nghiệm mà mô hình ngầm giả định.

**Hệ quả của sai lầm** (âm tính giả, dương tính giả hoặc sai số đo trong bối cảnh lâm sàng)

Tại ngưỡng Bayes 0,0835, M1 bỏ sót 9 trên 71 ca bệnh và đánh dấu nhầm 227 trên 785 ca không bệnh. Nếu dùng xác suất thô của M2A ở cùng ngưỡng, mô hình đánh dấu gần như toàn bộ mẫu là nguy cơ cao, lợi ích ròng trở nên âm từ ngưỡng 0,12 — tức là can thiệp gây hại nhiều hơn không can thiệp. Sai lầm tốn kém hơn ở đây là **dương tính giả hàng loạt** do xác suất bị thổi phồng, chứ không phải bỏ sót.

**Giới hạn** (phạm vi không được suy rộng)

- Chỉ ba biến dự báo; không có phơi nhiễm tiếng ồn, hút thuốc, đái tháo đường hay tiền sử gia đình.
- Chỉ một lát cắt NHANES 2015–2016, người 20–69 tuổi Hoa Kỳ; không suy rộng cho trẻ em, người từ 70 tuổi trở lên hay dân số Việt Nam.
- Ở nhóm 60–69 tuổi AUROC chỉ còn 0,5879 với độ đặc hiệu 0,00%, vì 24,86% nhóm đã vượt ngưỡng bệnh — mô hình không dùng được để phân tầng trong nhóm này.
- Mẫu nhân tạo của M2A/M2B không phải cá thể độc lập; mọi suy luận về hai nhánh này phải dùng sai số chuẩn theo cụm.

## Tiêu chí đạt

- Mỗi chỉ số có khoảng tin cậy và cách tính.
- Có phần hiệu chuẩn và hệ quả của sai lầm, không chỉ AUROC.

## Lỗi thường gặp

- Chỉ báo cáo AUROC rồi kết luận mô hình "tốt".
- So sánh hai mô hình ở hai ngưỡng khác nhau.
