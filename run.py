#!/usr/bin/env python3
"""Một lệnh dùng chung cho Windows, macOS, Linux.

  python run.py setup            cài đặt (chạy một lần)
  python run.py check [M1..M4]   kiểm tra bài theo mốc
  python run.py data             lấy hoặc sinh dữ liệu
  python run.py analysis         chạy notebook
  python run.py report           sinh báo cáo tiến độ
  python run.py github [--dry-run]  tạo nhãn, milestone, issue trên GitHub
  python run.py export           xuất case study
  python run.py test             chạy test của bộ công cụ
"""
import os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
ENV = {**os.environ, "PYTHONUTF8": "1"}


def call(*args):
    return subprocess.run([str(a) for a in args], cwd=ROOT, env=ENV).returncode


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    cmd, rest = (argv[0], argv[1:]) if argv else ("help", [])
    commands = ("setup", "check", "data", "analysis", "report", "github", "export", "test")
    if cmd not in commands:
        print(__doc__)
        return 0 if cmd in ("help", "-h", "--help") else 2
    if sys.version_info < (3, 12):
        print(f"Cần Python 3.12 trở lên, máy đang dùng {sys.version.split()[0]}. Cài bản mới tại https://www.python.org/downloads/")
        return 2
    if cmd == "github":  # chỉ cần Python và gh
        return call(sys.executable, "scripts/setup_github.py", *rest)
    if cmd == "setup":
        if not PY.exists() and call(sys.executable, "-m", "venv", VENV):
            return 1
        code = call(PY, "-m", "pip", "install", "-q", "-r", "requirements.txt")
        print("Cài đặt xong. Bước tiếp theo: python run.py check" if code == 0 else "Cài đặt lỗi. Xem docs/FAQ.md.")
        return code
    if not PY.exists():
        print("Chưa cài đặt. Chạy trước: python run.py setup")
        return 2
    if cmd == "check":
        if rest and rest[0].upper() in ("M1", "M2", "M3", "M4"):
            rest = ["--milestone", rest[0].upper(), *rest[1:]]
        return call(PY, "scripts/check_project.py", *rest)
    if cmd in ("data", "analysis"):
        return call(PY, "scripts/run_pipeline.py", cmd, *rest)
    if cmd == "report":
        return call(PY, "scripts/report_status.py", *rest)
    if cmd == "export":
        return call(PY, "scripts/export_case_study.py", *rest)
    return call(PY, "-m", "pytest", "-q", "tests", *rest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
