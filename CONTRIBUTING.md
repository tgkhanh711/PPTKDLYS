# Quy trình làm việc nhóm

1. Mỗi đầu việc là một **Issue**, có người phụ trách và milestone.
2. Tạo nhánh từ `main`: `<loai>/<so-issue>-<mo-ta-ngan>`, ví dụ `data/12-lam-sach`.
3. Commit nhỏ, thông điệp nêu rõ việc đã làm. Thêm tệp theo tên, không dùng `git add -A` khi chưa xem `git status`.
4. Mở **Pull Request**; ít nhất một thành viên khác review. Không push thẳng lên `main`.
5. Chạy `python run.py check` trước khi xin review và dán kết quả vào PR.
6. Bảng Kanban: To Do / In Progress / Review / Done.

GitHub Free có thể không cho khoá nhánh `main` ở repo private. Khi đó quy tắc trên là quy ước bắt buộc của nhóm.

## Khởi tạo issue, milestone, nhãn
Repo tạo từ mẫu **không** sao chép các mục này. Chạy một lần:

```bash
python run.py github --dry-run      # xem trước
python run.py github                # tạo thật, cần GitHub CLI
```

Bảng Kanban tạo trên GitHub: tab **Projects** → **New project** → **Board**, thêm bốn cột trên.
