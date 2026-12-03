#!/usr/bin/env python3
"""Tạo nhãn, milestone, issue khởi đầu. Chạy lại không tạo trùng."""
import json, shutil, subprocess, sys

LABELS = {"data": "0e8a16", "analysis": "1d76db", "report": "5319e7", "ethics": "b60205", "repro": "fbca04"}
M = {1: "M1 - Ý tưởng (tuần 4)", 2: "M2 - Đề xuất và SAP (tuần 8)",
     3: "M3 - Giữa tiến độ (tuần 12)", 4: "M4 - Báo cáo cuối (tuần 15)"}
ISSUES = [
    ("01 Câu hỏi lâm sàng: bản ý tưởng", 1, "report", "docs/milestones/M1.md"),
    ("02 Kiểm toán dữ liệu", 2, "data", "docs/02_DATA_AUDIT_TEMPLATE.md"),
    ("03 Tổng quan y văn", 2, "report", "docs/03_LITERATURE_REVIEW_TEMPLATE.md"),
    ("04 Kế hoạch tái lập", 2, "repro", "docs/04_REPRODUCIBILITY_PLAN_TEMPLATE.md"),
    ("05 Kế hoạch phân tích thống kê", 2, "analysis", "docs/05_STATISTICAL_ANALYSIS_PLAN.md"),
    ("07A Sàng lọc đạo đức", 2, "ethics", "docs/07_ETHICAL_REVIEW_TEMPLATE.md"),
    ("06 Đánh giá kết quả: bản nháp", 3, "analysis", "docs/06_MODEL_EVALUATION_TEMPLATE.md"),
    ("Phát hành v0.5.0", 3, "repro", "docs/milestones/M3.md"),
    ("07B Đánh giá đạo đức đầy đủ", 4, "ethics", "docs/07_ETHICAL_REVIEW_TEMPLATE.md"),
    ("08 Tổng kết", 4, "report", "docs/08_PROJECT_REFLECTION_TEMPLATE.md"),
    ("Báo cáo cuối và phát hành v1.0.0", 4, "report", "docs/milestones/M4.md"),
]


def gh(*args):
    r = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"Lệnh gh lỗi: {r.stderr.strip()}\nKiểm tra: gh auth status. Xem docs/FAQ.md.")
    return r.stdout


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    dry = "--dry-run" in argv
    if dry:
        for name in LABELS:
            print("sẽ tạo nhãn:", name)
        for title in M.values():
            print("sẽ tạo milestone:", title)
        for title, m, _, _ in ISSUES:
            print(f"sẽ tạo issue: {title} [{M[m]}]")
        return 0
    if not shutil.which("gh"):
        raise SystemExit("Cần cài GitHub CLI: https://cli.github.com rồi chạy: gh auth login")
    repo = json.loads(gh("repo", "view", "--json", "nameWithOwner,isTemplate"))
    if repo["isTemplate"]:
        raise SystemExit("Đây là repo mẫu. Hãy tạo repo nhóm bằng 'Use this template' rồi chạy trong repo đó.")
    name = repo["nameWithOwner"]
    have_ms = {m["title"] for m in json.loads(gh("api", f"repos/{name}/milestones?state=all&per_page=100"))}
    have_is = {i["title"] for i in json.loads(gh("issue", "list", "--state", "all", "--limit", "500", "--json", "title"))}
    for label, color in LABELS.items():
        gh("label", "create", label, "--color", color, "--force")
    for title in M.values():
        if title not in have_ms:
            gh("api", f"repos/{name}/milestones", "-f", f"title={title}")
            print("đã tạo milestone:", title)
    for title, m, label, path in ISSUES:
        if title not in have_is:
            gh("issue", "create", "--title", title, "--milestone", M[m], "--label", label, "--body", f"Làm theo `{path}`.")
            print("đã tạo issue:", title)
    print("Xong. Bảng Kanban tạo tay: Projects > New project > Board (To Do / In Progress / Review / Done).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
