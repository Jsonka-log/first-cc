"""
番茄钟 (Pomodoro Timer) — 简洁桌面端番茄工作法计时器
技术栈: Python + tkinter (内置，无需额外依赖)
运行方式: python pomodoro.py
"""

import tkinter as tk
from tkinter import ttk
import math
import time

# ── 常量 ────────────────────────────────────────────
FOCUS_MINUTES = 25
SHORT_BREAK_MINUTES = 5
LONG_BREAK_MINUTES = 15
POMODOROS_BEFORE_LONG_BREAK = 4

# 颜色方案
COLORS = {
    "focus":       "#E85D5D",  # 番茄红
    "short_break": "#5D9B6A",  # 柔和绿
    "long_break":  "#4A7FB5",  # 安静蓝
    "bg":          "#1E1E2E",  # 深色背景
    "text":        "#E0E0E0",  # 浅色文字
    "sub_text":    "#A0A0B0",  # 辅助文字
    "ring_bg":     "#2A2A3A",  # 圆环底色
    "btn_bg":      "#2A2A3A",  # 按钮背景
    "btn_fg":      "#E0E0E0",  # 按钮文字
    "btn_hover":   "#3A3A4A",  # 按钮悬停
}


class PomodoroTimer:
    """番茄钟主应用"""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("🍅 番茄钟")
        self.root.geometry("420x520")
        self.root.resizable(False, False)
        self.root.configure(bg=COLORS["bg"])

        # 居中窗口
        self.root.update_idletasks()
        w, h = 420, 520
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

        # ── 状态变量 ────────────────────────────────
        self.mode = "focus"             # focus | short_break | long_break
        self.total_seconds = FOCUS_MINUTES * 60
        self.remaining = self.total_seconds
        self.running = False
        self.completed_pomodoros = 0
        self._after_id = None

        # ── 构建界面 ────────────────────────────────
        self._build_ui()
        self._update_display()

    # ── UI 构建 ─────────────────────────────────────
    def _build_ui(self):
        # 标题
        self.lbl_mode = tk.Label(
            self.root, text="专注", font=("Microsoft YaHei", 16, "bold"),
            fg=COLORS["focus"], bg=COLORS["bg"],
        )
        self.lbl_mode.pack(pady=(30, 5))

        self.lbl_session = tk.Label(
            self.root, text="第 1 轮", font=("Microsoft YaHei", 10),
            fg=COLORS["sub_text"], bg=COLORS["bg"],
        )
        self.lbl_session.pack(pady=(0, 15))

        # ── 圆形进度画布 ──────────────────────────
        self.canvas_size = 240
        self.canvas = tk.Canvas(
            self.root, width=self.canvas_size, height=self.canvas_size,
            bg=COLORS["bg"], highlightthickness=0,
        )
        self.canvas.pack(pady=(0, 10))

        # 圆环背景
        self.canvas.create_oval(
            20, 20, self.canvas_size - 20, self.canvas_size - 20,
            outline=COLORS["ring_bg"], width=12,
        )
        self.ring_arc = self.canvas.create_arc(
            20, 20, self.canvas_size - 20, self.canvas_size - 20,
            start=90, extent=359.999, outline=COLORS["focus"],
            width=12, style="arc",
        )

        # 中心时间文字
        self.canvas_time = self.canvas.create_text(
            self.canvas_size // 2, self.canvas_size // 2 - 8,
            text="25:00", font=("Consolas", 36, "bold"),
            fill=COLORS["text"],
        )
        self.canvas_sub = self.canvas.create_text(
            self.canvas_size // 2, self.canvas_size // 2 + 24,
            text="", font=("Microsoft YaHei", 10),
            fill=COLORS["sub_text"],
        )

        # ── 模式切换按钮 ──────────────────────────
        btn_frame = tk.Frame(self.root, bg=COLORS["bg"])
        btn_frame.pack(pady=(0, 10))

        self._make_btn(btn_frame, "🍅 专注", lambda: self._switch_mode("focus"), 0)
        self._make_btn(btn_frame, "☕ 短休", lambda: self._switch_mode("short_break"), 1)
        self._make_btn(btn_frame, "🌙 长休", lambda: self._switch_mode("long_break"), 2)

        # ── 控制按钮 ──────────────────────────────
        ctrl_frame = tk.Frame(self.root, bg=COLORS["bg"])
        ctrl_frame.pack(pady=(5, 15))

        self.btn_start = self._make_btn(ctrl_frame, "▶  开始", self._toggle_run, 0)
        self._make_btn(ctrl_frame, "↺  重置", self._reset, 1)

        # ── 完成计数 ──────────────────────────────
        self.lbl_count = tk.Label(
            self.root, text="🍅 × 0", font=("Microsoft YaHei", 11),
            fg=COLORS["sub_text"], bg=COLORS["bg"],
        )
        self.lbl_count.pack()

    def _make_btn(self, parent, text, command, col) -> tk.Button:
        btn = tk.Button(
            parent, text=text, command=command,
            font=("Microsoft YaHei", 11),
            bg=COLORS["btn_bg"], fg=COLORS["btn_fg"],
            activebackground=COLORS["btn_hover"], activeforeground=COLORS["btn_fg"],
            relief="flat", bd=0, padx=14, pady=6,
            cursor="hand2",
        )
        btn.grid(row=0, column=col, padx=4)
        return btn

    # ── 模式切换 ────────────────────────────────────
    def _switch_mode(self, mode: str):
        if self.running:
            self._toggle_run()  # 先停止

        self.mode = mode
        if mode == "focus":
            self.total_seconds = FOCUS_MINUTES * 60
        elif mode == "short_break":
            self.total_seconds = SHORT_BREAK_MINUTES * 60
        else:
            self.total_seconds = LONG_BREAK_MINUTES * 60

        self.remaining = self.total_seconds
        self._update_display()

    # ── 计时逻辑 ────────────────────────────────────
    def _toggle_run(self):
        if self.running:
            self.running = False
            if self._after_id:
                self.root.after_cancel(self._after_id)
                self._after_id = None
            self.btn_start.config(text="▶  开始")
        else:
            self.running = True
            self.btn_start.config(text="⏸  暂停")
            self._tick()

    def _tick(self):
        if not self.running:
            return

        if self.remaining > 0:
            self.remaining -= 1
            self._update_display()
            self._after_id = self.root.after(1000, self._tick)
        else:
            # 计时结束
            self.running = False
            self.btn_start.config(text="▶  开始")
            self._on_finish()

    def _reset(self):
        self.running = False
        if self._after_id:
            self.root.after_cancel(self._after_id)
            self._after_id = None
        self.btn_start.config(text="▶  开始")
        self.remaining = self.total_seconds
        self._update_display()

    def _on_finish(self):
        # 弹窗提醒
        if self.mode == "focus":
            self.completed_pomodoros += 1
            msg = "🎉 专注时间结束！休息一下吧。"
            # 自动切换到短休/长休
            if self.completed_pomodoros % POMODOROS_BEFORE_LONG_BREAK == 0:
                self._switch_mode("long_break")
            else:
                self._switch_mode("short_break")
        else:
            msg = "☕ 休息结束！准备开始新的番茄。"
            self._switch_mode("focus")

        self._update_display()
        # Windows 下用 bell 提示，外加置顶弹窗
        self.root.bell()
        self.root.attributes("-topmost", True)
        self.root.after(200, lambda: self.root.attributes("-topmost", False))

        # 简单提示标签
        self.canvas.itemconfig(self.canvas_sub, text=msg)

    # ── 界面更新 ────────────────────────────────────
    def _update_display(self):
        # 分钟:秒
        m = self.remaining // 60
        s = self.remaining % 60
        self.canvas.itemconfig(self.canvas_time, text=f"{m:02d}:{s:02d}")

        # 进度环
        ratio = self.remaining / self.total_seconds
        extent = 359.999 * ratio
        color = COLORS[self.mode]
        self.canvas.itemconfig(self.ring_arc, extent=extent, outline=color)

        # 模式标签
        labels = {"focus": "专注", "short_break": "短休", "long_break": "长休"}
        self.lbl_mode.config(text=labels[self.mode], fg=color)

        # 轮次
        self.lbl_session.config(
            text=f"第 {self.completed_pomodoros + 1} 轮"
        )

        # 番茄计数
        self.lbl_count.config(text=f"🍅 × {self.completed_pomodoros}")

        # 圆环下副文本
        if not self.running and self.remaining == self.total_seconds:
            self.canvas.itemconfig(self.canvas_sub, text="准备开始")


# ── 入口 ────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = PomodoroTimer(root)
    root.mainloop()
