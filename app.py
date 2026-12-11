# -*- coding: utf-8 -*-
"""
Excel 数据清理工具 — GUI 入口
双重文件导入：点击按钮选文件 / 拖拽 .xlsx 到窗口
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

# ── 拖拽支持 ─────────────────────────────────────────────────
try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    _DND_AVAILABLE = True
except ImportError:
    _DND_AVAILABLE = False

from cleaner_core import clean

# ── 颜色 / 字体 ───────────────────────────────────────────────
BG        = "#F5F7FA"
CARD_BG   = "#FFFFFF"
ACCENT    = "#4A90E2"
ACCENT_H  = "#357ABD"
SUCCESS   = "#27AE60"
ERROR     = "#E74C3C"
TEXT_MAIN = "#2C3E50"
TEXT_SUB  = "#7F8C8D"
FONT_BODY = ("Microsoft YaHei UI", 10)
FONT_BIG  = ("Microsoft YaHei UI", 12, "bold")
FONT_MONO = ("Consolas", 9)


class App(TkinterDnD.Tk if _DND_AVAILABLE else tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Excel 数据清理工具")
        self.resizable(False, False)
        self.configure(bg=BG)
        self._src_path = tk.StringVar()
        self._build_ui()
        self._center_window(520, 380)

    # ── 布局 ─────────────────────────────────────────────────
    def _build_ui(self):
        # 顶部标题
        tk.Label(
            self, text="Excel 数据清理工具",
            font=("Microsoft YaHei UI", 16, "bold"),
            bg=BG, fg=TEXT_MAIN
        ).pack(pady=(24, 2))

        tk.Label(
            self, text="拖入 .xlsx 文件，或点击选择文件",
            font=FONT_BODY, bg=BG, fg=TEXT_SUB
        ).pack(pady=(0, 16))

        # 拖拽区 / 文件路径显示
        self._drop_frame = tk.Frame(
            self, bg=CARD_BG, relief="flat",
            highlightbackground=ACCENT, highlightthickness=2,
            width=460, height=100
        )
        self._drop_frame.pack(padx=30, pady=(0, 12))
        self._drop_frame.pack_propagate(False)

        self._path_label = tk.Label(
            self._drop_frame,
            textvariable=self._src_path,
            font=FONT_MONO, bg=CARD_BG, fg=TEXT_MAIN,
            wraplength=440, justify="center"
        )
        self._path_label.place(relx=0.5, rely=0.45, anchor="center")

        self._hint_label = tk.Label(
            self._drop_frame,
            text="📂  将文件拖至此处",
            font=FONT_BIG, bg=CARD_BG, fg=TEXT_SUB
        )
        self._hint_label.place(relx=0.5, rely=0.45, anchor="center")

        # 注册拖拽
        if _DND_AVAILABLE:
            self._drop_frame.drop_target_register(DND_FILES)
            self._drop_frame.dnd_bind("<<Drop>>", self._on_drop)
            self._path_label.drop_target_register(DND_FILES)
            self._path_label.dnd_bind("<<Drop>>", self._on_drop)

        # 按钮行
        btn_frame = tk.Frame(self, bg=BG)
        btn_frame.pack(pady=(0, 12))

        self._btn_choose = tk.Button(
            btn_frame, text="选择文件",
            font=FONT_BODY, bg=CARD_BG, fg=ACCENT,
            activeforeground=ACCENT_H, relief="flat",
            highlightbackground=ACCENT, highlightthickness=1,
            padx=18, pady=6, cursor="hand2",
            command=self._choose_file
        )
        self._btn_choose.grid(row=0, column=0, padx=8)

        self._btn_run = tk.Button(
            btn_frame, text="开始清理",
            font=("Microsoft YaHei UI", 10, "bold"),
            bg=ACCENT, fg="white",
            activebackground=ACCENT_H, activeforeground="white",
            relief="flat", padx=18, pady=6, cursor="hand2",
            command=self._run
        )
        self._btn_run.grid(row=0, column=1, padx=8)

        # 状态/结果区
        self._status = tk.Label(
            self, text="", font=FONT_BODY,
            bg=BG, fg=TEXT_MAIN,
            wraplength=460, justify="center"
        )
        self._status.pack(pady=(0, 8))

        self._detail = tk.Label(
            self, text="", font=FONT_MONO,
            bg=BG, fg=TEXT_SUB,
            wraplength=460, justify="center"
        )
        self._detail.pack()

        # 追踪路径变化
        self._src_path.trace_add("write", self._on_path_changed)

    # ── 事件 ─────────────────────────────────────────────────
    def _on_drop(self, event):
        raw = event.data.strip()
        # Windows 路径可能带花括号（含空格时）
        if raw.startswith("{") and raw.endswith("}"):
            raw = raw[1:-1]
        self._src_path.set(raw)

    def _choose_file(self):
        path = filedialog.askopenfilename(
            title="选择 Excel 文件",
            filetypes=[("Excel 文件", "*.xlsx"), ("所有文件", "*.*")]
        )
        if path:
            self._src_path.set(path)

    def _on_path_changed(self, *_):
        v = self._src_path.get()
        if v:
            self._hint_label.place_forget()
            self._status.configure(text="", fg=TEXT_MAIN)
            self._detail.configure(text="")
        else:
            self._hint_label.place(relx=0.5, rely=0.45, anchor="center")

    def _run(self):
        src = self._src_path.get().strip()
        if not src:
            messagebox.showwarning("请选择文件", "请先选择或拖入一个 .xlsx 文件。")
            return
        if not os.path.isfile(src):
            messagebox.showerror("文件不存在", f"找不到文件：\n{src}")
            return
        if not src.lower().endswith(".xlsx"):
            messagebox.showwarning("格式不支持", "目前只支持 .xlsx 格式。")
            return

        self._set_busy(True)
        threading.Thread(target=self._worker, args=(src,), daemon=True).start()

    def _worker(self, src: str):
        try:
            result = clean(src)
            self.after(0, self._on_success, result)
        except Exception as exc:
            self.after(0, self._on_error, str(exc))

    def _on_success(self, result: dict):
        self._set_busy(False)
        self._status.configure(
            text=f"✓  清理完成！共输出 {result['groups']} 组",
            fg=SUCCESS
        )
        self._detail.configure(
            text=f"保存至：{result['dst_path']}"
        )

    def _on_error(self, msg: str):
        self._set_busy(False)
        self._status.configure(text=f"✗  出错：{msg}", fg=ERROR)
        self._detail.configure(text="")

    def _set_busy(self, busy: bool):
        state = "disabled" if busy else "normal"
        self._btn_run.configure(state=state)
        self._btn_choose.configure(state=state)
        if busy:
            self._status.configure(text="处理中…", fg=TEXT_SUB)
            self._detail.configure(text="")

    # ── 居中 ─────────────────────────────────────────────────
    def _center_window(self, w: int, h: int):
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
