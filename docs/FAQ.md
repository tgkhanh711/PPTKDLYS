# Lỗi thường gặp

| Thấy gì | Cách xử lý |
|---|---|
| `python: command not found` | macOS, Linux: dùng `python3`. Windows: cài lại Python, đánh dấu **Add python.exe to PATH**, mở lại PowerShell |
| `Cần Python 3.12 trở lên` | Cài bản mới, xoá thư mục `.venv`, chạy lại `python run.py setup` |
| `Chưa cài đặt` | `python run.py setup` |
| Cài thư viện lỗi | Kiểm tra mạng; cập nhật Python; xoá `.venv` rồi cài lại |
| `còn N trường phải điền` | Mở tệp được nêu, tìm `[ĐIỀN`, thay cả cụm trong ngoặc vuông bằng nội dung |
| `nghi có email` hoặc `số điện thoại` | Xoá thông tin cá nhân. Nếu đã push, báo giảng viên: xoá ở commit mới **không** xoá khỏi lịch sử |
| `nghi có khoá` | Thu hồi khoá ngay tại nơi cấp, rồi mới sửa tệp |
| `DOI không tồn tại` | Mở https://doi.org/ cùng mã DOI; nếu không mở được, trích dẫn sai |
| `không tra được` DOI | Lỗi mạng; chạy lại sau |
| Notebook lỗi | Chạy `python run.py data` trước; dùng đường dẫn tương đối như `../data/processed/...` |
| `gh: command not found` | Cài https://cli.github.com hoặc tạo issue bằng tay |
| `git push` bị từ chối | `git pull --rebase`, xử lý xung đột, push lại; không dùng `--force` |
| Dấu X đỏ trên Pull Request | Bấm **Details** để xem mục nào `LỖI` |
| Actions không chạy | Chạy `python run.py check` ở máy, dán kết quả vào Pull Request |

Vẫn chưa được: tạo Issue, dán nguyên văn thông báo lỗi và lệnh đã chạy. Xoá thông tin cá nhân trước khi dán.
