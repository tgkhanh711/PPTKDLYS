# 01. Câu hỏi lâm sàng

| Mục đích | Chuyển vấn đề y sinh thành câu hỏi trả lời được |
|---|---|
| Chuẩn đầu ra | CLO1 |
| Hạn | Ý tưởng M1 (tuần 4); hoàn thiện M2 (tuần 8) |

## Bối cảnh

**Bối cảnh** (thực trạng y tế hoặc kỹ thuật và khoảng trống tri thức)

Suy giảm thính lực là một trong những gánh nặng sức khoẻ cộng đồng lớn nhất ở người trưởng thành: khoảng 14% người 20 tuổi trở lên ở Hoa Kỳ có ngưỡng nghe trung bình bốn tần số vượt 25 dB HL ở tai tốt hơn, và tỷ lệ này tăng gần như tuyến tính theo tuổi. Hệ quả không chỉ là khó nghe mà còn là suy giảm nhận thức, cô lập xã hội, giảm năng suất lao động và tăng nguy cơ té ngã. Vì vậy nhu cầu sàng lọc sớm bằng công cụ rẻ tiền, chỉ dựa trên thông tin nhân trắc và nhân khẩu, là có thật.

Về mặt kỹ thuật, đây là bài toán phân loại nhị phân mất cân bằng: chỉ khoảng 8,35% mẫu là ca bệnh. Trong thực hành học máy y sinh, phản xạ phổ biến là "cân bằng lại dữ liệu" (SMOTE, oversampling, class weights) để mô hình "học tốt hơn". Tuy nhiên y văn phương pháp luận gần đây chỉ ra rằng các phép biến đổi này làm lệch xác suất dự báo và có thể gây hại khi ra quyết định (van den Goorbergh, 2022). Khoảng trống là: rất ít nghiên cứu ứng dụng định lượng đồng thời cả ba mặt — năng lực phân biệt, hiệu chuẩn xác suất và lợi ích ròng lâm sàng — trên cùng một bộ dữ liệu thính lực thật.

**Các bên liên quan** (ai hưởng lợi hoặc chịu tác động)

- Người nghe kém chưa được chẩn đoán: hưởng lợi nếu công cụ sàng lọc rẻ tiền hoạt động đúng.
- Cán bộ y tế cơ sở và kỹ thuật viên thính học: người dùng tiềm năng của một mô hình nguy cơ đơn giản.
- Nhóm nghiên cứu và sinh viên học phần: cần một ví dụ chuẩn mực về cách đánh giá mô hình dự báo.
- Cộng đồng phương pháp luận: cần thêm bằng chứng thực nghiệm về tác hại của cân bằng lớp.

## Câu hỏi

**Quần thể** (đối tượng và tiêu chí chọn, loại)

Người trưởng thành 20–69 tuổi tham gia NHANES 2015–2016, hoàn thành đo thính lực tại Trung tâm khám lưu động và có đủ 8 ngưỡng nghe ở cả hai tai (n = 4.282). Loại trừ người dưới 20 hoặc từ 70 tuổi trở lên (AUX_I không đo), người thiếu dữ liệu nhân trắc, và 300 ca có mã 666 (vượt ngưỡng máy đo) hoặc 888 (không thể đo) ở bất kỳ tần số nào.

**Can thiệp hoặc phơi nhiễm** (PICO hoặc PECO; phép đo mới nếu là nghiên cứu đo lường)

Kỹ thuật cân bằng lớp áp dụng **chỉ trên tập huấn luyện**, gồm hai họ: (1) sinh mẫu tổng hợp SMOTE với k = 5 láng giềng, bản liên tục (M2A) và bản bảo toàn giới tính (M2B); (2) gán trọng số lớp nghịch đảo tần suất (M3). Cả ba đều dùng cùng ba biến dự báo: tuổi, giới tính, BMI.

**So sánh** (nhóm hoặc phương pháp tham chiếu)

Hồi quy logistic trên dữ liệu gốc không cân bằng, huấn luyện trên 3.426 ca, với ngưỡng quyết định Bayes bằng tỷ lệ bệnh tiên nghiệm 0,0835 (M1).

**Kết cục** (biến đo, đơn vị, thời điểm)

Kết cục chính: suy giảm thính lực nhị phân, định nghĩa là PTA4 của tai tốt hơn từ 25 dB HL trở lên (trung bình ngưỡng nghe ở 500, 1000, 2000 và 4000 Hz). Kết cục phụ: AUROC, AUPRC, độ chính xác cân bằng tại điểm vận hành tương ứng, điểm Brier, và lợi ích ròng ở sáu ngưỡng 0,05–0,30. Thời điểm đo: một lần, cắt ngang.

**Câu hỏi nghiên cứu** (một câu hỏi chính)

Ở người 20–69 tuổi trong NHANES 2015–2016, việc cân bằng lớp trước khi ước lượng hồi quy logistic có cải thiện năng lực phân biệt, độ chính xác hiệu chuẩn hoặc lợi ích ròng lâm sàng so với mô hình ước lượng trên dữ liệu gốc hay không?

## Giả thuyết và tác động

**Giả thuyết H0 và Ha** (nếu câu hỏi là ước lượng, nêu đại lượng cần ước lượng và ngưỡng chấp nhận)

Với mỗi nhánh cân bằng so với M1, đại lượng cần ước lượng là hiệu số AUROC (ΔAUROC) và hiệu số Brier (ΔBrier) trên cùng 856 ca kiểm tra.

- H0: ΔAUROC = 0 và ΔBrier = 0 (cân bằng lớp không thay đổi năng lực phân biệt và độ chính xác xác suất).
- Ha: ít nhất một trong hai hiệu số khác 0.
- Ngưỡng chấp nhận: khoảng tin cậy 95% của hiệu số không chứa 0 sau hiệu chỉnh Holm; mức ý nghĩa toàn cục 0,05; 17 phép so sánh đã tiền định trong SAP.

**Tác động kỳ vọng** (kết quả giúp cải thiện điều gì, trong giới hạn nào)

Kết quả giúp nhóm thực hành và người làm mô hình quyết định có nên cân bằng lớp cho bài toán sàng lọc thính lực hay không, và nếu có thì phải hiệu chỉnh lại xác suất trước khi dùng cho quyết định. Đóng góp bị giới hạn ở ba biến dự báo và một lát cắt dữ liệu; đây là nghiên cứu phương pháp, không phải một công cụ sàng lọc đã được thẩm định.

## Tiêu chí đạt

- Câu hỏi có đủ quần thể, phép đo, so sánh, kết cục.
- Giả thuyết hoặc đại lượng ước lượng kiểm tra được.

## Lỗi thường gặp

- Câu hỏi quá rộng.
- Dùng ngôn ngữ nhân quả cho thiết kế quan sát.
