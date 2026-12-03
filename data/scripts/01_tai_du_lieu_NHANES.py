#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tải ba tệp XPT công khai của NHANES 2015-2016 vào data/raw/.

Nguồn: CDC/NCHS — https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2015
Dữ liệu thuộc phạm vi công cộng; ba tệp này KHÔNG được commit (xem data/README.md).
Chạy: python data/scripts/01_tai_du_lieu_NHANES.py
"""
from pathlib import Path
from urllib.request import urlopen

RAW = Path(__file__).resolve().parents[1] / "raw"
BASE = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles"
FILES = ["DEMO_I.XPT", "BMX_I.XPT", "AUX_I.XPT"]


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        dest = RAW / name
        if dest.exists() and dest.stat().st_size > 1_000_000:
            print(f"đã có {dest.relative_to(RAW.parent.parent)} ({dest.stat().st_size:,} byte) — bỏ qua")
            continue
        url = f"{BASE}/{name}"
        print(f"tải {url} ...", flush=True)
        with urlopen(url, timeout=120) as r, open(dest, "wb") as f:
            f.write(r.read())
        print(f"  -> {dest.relative_to(RAW.parent.parent)} ({dest.stat().st_size:,} byte)")


if __name__ == "__main__":
    main()
