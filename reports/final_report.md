# Ảnh hưởng của kỹ thuật cân bằng dữ liệu đến mô hình hồi quy logistic trong dự đoán suy giảm thính lực

Nhóm 2 — Đặng Thanh Huyền, Tô Gia Khánh. Học phần ET3168, Trường Điện – Điện tử, Đại học Bách khoa Hà Nội.

## Tóm tắt

**Đặt vấn đề.** Cân bằng lớp là bước mặc định trong nhiều quy trình học máy y sinh khi tỷ lệ bệnh thấp, nhưng y văn phương pháp luận cho thấy nó có thể làm hỏng xác suất dự báo.

**Mục tiêu.** Định lượng ảnh hưởng của ba kỹ thuật cân bằng lớp lên năng lực phân biệt, hiệu chuẩn xác suất và lợi ích ròng của hồi quy logistic dự đoán suy giảm thính lực.

**Phương pháp.** Nghiên cứu cắt ngang trên 4.282 người 20–69 tuổi của NHANES 2015–2016, chia 80/20 theo mã người tham gia. Bốn nhánh mô hình dùng cùng ba biến dự báo (tuổi, giới tính, BMI): đối chứng gốc, SMOTE liên tục, SMOTE bảo toàn giới tính và trọng số lớp. Mười bảy hiệu số cặp được chốt trước, tính trên 856 ca kiểm tra với 1.200 vòng tái lấy mẫu phân tầng và hiệu chỉnh Holm.

**Kết quả.** AUROC của mô hình đối chứng là 0,8449 (khoảng tin cậy 95%: 0,8060–0,8837). Không nhánh cân bằng nào cải thiện năng lực phân biệt: hiệu số AUROC lớn nhất là +0,0003 (p = 0,6200). Ngược lại, dùng xác suất thô của mô hình cân bằng làm điểm Brier tăng thêm 0,1074 (khoảng tin cậy: 0,0943–0,1202) và lợi ích ròng tại ngưỡng 0,15 giảm 0,0482. Sau khi trừ độ dịch tiên nghiệm 2,3960, điểm Brier của nhánh trọng số trở về 0,0658 so với 0,0659 của đối chứng (p = 0,5450). Một ngoại lệ nhỏ có thật: tại điểm vận hành tương ứng, SMOTE liên tục hơn đối chứng 0,0045 độ chính xác cân bằng (khoảng tin cậy: 0,0019–0,0076).

**Kết luận.** Với bài toán này, cân bằng lớp không tạo ra năng lực phân biệt mới; phần "cải thiện" quan sát được chủ yếu là phép dịch ngưỡng, và cái giá phải trả là mất hiệu chuẩn. Khuyến nghị: giữ dữ liệu gốc, chọn ngưỡng theo chi phí lâm sàng, và nếu buộc phải cân bằng thì phải hiệu chỉnh lại tiên nghiệm trước khi dùng xác suất.

## Đặt vấn đề

Suy giảm thính lực ở người trưởng thành là vấn đề sức khoẻ cộng đồng quy mô lớn, gắn với suy giảm nhận thức, cô lập xã hội và giảm năng suất lao động. Các khảo sát dân số của Hoa Kỳ cho thấy tỷ lệ nghe kém tăng gần như tuyến tính theo tuổi và đã giảm dần qua các chu kỳ khảo sát gần đây (Hoffman và cộng sự, 2017). Vì đo thính lực cần thiết bị và kỹ thuật viên, một công cụ sàng lọc chỉ dựa trên thông tin nhân trắc có sẵn sẽ có giá trị thực tiễn.

Bài toán đặt ra có một đặc điểm kỹ thuật quan trọng: tỷ lệ bệnh chỉ khoảng 8%. Trong thực hành, phản xạ phổ biến là cân bằng lại dữ liệu huấn luyện — sinh thêm mẫu tổng hợp bằng SMOTE (Chawla và cộng sự, 2002) hoặc gán trọng số lớp — với niềm tin rằng mô hình sẽ "học tốt hơn". Tuy nhiên, cân bằng lớp là phép biến đổi làm thay đổi tỷ lệ tiên nghiệm mà mô hình ngầm định. van den Goorbergh và cộng sự (2022) đã chứng minh bằng mô phỏng rằng các phép hiệu chỉnh mất cân bằng không cải thiện năng lực phân biệt, nhưng làm lệch xác suất dự báo và gây hại khi ra quyết định. Kết quả này chưa được tái lập trong miền thính lực, và phần lớn nghiên cứu ứng dụng trong miền này chỉ báo cáo AUROC mà bỏ qua hiệu chuẩn (Otolaryngol Head Neck Surg, 2023; Front Digit Health, 2021).

Đồ án đặt câu hỏi: ở người 20–69 tuổi trong NHANES 2015–2016, cân bằng lớp có cải thiện năng lực phân biệt, độ chính xác hiệu chuẩn hoặc lợi ích ròng lâm sàng so với hồi quy logistic trên dữ liệu gốc hay không?

Ba đóng góp mong đợi: (1) một phép so sánh có kiểm soát ngưỡng, tách "cải thiện thật" khỏi "phép dịch ngưỡng"; (2) khoảng tin cậy từ tái lấy mẫu thay vì một lần chia tập; (3) một quy trình tái lập được, kèm sổ tuyên bố và khai báo AI theo chuẩn TRIPOD+AI (Collins và cộng sự, 2024).

## Phương pháp

**Thiết kế và dữ liệu.** Nghiên cứu cắt ngang, phân tích dữ liệu thứ cấp công khai của NHANES 2015–2016. Ghép ba tệp nhân khẩu, nhân trắc và thính lực theo mã người tham gia, được 9.971 → 9.544 → 4.582 ca (AUX_I chỉ đo người 20–69 tuổi). Mã 666 (tín hiệu vượt ngưỡng máy đo) và 888 (không thể đo) được thay bằng giá trị thiếu trước khi tính; ca thiếu bất kỳ tần số nào trong tám tần số đều bị loại, còn 300 ca. Mẫu sạch: 4.282 ca, 357 ca bệnh (8,34%).

**Kết cục.** Suy giảm thính lực nhị phân: trung bình ngưỡng nghe tại 500, 1000, 2000 và 4000 Hz của tai tốt hơn từ 25 dB HL trở lên.

**Biến dự báo.** Tuổi (năm), giới tính nam và BMI (kg/m²). BMI khuyết 23 ca (0,54%), điền bằng trung vị tập huấn luyện 28,70. Ba biến được chọn vì có sẵn ở mọi ca, đo trước khi biết kết cục, và là những yếu tố dự báo ổn định nhất trong y văn.

**Bốn nhánh mô hình.** Hồi quy logistic có điều chuẩn bậc hai (C = 1,0) để ổn định khi gần tách biệt, cùng bộ giải L-BFGS — lựa chọn phù hợp với dữ liệu biến cố hiếm theo khuyến nghị của King và Zeng (2001):

- **M1 (đối chứng):** 3.426 ca gốc, ngưỡng quyết định bằng tỷ lệ bệnh tiên nghiệm 0,0835.
- **M2A:** 6.280 ca sau khi sinh 2.854 điểm SMOTE (k = 5) trên không gian ba biến liên tục, ngưỡng 0,50.
- **M2B:** như M2A nhưng sinh mẫu theo từng tầng giới tính, sửa lỗi 36 ca có giới tính lai của M2A.
- **M3:** 3.426 ca gốc với trọng số lớp 0,5455 và 5,9895, ngưỡng 0,50.

**Đánh giá.** Tập kiểm tra 856 ca (71 bệnh) chỉ được mở một lần sau khi cả bốn nhánh đã ước lượng xong. Báo cáo AUROC kèm khoảng tin cậy DeLong, AUPRC, độ chính xác cân bằng tại điểm vận hành tương ứng, điểm Brier, hệ số chặn và độ dốc hiệu chuẩn, kiểm định Hosmer–Lemeshow, và lợi ích ròng tại sáu ngưỡng (Vickers và Elkin, 2006).

**So sánh cặp và đa so sánh.** Mười bảy hiệu số chốt trước: ba ΔAUROC, ba ΔAUPRC, năm Δđộ chính xác cân bằng tại điểm tương ứng, ba ΔBrier thô, ba Δlợi ích ròng tại 0,15. Khoảng tin cậy percentile từ 1.200 vòng tái lấy mẫu phân tầng giữ đúng 71 ca bệnh mỗi vòng, p hiệu chỉnh Holm. So sánh tại ngưỡng 0,50 giữa M2A và M1 được báo cáo riêng như bảng cảnh báo, vì tại ngưỡng đó mô hình gốc có độ nhạy 0,00%.

**Chẩn đoán và độ nhạy.** EPV = 95,33; VIF lớn nhất 1,0156; Box–Tidwell p = 0,2493; tương tác Tuổi × Nam p = 0,6977 nên không giữ. Bốn nhánh độ nhạy: trường hợp đầy đủ, ngưỡng bệnh 20 và 30 dB HL, điền khuyết bằng trung bình, và trọng số khảo sát WTMEC2YR với sai số chuẩn theo cụm PSU.

**Phần mềm và tái lập.** Python 3.12, statsmodels, scipy, pandas; hạt giống duy nhất 20261016; phiên bản thư viện khoá trong `requirements.txt`. Mã băm SHA-256 của tập kiểm tra được kiểm tra lại sau mỗi lần chạy.

## Kết quả

**Năng lực phân biệt.** Bốn đường ROC gần như chồng khít. AUROC của M1 là 0,8449 (0,8060–0,8837); của M2A là 0,8451 (0,8064–0,8839); M2B và M3 đều 0,8449. AUPRC nằm trong khoảng hẹp 0,2770–0,2775, so với mốc ngẫu nhiên 0,0829. Kiểm định DeLong trên cùng 856 ca cho p = 0,6200 (M2A−M1), 0,9078 (M2B−M1) và 0,8168 (M3−M1): không có bằng chứng khác biệt về thứ hạng rủi ro.

**Hiệu chuẩn.** Đây là nơi các nhánh tách nhau rõ nhất. Xác suất trung bình của M1 là 0,0861, sát tỷ lệ bệnh thật 0,0829; hệ số chặn hiệu chuẩn +0,008 và độ dốc 1,034, kiểm định Hosmer–Lemeshow p = 0,9130. Xác suất thô của M2A là 0,3519, của M3 là 0,3591 — cao gấp bốn lần tỷ lệ bệnh thật. Hệ số chặn hiệu chuẩn −2,425 và −2,457, độ dốc vẫn gần 1 (1,021 và 1,070). Điểm Brier tăng từ 0,0659 lên 0,1736 và 0,1757. Sau khi trừ độ dịch tiên nghiệm 2,3960, điểm Brier trở về 0,0658 ở cả hai nhánh, p của kiểm định 1.200 vòng là 0,4050 cho M2A và 0,5450 cho M3.

**Lợi ích ròng.** Tại ngưỡng 0,15, lợi ích ròng của M1 là dương; của M2A thấp hơn 0,0482 (khoảng tin cậy không chứa 0, p Holm < 0,001). Đường cong quyết định cho thấy xác suất thô của mô hình cân bằng gây hại — tức lợi ích ròng âm — từ ngưỡng 0,12 trở lên, vì mô hình đánh dấu gần như toàn bộ mẫu là nguy cơ cao.

**Mười bảy hiệu số cặp.** Chín khoảng tin cậy chứa 0; bảy hiệu số còn ý nghĩa sau hiệu chỉnh Holm: ba ΔBrier (+0,107 đến +0,110), ba Δlợi ích ròng tại 0,15 (−0,048), và một Δđộ chính xác cân bằng tại điểm tương ứng (+0,0045, khoảng tin cậy 0,0019–0,0076, p Holm = 0,018). Không có ΔAUROC hay ΔAUPRC nào còn ý nghĩa.

**Cái bẫy ngưỡng.** Nếu so M2A ở ngưỡng 0,50 với M1 ở ngưỡng 0,0835, hiệu số độ chính xác cân bằng là +0,298 — trông như một cải thiện lớn. Nhưng đó là so sánh một mô hình có độ nhạy 87,32% với một mô hình có độ nhạy 0,00% tại ngưỡng 0,50. Khi đưa cả hai về điểm vận hành tương ứng, hiệu số chỉ còn +0,0045.

**Độ nhạy.** Kết luận không đổi ở cả bốn nhánh: trường hợp đầy đủ 852 ca (AUROC 0,8446, Brier 0,0661); ngưỡng bệnh 20 dB HL (AUROC 0,8644) và 30 dB HL (AUROC 0,8120); điền khuyết bằng trung bình (AUROC 0,8448); trọng số khảo sát cho tỷ lệ bệnh có trọng số 7,40% và tỷ số chênh của giới tính 3,09 (2,16–4,42).

**Phân nhóm.** AUROC của M1 là 0,8649 ở nữ và 0,8195 ở nam. Theo tuổi: 0,8053 (20–39), 0,7666 (40–59) và 0,5879 (60–69). Ở nhóm 60–69 tuổi, độ đặc hiệu tại ngưỡng Bayes bằng 0,00% vì 24,86% nhóm đã vượt ngưỡng bệnh.

## Bàn luận

**Diễn giải.** Kết quả tái lập trên dữ liệu thính lực điều mà van den Goorbergh và cộng sự (2022) mô phỏng: cân bằng lớp không tạo thêm thông tin về thứ hạng rủi ro, vì nó không thêm biến dự báo mới, chỉ thay đổi tỷ lệ tiên nghiệm mà hàm mất mát ngầm định. Độ dốc hiệu chuẩn gần 1 ở mọi nhánh là bằng chứng trực tiếp: thứ tự vẫn đúng, chỉ mức bị dịch. Vì vậy mọi khác biệt về Brier và lợi ích ròng đều biến mất sau một phép trừ hằng số.

**Vì sao nhiều báo cáo vẫn thấy "cải thiện".** Vì phần lớn so sánh ở ngưỡng 0,50. Với dữ liệu mất cân bằng, ngưỡng 0,50 không phải điểm vận hành hợp lý cho mô hình gốc: ở đây nó cho độ nhạy 0,00%. Cân bằng lớp kéo xác suất lên quanh 0,35, làm ngưỡng 0,50 trở thành một ngưỡng "có vẻ hợp lý", nên độ nhạy tăng vọt. Đó là hiệu ứng của ngưỡng, không phải của mô hình. Đồ án định lượng khoảng cách này: +0,298 so với +0,0045.

**Ngoại lệ nhỏ nhưng có thật.** Hiệu số +0,0045 về độ chính xác cân bằng tại điểm tương ứng vẫn còn ý nghĩa sau Holm. Cần nói rõ bản chất: khoảng 0,45 điểm phần trăm, tương đương khoảng bốn ca trong 856, và không kèm cải thiện nào về AUROC hay lợi ích ròng. Đây là nhiễu cấu trúc nhỏ do hàm mất mát có trọng số chọn điểm vận hành hơi khác, không phải bằng chứng đủ để đổi quy trình.

**Giới hạn.** Thứ nhất, chỉ ba biến dự báo; mô hình là công cụ minh hoạ phương pháp, không phải công cụ sàng lọc. Thứ hai, một lát cắt dữ liệu người 20–69 tuổi Hoa Kỳ, không suy rộng cho dân số khác. Thứ ba, mẫu nhân tạo không phải cá thể độc lập, nên sai số chuẩn của M2A/M2B phải đọc theo cụm. Thứ tư, phân tích chính không trọng số, nên chỉ mô tả mẫu phân tích. Thứ năm, một lần chia tập duy nhất; kiểm chứng chéo 5 khối cho AUROC 0,8317, thấp hơn 0,0132 so với tập kiểm tra, phần nào cho thấy mức lạc quan nhẹ của con số trên tập kiểm tra.

**Đạo đức.** Dữ liệu công khai đã ẩn danh, nhưng nhóm nhỏ vẫn có nguy cơ tái định danh, nên chỉ công bố số liệu tổng hợp. Về công bằng, mô hình hoạt động kém ở nhóm trẻ (chỉ 3 ca bệnh) và vô dụng để phân tầng ở nhóm 60–69 tuổi; nếu triển khai, đây là hai nhóm phải loại trừ hoặc xử lý riêng. Mô hình không được dùng thay đo thính lực.

**Khuyến nghị.** Giữ dữ liệu gốc; chọn ngưỡng theo chi phí thực tế của nơi triển khai; nếu buộc phải cân bằng, dùng trọng số lớp (không sinh dữ liệu giả) và luôn trừ độ dịch tiên nghiệm trước khi dùng xác suất; không bao giờ so sánh hai mô hình ở hai ngưỡng khác nhau.

## Tài liệu tham khảo

1. van den Goorbergh R, van Smeden M, Timmerman D, Van Calster B. The harm of class imbalance corrections for risk prediction models: illustration and simulation using logistic regression. J Am Med Inform Assoc. 2022;29(9):1525–1534. DOI 10.1093/jamia/ocac093
2. Collins GS, Moons KGM, Dhiman P, và cộng sự. TRIPOD+AI statement. BMJ. 2024;385:e078378. DOI 10.1136/bmj-2023-078378
3. Van Calster B, McLernon DJ, van Smeden M, Wynants L, Steyerberg EW. Calibration: the Achilles heel of predictive analytics. BMC Med. 2019;17:230. DOI 10.1186/s12916-019-1466-7
4. Vickers AJ, Elkin EB. Decision curve analysis: a novel method for evaluating prediction models. Med Decis Making. 2006;26(6):565–574. DOI 10.1177/0272989X06295361
5. Chawla NV, Bowyer KW, Hall LO, Kegelmeyer WP. SMOTE: Synthetic Minority Over-sampling Technique. J Artif Intell Res. 2002;16:321–357. DOI 10.1613/jair.953
6. King G, Zeng L. Logistic regression in rare events data. Polit Anal. 2001;9(2):137–163. DOI 10.1093/oxfordjournals.pan.a004868
7. Hoffman HJ, Dobie RA, Losonczy KG, Themann CL, Flamme GA. Declining prevalence of hearing loss in US adults aged 20 to 69 years. JAMA Otolaryngol Head Neck Surg. 2017;143(3):274–285. DOI 10.1001/jamaoto.2016.3527
8. CDC/NCHS. National Health and Nutrition Examination Survey 2015–2016: DEMO_I, BMX_I, AUX_I. Hyattsville, MD: National Center for Health Statistics. DOI không áp dụng — dữ liệu khảo sát công khai.
9. Machine Learning Prediction of Objective Hearing Loss With Demographics, Clinical Factors, and Subjective Hearing Status. Otolaryngol Head Neck Surg. 2023. DOI 10.1002/ohn.288
10. Using Machine Learning and the National Health and Nutrition Examination Survey to Classify Individuals With Hearing Loss. Front Digit Health. 2021;3:723533. DOI 10.3389/fdgth.2021.723533
