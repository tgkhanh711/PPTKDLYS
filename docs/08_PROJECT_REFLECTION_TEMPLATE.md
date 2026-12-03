# 08. Tổng kết và bài học

| Mục đích | Rút ra bài học có thể dùng cho dự án sau |
|---|---|
| Chuẩn đầu ra | CLO5 |
| Hạn | M4 (tuần 12) |

## Phản tư

**Khó khăn và cách vượt qua** (ví dụ cụ thể)

1. **Mã 666 và 888 của máy đo thính lực.** Tuần 5 nhóm tính PTA4 trực tiếp từ cột ngưỡng nghe và nhận được giá trị trung bình vô lý (gần 400 dB HL). Nguyên nhân: 666 nghĩa là vượt ngưỡng máy đo, 888 là không thể đo, nhưng cả hai đều là số nên không bị pandas coi là thiếu. Cách sửa: đọc mã hoá trong tài liệu AUX_I, thay cả hai bằng giá trị thiếu trước khi tính, rồi loại toàn bộ ca thiếu bất kỳ tần số nào. Bài học: **luôn đọc từ điển mã trước khi tính**.

2. **Lỗi DeLong làm sai toàn bộ kết luận tuần 10.** Cài đặt công thức phương sai DeLong bị chia cho (m − 1) hai lần, khiến sai số chuẩn của hiệu số AUROC chỉ còn 0,000256 và mọi so sánh đều "có ý nghĩa". Phát hiện khi thấy SE nhỏ hơn SE của chính AUROC hàng chục lần — một dấu hiệu vô lý về mặt toán học. Cách sửa: viết lại theo đúng dạng trả về các tích chéo thô (tx − AUC, AUC − ty) rồi lấy trung bình. Bài học: **kiểm tra bậc độ lớn trước khi tin p-value**.

3. **SMOTE không tái lập tuyệt đối.** Chạy lại quy trình sinh mẫu cho 2.840/2.854 điểm khớp trong sai số 1e-4; 13 điểm còn lại khác vì có nhiều láng giềng cùng khoảng cách trong KD-tree. Nhóm quyết định ghi nhận thay vì ép khớp bằng cách đổi tham số. Bài học: **tính tái lập của thuật toán có yếu tố ngẫu nhiên cần được mô tả bằng dung sai, không bằng dấu bằng**.

4. **Số liệu trên slide cũ không khớp nhau.** Báo cáo tuần 11 ghi "mười hai phép so sánh" ở một slide và 17 ở slide khác; phần đánh số trang bị nhảy. Khi dựng lại bằng mã, nhóm phát hiện ba mâu thuẫn và sửa bằng cách đọc trực tiếp từ tệp JSON thay vì chép tay. Bài học: **báo cáo nên được sinh từ kết quả, không phải từ trí nhớ**.

**Quyết định sẽ làm khác** (và lý do)

- **Chốt SAP trước khi mở tập kiểm tra, sớm hơn một tuần.** Nhóm đã thêm ba phép so sánh ở tuần 11 sau khi đã nhìn thấy AUROC. Dù các phép này hợp lý và có hiệu chỉnh Holm, về nguyên tắc chúng làm tăng nguy cơ so sánh tuỳ ý.
- **Chọn trước một ngưỡng vận hành duy nhất cho mọi nhánh** thay vì vừa so ở 0,50 vừa so ở ngưỡng Bayes. Việc so sánh tại 0,50 với M1 tạo ra hiệu số +0,298 trông rất ấn tượng nhưng hoàn toàn là artefact của ngưỡng.
- **Ghi nhật ký quyết định ngay trong tuần** thay vì dựng lại khi kết thúc dự án. Hai tuần đầu nhóm mất thời gian truy lại vì sao loại đúng 300 ca đó.
- **Không dùng bảng tính để tính toán trung gian.** Tệp Excel của tuần 4 có ba công thức bị kéo sai vùng, chỉ phát hiện khi đối chiếu với mã Python.

**Hướng phát triển** (dữ liệu, phân tích, ứng dụng)

1. **Dữ liệu:** gộp thêm các chu kỳ NHANES 2011–2012, 2017–2018 để tăng số ca bệnh và kiểm tra tính ổn định theo thời gian; bổ sung phơi nhiễm tiếng ồn nghề nghiệp, hút thuốc và đái tháo đường.
2. **Phân tích:** kiểm chứng ngoài trên một bộ dữ liệu thính lực khác; mô hình hoá cả kết cục thứ tự (PTA4 chia mức độ nhẹ, vừa, nặng) thay vì nhị phân hoá tại 25 dB HL; dùng lợi ích ròng có trọng số chi phí thực tế của Việt Nam.
3. **Ứng dụng:** nếu phát triển thành công cụ, phải hiệu chỉnh lại trên dân số đích, đặt ngưỡng theo chi phí địa phương và luôn đặt sau đo thính lực chứ không thay thế đo thính lực.

## Tiêu chí đạt

- Nêu được ít nhất một khó khăn cụ thể kèm cách vượt qua.
- Nêu được quyết định sẽ làm khác và hướng phát triển.

## Lỗi thường gặp

- Viết chung chung ("nhóm học được nhiều điều").
- Liệt kê khó khăn mà không nói đã xử lý thế nào.
