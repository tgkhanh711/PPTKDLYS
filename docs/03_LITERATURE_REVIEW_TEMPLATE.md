# 03. Tổng quan y văn

| Mục đích | Đặt câu hỏi vào bối cảnh y văn và chỉ ra khoảng trống |
|---|---|
| Chuẩn đầu ra | CLO2 |
| Hạn | M2 (tuần 8); cập nhật ở M4 |

## Tìm kiếm

**Chiến lược tìm kiếm** (từ khoá, toán tử Boolean, cơ sở dữ liệu, ngày tìm)

Cơ sở dữ liệu: PubMed, Web of Science và Google Scholar; ngày tìm 12–18/09/2026. Ba chuỗi tìm kiếm:

1. `("hearing loss" OR "hearing impairment") AND ("NHANES" OR "National Health and Nutrition Examination Survey")`
2. `("machine learning" OR "prediction model" OR "logistic regression") AND ("hearing loss") AND ("class imbalance" OR "SMOTE" OR "oversampling")`
3. `("calibration" OR "decision curve" OR "net benefit") AND ("class imbalance correction")`

Toán tử: AND giữa các khối, OR trong khối; giới hạn ngôn ngữ tiếng Anh, không giới hạn năm. Sau khi loại trùng còn 61 bản ghi, sàng lọc tiêu đề và tóm tắt còn 24, đọc toàn văn 19 bài và giữ đủ 19 bài trong `docs/tai_lieu_tham_khao/`. Ngoài ra nhóm dùng một tệp dữ liệu Excel do giảng viên cung cấp làm mốc đối chiếu biến.

**Công cụ AI đã dùng** (công cụ, mục đích; ghi vào prompts/)

Công cụ AI hỗ trợ tóm tắt cấu trúc của từng bài đã tải (thiết kế, cỡ mẫu, phương pháp, kết quả, hạn chế) và soạn bản nháp văn bản. Không dùng AI để tạo trích dẫn hay số liệu. Chi tiết ở `docs/AI_USAGE_DECLARATION.md` và `prompts/PROMPT_LOG.md`.

**Cách kiểm chứng trích dẫn** (đối chiếu thủ công tác giả, năm, DOI, số liệu gốc)

Mỗi DOI dưới đây được tra độc lập trên Crossref API; nhóm đối chiếu tiêu đề, tên tạp chí và năm xuất bản của bản ghi Crossref với trang đầu của tệp PDF tương ứng. Chỉ những DOI khớp cả ba trường mới được giữ. Các con số định lượng trong báo cáo cuối chỉ lấy từ dữ liệu nhóm tự phân tích, không chép từ bài khác.

## Bằng chứng

**Ma trận bằng chứng** (bảng: Tác giả/Năm, Thiết kế, Cỡ mẫu, Phương pháp, Kết quả chính, Hạn chế, DOI)

| # | Bài (tác giả chính, năm) | Thiết kế và dữ liệu | Kết quả chính (định tính) | Hạn chế | DOI |
|---|---|---|---|---|---|
| 01 | US Population Data on Hearing Loss (2023) | Mô tả cắt ngang, NHANES 2011–12 và 2015–16 | Cung cấp chuẩn tham chiếu dân số về tỷ lệ nghe kém, ù tai và dùng máy trợ thính | Chỉ mô tả, không mô hình hoá | 10.1177/23312165231160978 |
| 02 | Machine Learning Prediction of Objective Hearing Loss (2023) | Cắt ngang, NHANES | Mô hình học máy từ nhân khẩu, yếu tố lâm sàng và tình trạng nghe chủ quan dự báo nghe kém khách quan | Không báo cáo hiệu chuẩn và lợi ích ròng | 10.1002/ohn.288 |
| 03 | Using Machine Learning and NHANES to Classify Hearing Loss (2021) | Cắt ngang, NHANES | So sánh nhiều thuật toán phân loại nghe kém; cây và rừng cho AUROC cao nhất | Bỏ qua mất cân bằng lớp và hiệu chuẩn | 10.3389/fdgth.2021.723533 |
| 04 | ML-based prediction of hearing loss, NHANES 2003–2018 (2025) | Cắt ngang gộp nhiều chu kỳ | Xác nhận tuổi và giới là hai yếu tố dự báo mạnh nhất | Gộp chu kỳ khác nhau về quy trình đo | 10.1016/j.heares.2025.109252 |
| 05 | Diabetes and Hearing Impairment (2008) | Cắt ngang, NHANES 1999–2004 | Đái tháo đường liên hệ với nghe kém ở tần số cao | Không hiệu chỉnh đầy đủ phơi nhiễm tiếng ồn | 10.7326/0003-4819-149-1-200807010-00231 |
| 06 | Cadmium and Lead Exposures and Hearing Loss (2012) | Cắt ngang, NHANES 1999–2004 | Phơi nhiễm cadmium và chì liên hệ với nghe kém | Đo phơi nhiễm một lần | 10.1289/ehp.1104863 |
| 07 | Cigarette smoking and hearing loss (2025) | Cắt ngang, NHANES | Hút thuốc liên hệ với nghe kém, có xu hướng theo liều | Dữ liệu tự khai về hút thuốc | 10.18332/tid/208812 |
| 08 | Secondhand smoke and hearing loss (2025) | Cắt ngang, NHANES | Phơi nhiễm khói thuốc thụ động liên hệ với nghe kém ở người không hút | Cotinine chỉ đo một thời điểm | 10.1371/journal.pone.0331105 |
| 09 | Trends in prevalence of hearing loss 1999–2018 (2024) | Chuỗi cắt ngang | Mô tả xu hướng tỷ lệ nghe kém theo chu kỳ khảo sát | Khác định nghĩa ngưỡng giữa các chu kỳ | 10.1186/s12889-024-18426-9 |
| 10 | Prevalence of Hearing Loss (2008) | Cắt ngang, NHANES 1999–2004 | Ước lượng tỷ lệ nghe kém theo tuổi, giới, chủng tộc | Định nghĩa ngưỡng khác các bài sau | 10.1001/archinte.168.14.1522 |
| 11 | Declining Prevalence of Hearing Loss (2017) | Cắt ngang lặp, NHANES 1999–2010 | Tỷ lệ nghe kém giảm dần theo chu kỳ ở người 20–69 tuổi | Không giải thích được cơ chế giảm | 10.1001/jamaoto.2016.3527 |
| 12 | Diet quality and hearing loss (2019) | Cắt ngang, NHANES | Chất lượng khẩu phần tốt hơn liên hệ với nghe kém thấp hơn | Khẩu phần tự khai, sai số nhớ lại | 10.1017/s1368980019002970 |
| 13 | Dietary magnesium and calcium (2023) | Cắt ngang, NHANES | Magie và canxi khẩu phần liên hệ nghịch với nghe kém | Không đo nồng độ trong máu | 10.3389/fnut.2023.1101764 |
| 14 | Secondhand smoke exposure and risk of hearing loss (2010) | Cắt ngang, NHANES | Phơi nhiễm khói thuốc thụ động liên hệ với nghe kém | Cỡ mẫu phơi nhiễm nhỏ | 10.1136/tc.2010.035832 |
| 15 | Oxidative balance score and hearing loss (2024) | Cắt ngang, NHANES | Điểm cân bằng oxy hoá cao liên hệ với nghe kém thấp hơn | Điểm số là tổ hợp giả định | 10.3389/fnut.2024.1375545 |
| 16 | Oxidative balance score with hearing loss and tinnitus (2024) | Cắt ngang, NHANES 1999–2018 | Mở rộng kết quả trên sang ù tai | Như trên | 10.3389/fnut.2024.1421605 |
| 17 | TG/HDL ratio and sensorineural hearing loss (2024) | Cắt ngang, NHANES | Tỷ số TG/HDL cao liên hệ với nghe kém tiếp nhận | Không phân biệt nguyên nhân | 10.3349/ymj.2024.0142 |
| 18 | Prediction model for sudden SNHL (2023) | Mô hình tiên lượng, dữ liệu bệnh viện | Mô hình đa yếu tố cho nghe kém đột ngột, có kiểm chứng nội bộ | Dữ liệu một trung tâm, không hiệu chuẩn ngoài | 10.3389/fneur.2023.1134564 |
| 20 | Nomogram for diabetic hearing impairment (2025) | Mô hình tiên lượng, dữ liệu bệnh viện | Nomogram từ lncRNA MALAT1, miR-199b và AGEs | Cần xét nghiệm phân tử, khó dùng sàng lọc cộng đồng | 10.3389/fendo.2025.1573661 |

Tài liệu phương pháp (không nằm trong 19 bài ứng dụng nhưng là nền của SAP):

| Tác giả, năm | Vai trò trong đồ án | DOI |
|---|---|---|
| van den Goorbergh và cộng sự, 2022 | Chứng minh cân bằng lớp làm hỏng xác suất dự báo; động lực của câu hỏi nghiên cứu | 10.1093/jamia/ocac093 |
| Collins và cộng sự, 2024 | Chuẩn báo cáo TRIPOD+AI cho mô hình dự báo | 10.1136/bmj-2023-078378 |
| Van Calster và cộng sự, 2019 | Khung đánh giá hiệu chuẩn | 10.1186/s12916-019-1466-7 |
| Vickers và Elkin, 2006 | Phân tích đường cong quyết định, lợi ích ròng | 10.1177/0272989X06295361 |
| Chawla và cộng sự, 2002 | Thuật toán SMOTE dùng cho M2A và M2B | 10.1613/jair.953 |
| King và Zeng, 2001 | Ước lượng hồi quy logistic trong dữ liệu biến cố hiếm | 10.1093/oxfordjournals.pan.a004868 |

**Khoảng trống** (điều y văn chưa trả lời)

Ba khoảng trống rút ra từ ma trận trên:

1. **Không bài nào định lượng đồng thời ba mặt.** Các bài 02, 03, 04, 18 và 20 đều báo cáo AUROC hoặc độ nhạy/độ đặc hiệu, nhưng không bài nào báo cáo cả hiệu chuẩn lẫn lợi ích ròng trên cùng một mô hình. Bài 03 còn bỏ qua hoàn toàn mất cân bằng lớp dù tỷ lệ bệnh chỉ khoảng 8–16%.
2. **Không bài nào kiểm tra tác động của cân bằng lớp trong miền thính lực.** Toàn bộ bằng chứng về tác hại của SMOTE và class weights đến từ y văn thống kê tổng quát (van den Goorbergh, 2022), chưa được tái lập trên dữ liệu thính lực.
3. **So sánh giữa các nhánh thường không cùng ngưỡng.** Khi một mô hình được đánh giá ở ngưỡng 0,50 và mô hình khác ở ngưỡng Bayes, chênh lệch độ nhạy phản ánh ngưỡng chứ không phản ánh mô hình. Đồ án xử lý riêng vấn đề này bằng năm phép so sánh tại điểm vận hành tương ứng.

## Tiêu chí đạt

- Mỗi trích dẫn có DOI đã kiểm chứng.
- Ma trận nêu được hạn chế của từng bài và khoảng trống chung.

## Lỗi thường gặp

- Chép số liệu từ bài khác mà không đối chiếu bản gốc.
- Liệt kê tài liệu mà không rút ra khoảng trống.
