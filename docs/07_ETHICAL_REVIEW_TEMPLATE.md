# 07. Đánh giá đạo đức

| Mục đích | Xác định nghĩa vụ đạo đức trước khi phân tích và trước khi công bố |
|---|---|
| Chuẩn đầu ra | CLO4 |
| Hạn | Phần A ở M2; phần B ở M4 |

## Phần A. Sàng lọc

**Có dữ liệu về người không** (loại dữ liệu)

Có — nhưng là dữ liệu y tế công cộng đã công bố, không phải dữ liệu do nhóm thu thập. Cụ thể: tuổi, giới tính, chiều cao, cân nặng và ngưỡng nghe của 4.282 người trưởng thành Hoa Kỳ trong NHANES 2015–2016. Không có họ tên, địa chỉ, số điện thoại, ngày sinh chính xác, kết quả xét nghiệm sinh hoá cá nhân hay bất kỳ định danh trực tiếp nào.

**Quyền sử dụng và chấp thuận** (giấy phép, hội đồng đạo đức, chấp thuận tham gia)

NHANES được Trung tâm Kiểm soát và Phòng ngừa Dịch bệnh Hoa Kỳ triển khai theo Đạo luật Khảo sát Y tế Quốc gia; toàn bộ người tham gia đã ký chấp thuận có hiểu biết, và quy trình đã được hội đồng đạo đức của NCHS phê duyệt. Dữ liệu công bố ở mức công cộng, không cần thoả thuận sử dụng dữ liệu, được phép tái phân phối. Nhóm chỉ phân tích dữ liệu thứ cấp đã ẩn danh nên không cần trình hội đồng đạo đức của trường.

**Nguy cơ định danh** (biến có thể tái định danh và cách xử lý)

Nguy cơ thấp nhưng không bằng không. Mã `SEQN` là mã do CDC gán, không ánh xạ được sang danh tính, nhưng vẫn được giữ nguyên để người khác tái lập đúng bản ghi. Rủi ro thực tế nằm ở **nhóm nhỏ**: nhóm 60–69 tuổi chỉ có 173 ca và nhóm có ngưỡng nghe rất kém có thể nhận ra nếu công bố bảng chéo chi tiết. Nhóm chỉ công bố số liệu tổng hợp theo nhóm tuổi và giới, không công bố bảng chéo ba chiều trở lên.

## Phần B. Đánh giá đầy đủ

**Riêng tư và bảo mật** (biện pháp đã thực hiện theo quy định áp dụng)

- Không đưa tệp XPT gốc vào kho mã; `data/raw/` chỉ có tệp giữ chỗ, và bước kiểm tra tự động sẽ báo lỗi nếu có tệp dữ liệu thô.
- Tệp đã xử lý chỉ chứa bảy cột, tất cả đều là biến phân tích; không có cột tự do hay ghi chú.
- Không đưa dữ liệu cá nhân vào công cụ AI; khi nhờ AI đọc bài, nhóm chỉ đưa nội dung bài báo khoa học công khai, không đưa dữ liệu người tham gia.
- Kho mã để chế độ riêng tư cho đến khi giảng viên duyệt.

**Công bằng và sai lệch** (kết quả theo phân nhóm, giới hạn cỡ mẫu phân nhóm)

Số liệu dưới đây tính trên 856 ca kiểm tra, không phải trên toàn mẫu.

| Phân nhóm | Số ca | Ca bệnh | Tỷ lệ bệnh | AUROC của M1 |
|---|---|---|---|---|
| Nam | 421 | 46 | 10,93% | 0,8195 |
| Nữ | 435 | 25 | 5,75% | 0,8649 |
| 20–39 tuổi | 354 | 3 | 0,85% | 0,8053 |
| 40–59 tuổi | 329 | 25 | 7,60% | 0,7666 |
| 60–69 tuổi | 173 | 43 | 24,86% | 0,5879 |

Ba điểm cần nêu thẳng:

1. Ở nhóm 20–39 tuổi chỉ có 3 ca bệnh trên 354 ca, nên AUROC 0,8053 đi kèm độ nhạy 0,00% — mô hình không phát hiện được ca bệnh nào trong nhóm này.
2. Ở nhóm 60–69 tuổi, độ đặc hiệu tại ngưỡng Bayes bằng 0,00% — cả nhóm bị đánh dấu nguy cơ cao. Nếu triển khai, nhóm này sẽ nhận can thiệp không cần thiết hàng loạt.
3. Không có biến chủng tộc hay thu nhập trong mô hình, nên không thể đánh giá sai lệch theo các trục đó. Đây là thiếu sót cần bổ sung nếu phát triển tiếp.

**An toàn khi triển khai** (vai trò hỗ trợ, giám sát của người chuyên môn)

Mô hình chỉ được trình bày như **công cụ minh hoạ phương pháp**, không phải công cụ sàng lọc. Ba ràng buộc nếu ai đó muốn dùng thật:

- Không dùng thay đo thính lực; chỉ dùng để quyết định ai nên được đo trước.
- Ngưỡng phải chọn theo chi phí thực tế của nơi triển khai, không dùng 0,50.
- Phải hiệu chỉnh lại xác suất trên dân số đích trước khi dùng cho bất kỳ quyết định nào, vì tỷ lệ bệnh của dân số đích gần như chắc chắn khác 8,34%.

## Tiêu chí đạt

- Trả lời rõ có dữ liệu về người hay không, quyền sử dụng và nguy cơ định danh.
- Có kết quả theo phân nhóm và nêu giới hạn cỡ mẫu.

## Lỗi thường gặp

- Cho rằng dữ liệu công khai thì không cần bàn đến đạo đức.
- Bỏ qua nhóm nhỏ khi công bố bảng chéo.
