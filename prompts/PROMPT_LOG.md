# Nhật ký prompt

Ghi các prompt quan trọng và lý do dùng. Cột cuối ghi cách nhóm kiểm chứng đầu ra.

| Ngày | Công cụ | Prompt | Mục đích | Đầu ra đã dùng | Cách kiểm chứng |
|---|---|---|---|---|---|
| 21/09/2026 | Codebuff | "Trích toàn bộ văn bản của 19 tệp PDF trong thư mục tài liệu tham khảo và với mỗi bài cho biết thiết kế, cỡ mẫu, phương pháp, kết quả chính, hạn chế" | Có bảng so sánh nhanh 19 bài trước khi đọc toàn văn | Bản nháp cột "Kết quả chính" và "Hạn chế" của ma trận bằng chứng trong `docs/03` | Đọc lại toàn văn từng PDF; tra 19 DOI trên Crossref; sửa một thiết kế bị gán sai (bài 18) |
| 05/10/2026 | Codebuff | "Viết hàm tính AUROC và khoảng tin cậy DeLong cho hai mô hình lồng nhau trên cùng một tập kiểm tra, trả về cả hiệu số và sai số chuẩn của hiệu số" | Có kiểm định cặp cho bốn nhánh | `src/Code_tuan_10/Code_tuan_10.py`, hàm `delong_placements` | Chạy lại; kiểm tra bậc độ lớn của SE so với SE của AUROC; phát hiện và sửa lỗi chia (m − 1) hai lần |
| 09/10/2026 | Codebuff | "Với 856 ca kiểm tra, viết mã tính độ chính xác cân bằng tại điểm vận hành tương ứng của từng nhánh và xuất bảng có TP, FN, FP, TN" | Tránh so sánh lệch ngưỡng | Sáu cấu hình quyết định trong `src/Code_tuan_10` | Đối chiếu TP + FN = 71 và FP + TN = 785 ở cả sáu dòng |
| 23/10/2026 | Codebuff | "Viết vòng tái lấy mẫu phân tầng 1.200 lần giữ đúng 71 ca bệnh mỗi vòng, tính 17 hiệu số cặp đã cho và hiệu chỉnh Holm" | Có khoảng tin cậy không phụ thuộc một lần chia tập | `src/Code_tuan_11/Code_tuan_11.py` và tệp Excel 1.200 vòng | Chạy lại hai lần; so mã băm tập kiểm tra; kiểm tra số dòng bằng 1.200 |
| 01/12/2026 | Codebuff | "Dựng lưu đồ người tham gia kiểu STROBE từ DEMO_I, BMX_I, AUX_I và nhật ký loại trừ, xuất PNG 200 dpi" | Hình 1 của báo cáo tổng kết | `src/Code_tuan_12/ket_qua_tuan_12/Hinh/Hinh_1_Luu_do_nguoi_tham_gia.png` (bản sao trong `reports/figures/`) | Đối chiếu từng con số trên hình với nhật ký loại trừ; sửa lỗi hai hộp tập huấn luyện và tập kiểm tra bị vẽ chồng |
| 02/12/2026 | Codebuff | "Đọc các tệp JSON kết quả tuần 9–11 và điền số vào báo cáo tuần 12, không chép tay con số nào" | Bảo đảm báo cáo khớp kết quả chạy thật | `reports/slides/Bao_cao_tuan_12.pptx` (27 slide) | Rà từng slide với tệp JSON nguồn; ba mâu thuẫn của báo cáo cũ được ghi lại trong `docs/08` |

Không có prompt nào chứa dữ liệu người tham gia hoặc thông tin cá nhân.
