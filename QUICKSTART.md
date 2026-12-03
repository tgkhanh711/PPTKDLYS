# Bắt đầu nhanh

Làm lần lượt từ bước 1. Kết thúc, nhóm có repo riêng và biết phải nộp gì cho mốc M1.
Gặp lỗi: xem [docs/FAQ.md](docs/FAQ.md). Xem bài làm mẫu: [dự án ví dụ](https://github.com/fossbk-spec/bsds-project-template/tree/example).

## Bước 1. Tạo repo nhóm (một người làm)

1. Mở https://github.com/fossbk-spec/bsds-project-template
2. Bấm **Use this template** → **Create a new repository**.
3. Đặt tên, ví dụ `bsds-nhom03`, chọn **Private**, bấm **Create**.
4. Vào **Settings** → **Collaborators** → mời các thành viên và giảng viên.

> Không đưa lên GitHub: dữ liệu bệnh nhân, họ tên và mã số sinh viên, dữ liệu có thoả thuận truy cập, mật khẩu hoặc khoá.

## Bước 2. Chọn cách làm việc (mỗi người)

### Cách A: GitHub Codespaces, không cần cài gì
Trong repo nhóm: **Code** → **Codespaces** → **Create codespace on main**. Chờ cài đặt xong rồi sang bước 3.
Codespaces có hạn mức miễn phí; xem mức còn lại trong phần cài đặt tài khoản GitHub.

### Cách B: Máy cá nhân
1. Cài [Python 3.12 trở lên](https://www.python.org/downloads/) (Windows: đánh dấu **Add python.exe to PATH**) và [Git](https://git-scm.com/downloads).
2. Mở Terminal (macOS, Linux) hoặc PowerShell (Windows):

```bash
git clone https://github.com/<tai-khoan>/<ten-repo>.git
cd <ten-repo>
python run.py setup
```

Trên macOS và Linux, nếu không có lệnh `python`, dùng `python3`.

## Bước 3. Chạy kiểm tra lần đầu

```bash
python run.py check
```

Bạn sẽ thấy vài dòng `[LỖI]`. **Đó là bình thường**: các ô chưa được điền. Mỗi lỗi có dòng `Cách sửa`.

## Bước 4. Làm mốc M1

Làm theo [docs/milestones/M1.md](docs/milestones/M1.md).

## Bước 5. Nộp bằng Pull Request

Cách làm ngay trên trình duyệt: mở tệp → biểu tượng bút chì → sửa → **Commit changes** → chọn **Create a new branch and start a pull request**.

Cách làm bằng dòng lệnh:

```bash
git switch -c m1/y-tuong
git status                       # xem tệp đã đổi
git add docs project.yml prompts reports
git commit -m "M1: ban y tuong"
git push -u origin m1/y-tuong
```

Mở liên kết hiện ra, tạo Pull Request, nhờ một thành viên khác review rồi **Merge**.

## Bước 6 (một người, khi đã cài GitHub CLI). Tạo danh sách việc

```bash
gh auth login
python run.py github --dry-run   # xem trước
python run.py github             # tạo milestone và issue
```

## Sau M1

[M2](docs/milestones/M2.md) · [M3](docs/milestones/M3.md) · [M4](docs/milestones/M4.md)
