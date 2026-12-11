# -*- coding: utf-8 -*-
"""
Excel 数据清理工具 — 核心逻辑
与 GUI 分离，便于独立测试。
"""

import re
import os
from datetime import datetime

import openpyxl
from openpyxl.styles import Alignment

# ── 可配置常量 ────────────────────────────────────────────────
JOIN_SEPARATOR = "\n"         # 同组多行内容的连接符，默认换行

# ── 日期时间识别正则 ──────────────────────────────────────────
# 支持：
#   2026年12月07日 19:21
#   2026-12-07 19:21
#   2026/12/7 19:21
#   2026.12.7 19:21
_DT_PATTERN = re.compile(
    r"""
    ^\s*
    (?:
        \d{4}年\d{1,2}月\d{1,2}日           # 中文年月日
      | \d{4}[-/\.]\d{1,2}[-/\.]\d{1,2}      # 数字分隔
    )
    \s+\d{1,2}:\d{2}                          # 时间  HH:MM
    \s*$
    """,
    re.VERBOSE,
)


def is_datetime_value(value) -> bool:
    """判断单元格值是否为日期时间（字符串格式或 datetime 对象）。"""
    if value is None:
        return False
    if isinstance(value, datetime):
        return True
    s = str(value).strip()
    return bool(_DT_PATTERN.match(s))


def _make_output_path(src_path: str) -> str:
    """根据源文件路径生成输出文件路径，避免覆盖已有文件。"""
    base_dir = os.path.dirname(os.path.abspath(src_path))
    name, _ = os.path.splitext(os.path.basename(src_path))
    candidate = os.path.join(base_dir, f"{name}_清理后.xlsx")
    if not os.path.exists(candidate):
        return candidate
    # 加时间戳
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join(base_dir, f"{name}_清理后_{ts}.xlsx")


def clean(src_path: str, dst_path: str | None = None) -> dict:
    """
    读取 src_path（xlsx），按清理逻辑处理，写出到 dst_path。

    处理逻辑：
    - 日期时间行的上一行是名称行（开始一组）
    - 名称行到下一组日期时间行之间的所有非空行为有效数据
    - 日期时间行、空白行不输出
    - 同一组的多行内容用换行连接
    - 文件末尾若还有未输出的组，自动保存

    返回：
        {
            "dst_path": str,       输出文件绝对路径
            "groups":   int,       输出组数（行数）
            "lines_kept": int,     保留的原始数据行总数
        }
    """
    if dst_path is None:
        dst_path = _make_output_path(src_path)

    src_wb = openpyxl.load_workbook(src_path, data_only=False)
    src_ws = src_wb.worksheets[0]

    out_wb = openpyxl.Workbook()
    out_ws = out_wb.active
    out_ws.title = "Sheet1"

    # 从源文件复制列宽信息
    if 'A' in src_ws.column_dimensions:
        src_col_width = src_ws.column_dimensions['A'].width
        if src_col_width:
            out_ws.column_dimensions['A'].width = src_col_width

    # 收集所有行
    all_values = []
    for row in src_ws.iter_rows(min_col=1, max_col=1, values_only=True):
        all_values.append(row[0])

    group_lines: list[str] = []
    groups_written = 0
    lines_kept = 0

    def flush_group():
        nonlocal groups_written, lines_kept
        if group_lines:
            merged = JOIN_SEPARATOR.join(group_lines)
            out_ws.append([merged])
            groups_written += 1
            lines_kept += len(group_lines)
            group_lines.clear()

    i = 0
    while i < len(all_values):
        value = all_values[i]

        # 检查下一行是否是日期时间行
        if i + 1 < len(all_values) and is_datetime_value(all_values[i + 1]):
            # 当前行是名称行，开始新组（先输出上一组）
            flush_group()
            # 跳过名称行和日期时间行，收集后续的非空数据行
            i += 2  # 跳过名称行和日期时间行
            while i < len(all_values):
                v = all_values[i]
                if v is None or str(v).strip() == "":
                    i += 1
                    continue
                # 检查是否到达下一组（下一行是日期时间行）
                if i + 1 < len(all_values) and is_datetime_value(all_values[i + 1]):
                    break
                group_lines.append(str(v).strip())
                i += 1
            # 输出本组
            flush_group()
            continue

        i += 1

    # 文件末尾若还有未输出的组
    flush_group()

    # 为 A 列设置自动换行
    for row in out_ws.iter_rows(min_col=1, max_col=1):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True)

    src_wb.close()
    out_wb.save(dst_path)
    out_wb.close()

    return {
        "dst_path": os.path.abspath(dst_path),
        "groups": groups_written,
        "lines_kept": lines_kept,
    }
