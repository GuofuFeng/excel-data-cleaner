# -*- coding: utf-8 -*-
"""快速验证核心逻辑"""

import os, sys
sys.path.insert(0, os.path.dirname(__file__))

import openpyxl
from cleaner_core import clean

SRC = os.path.join(os.path.dirname(__file__), "清理前.xlsx")
DST = os.path.join(os.path.dirname(__file__), "清理后_测试输出.xlsx")

# 清理
result = clean(SRC, DST)
print("处理完成:", result)

# 读回结果
wb = openpyxl.load_workbook(DST)
ws = wb.active
rows = [row[0].value for row in ws.iter_rows(min_col=1, max_col=1)]
wb.close()

EXPECTED = [
    "[玫瑰]",
    "28/300\n19/200",
    "15-25-45各150。",
    "05.17.09.11.47.各10\n29.45.23.35.38.各5\n41.21.33.各20",
    "平龙800\n平鸡300\n包兔各号25米",
    "猪各号10。鼠各号5。38号5。",
]

ok = True
for i, (got, exp) in enumerate(zip(rows, EXPECTED), 1):
    match = "PASS" if got == exp else "FAIL"
    if got != exp:
        ok = False
    print(f"{match} 第{i}行: {repr(got)}")
    if got != exp:
        print(f"   期望: {repr(exp)}")

if len(rows) != len(EXPECTED):
    print(f"FAIL 行数不符：输出 {len(rows)} 行，期望 {len(EXPECTED)} 行")
    ok = False

print()
print("全部通过" if ok else "有不符项")
