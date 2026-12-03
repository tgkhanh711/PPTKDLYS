# Khai báo sử dụng AI

Nhóm có sử dụng công cụ AI tạo sinh. Bảng dưới ghi từng mục đích, phần bị ảnh hưởng và cách kiểm chứng.

| Công cụ và phiên bản | Ngày | Mục đích | Phần bị ảnh hưởng | Cách kiểm chứng | Sai sót đã phát hiện |
|---|---|---|---|---|---|
| Trợ lý lập trình AI Codebuff (mô hình Claude) | 20–26/09/2026 | Trích văn bản từ 19 tệp PDF và tóm tắt cấu trúc từng bài (thiết kế, cỡ mẫu, phương pháp, hạn chế) | `docs/03_LITERATURE_REVIEW_TEMPLATE.md` | Nhóm đọc lại phần Kết quả và Hạn chế của từng PDF; tra độc lập 19 DOI trên Crossref và so khớp tiêu đề, tạp chí, năm | Bản tóm tắt đầu tiên gán sai thiết kế của bài 18 (gọi là cắt ngang trong khi là mô hình tiên lượng bệnh viện); đã sửa |
| Trợ lý lập trình AI Codebuff (mô hình Claude) | 01–14/10/2026 | Soạn mã Python cho bốn nhánh hồi quy logistic, DeLong, hiệu chuẩn và đường cong quyết định | `src/Code_tuan_9`, `src/Code_tuan_10` | Chạy lại toàn bộ trên máy nhóm; đối chiếu từng chỉ số với báo cáo tuần 9 và tuần 10 | Phát hiện lỗi chia (m − 1) hai lần trong phương sai DeLong, làm SE của hiệu số AUROC chỉ còn 0,000256; đã sửa và ghi lại trong `docs/08` |
| Trợ lý lập trình AI Codebuff (mô hình Claude) | 21–28/10/2026 | Soạn mã 1.200 vòng tái lấy mẫu phân tầng và hiệu chỉnh Holm cho 17 phép so sánh | `src/Code_tuan_11` | Chạy lại hai lần, so mã băm tập kiểm tra và các hiệu số tới chữ số thứ tư | Không phát hiện sai sót số học; phát hiện báo cáo tuần 11 ghi "mười hai phép so sánh" ở một slide trong khi thực tế là 17 |
| Trợ lý lập trình AI Codebuff (mô hình Claude) | 01–03/12/2026 | Dựng tám hình xuất bản và soạn bản nháp báo cáo tổng kết tuần 12 | `src/Code_tuan_12`, `reports/slides/Bao_cao_tuan_12.pptx` | Mọi con số trên slide được đọc trực tiếp từ tệp JSON/CSV kết quả bằng mã, không chép tay; nhóm rà lại từng slide | Hình lưu đồ STROBE phiên bản đầu vẽ chồng hai hộp tập huấn luyện và tập kiểm tra; đã sửa |

Nguyên tắc nhóm tự đặt:

- Không đưa dữ liệu người tham gia, dữ liệu hạn chế truy cập hay thông tin cá nhân vào công cụ AI. Khi nhờ đọc bài, nhóm chỉ đưa nội dung bài báo khoa học đã công bố.
- Không dùng AI để tạo trích dẫn, DOI hoặc số liệu. Mọi con số trong bài nộp đều lấy từ mã nhóm tự chạy.
- Mọi đoạn mã do AI soạn đều được chạy lại và đối chiếu với kết quả đã có trước đó.

Chúng tôi chịu trách nhiệm hoàn toàn về bài nộp.
