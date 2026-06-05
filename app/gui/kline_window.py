from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, ttk
from pathlib import Path

import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from matplotlib import font_manager
from matplotlib.font_manager import FontProperties

from app.repo.stock_info_repo import load_stock_full_info_sections_cached_incremental


def _pick_cjk_font() -> FontProperties | None:
    # Prefer common Windows CJK fonts; fallback to default if none are found.
    candidates = [
        "Microsoft YaHei",
        "SimHei",
        "Microsoft JhengHei",
        "Noto Sans CJK SC",
        "PingFang SC",
    ]
    available = {font.name for font in font_manager.fontManager.ttflist}
    for name in candidates:
        if name in available:
            return FontProperties(family=name)
    return None


class KLineWindow:
    def __init__(
        self,
        parent: tk.Tk,
        stock_code: str,
        stock_name: str,
        kline_df: pd.DataFrame,
        data_dir: str | Path,
    ) -> None:
        self.stock_code = stock_code
        self.stock_name = stock_name
        self.df = kline_df.copy()
        self.data_dir = data_dir
        self.title_font = _pick_cjk_font()
        self.basic_info_sections: dict[str, list[tuple[str, str]]] | None = None
        self.basic_info_loading = False

        self.win = tk.Toplevel(parent)
        self.win.title(f"{stock_code} {stock_name} - Front Adjusted Daily K")
        self.win.geometry("1080x700")

        top = ttk.Frame(self.win, padding=(10, 8))
        top.pack(fill=tk.X)

        self.status_var = tk.StringVar(value="")
        ttk.Label(top, textvariable=self.status_var).pack(side=tk.LEFT)
        self.basic_info_btn = ttk.Button(top, text="基本信息", command=self._on_open_basic_info)
        self.basic_info_btn.pack(side=tk.RIGHT)

        fig = Figure(figsize=(12, 7), dpi=100)
        self.ax = fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(fig, master=self.win)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill=tk.BOTH, expand=True)

        self.min_visible = 30
        self.zoom_step = 20
        self.visible_count = min(180, len(self.df)) if len(self.df) > 0 else self.min_visible
        self.end_pos = len(self.df)

        self.win.bind("<Up>", self._on_zoom_in)
        self.win.bind("<Down>", self._on_zoom_out)
        self.win.bind("<Left>", self._on_page_left)
        self.win.bind("<Right>", self._on_page_right)
        self.win.focus_set()

        self._render()

    def _on_open_basic_info(self) -> None:
        if self.basic_info_loading:
            return
        if self.basic_info_sections is not None:
            self._show_basic_info_window(self.basic_info_sections)
            return
        self._load_basic_info_async()

    def _load_basic_info_async(self) -> None:
        self.basic_info_loading = True
        self.basic_info_btn.configure(state=tk.DISABLED)

        def worker() -> None:
            try:
                sections = load_stock_full_info_sections_cached_incremental(
                    self.stock_code,
                    data_dir=self.data_dir,
                )
            except Exception as exc:  # pragma: no cover - GUI path
                def fail() -> None:
                    self.basic_info_loading = False
                    self.basic_info_btn.configure(state=tk.NORMAL)
                    messagebox.showerror("Basic info error", str(exc))

                self.win.after(0, fail)
                return

            def done() -> None:
                self.basic_info_sections = sections
                self.basic_info_loading = False
                self.basic_info_btn.configure(state=tk.NORMAL)
                self._show_basic_info_window(sections)

            self.win.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def _show_basic_info_window(self, sections: dict[str, list[tuple[str, str]]]) -> None:
        info_win = tk.Toplevel(self.win)
        info_win.title(f"{self.stock_code} {self.stock_name} - 基本信息")
        info_win.geometry("900x620")

        header = ttk.Label(
            info_win,
            text=f"{self.stock_code} {self.stock_name}",
            padding=(10, 8),
        )
        header.pack(anchor=tk.W)

        notebook = ttk.Notebook(info_win)
        notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))

        for section, rows in sections.items():
            frame = ttk.Frame(notebook)
            notebook.add(frame, text=section)

            tree = ttk.Treeview(frame, columns=("field", "value"), show="headings")
            tree.heading("field", text="字段")
            tree.heading("value", text="数值")
            tree.column("field", width=240, anchor=tk.W)
            tree.column("value", width=620, anchor=tk.W)

            y_scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tree.yview)
            tree.configure(yscrollcommand=y_scroll.set)

            tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            y_scroll.pack(side=tk.RIGHT, fill=tk.Y)

            if rows:
                for label, value in rows:
                    tree.insert("", tk.END, values=(label, value))
            else:
                tree.insert("", tk.END, values=("提示", "无可用数据"))

    def _on_zoom_in(self, _event: tk.Event) -> None:
        self.visible_count = max(self.min_visible, self.visible_count - self.zoom_step)
        self.end_pos = max(self.visible_count, self.end_pos)
        self._render()

    def _on_zoom_out(self, _event: tk.Event) -> None:
        if self.df.empty:
            return
        self.visible_count = min(len(self.df), self.visible_count + self.zoom_step)
        self._render()

    def _on_page_left(self, _event: tk.Event) -> None:
        if self.df.empty:
            return
        step = max(1, self.visible_count // 2)
        self.end_pos = max(self.visible_count, self.end_pos - step)
        self._render()

    def _on_page_right(self, _event: tk.Event) -> None:
        if self.df.empty:
            return
        step = max(1, self.visible_count // 2)
        self.end_pos = min(len(self.df), self.end_pos + step)
        self._render()

    def _render(self) -> None:
        self.ax.clear()
        if self.df.empty:
            self.status_var.set(f"{self.stock_code} | no kline data")
            self.ax.set_title("No data")
            self.canvas.draw_idle()
            return

        self.end_pos = min(max(self.visible_count, self.end_pos), len(self.df))
        start = max(0, self.end_pos - self.visible_count)
        view = self.df.iloc[start:self.end_pos]

        x_values = list(range(len(view)))
        candle_width = 0.65

        for x, row in zip(x_values, view.itertuples(index=False), strict=False):
            open_price = float(row.Open)
            high_price = float(row.High)
            low_price = float(row.Low)
            close_price = float(row.Close)
            color = "#d62728" if close_price >= open_price else "#2ca02c"

            self.ax.plot([x, x], [low_price, high_price], color=color, linewidth=1)
            body_bottom = min(open_price, close_price)
            body_height = max(abs(close_price - open_price), 0.001)
            body = Rectangle(
                (x - candle_width / 2, body_bottom),
                candle_width,
                body_height,
                facecolor=color,
                edgecolor=color,
                linewidth=1,
            )
            self.ax.add_patch(body)

        tick_count = min(8, len(view))
        if tick_count > 1:
            step = max(1, len(view) // (tick_count - 1))
            tick_idx = list(range(0, len(view), step))
            if tick_idx[-1] != len(view) - 1:
                tick_idx.append(len(view) - 1)
        else:
            tick_idx = [0]

        labels = [view.index[i].strftime("%Y-%m-%d") for i in tick_idx]
        self.ax.set_xticks(tick_idx)
        self.ax.set_xticklabels(labels, rotation=25, ha="right")

        if self.title_font is not None:
            self.ax.set_title(
                f"{self.stock_code} {self.stock_name} | Front Adjusted 1D",
                fontproperties=self.title_font,
            )
        else:
            self.ax.set_title(f"{self.stock_code} {self.stock_name} | Front Adjusted 1D")
        self.ax.grid(alpha=0.2)
        self.ax.set_xlim(-1, len(view))

        start_date = view.index[0].strftime("%Y-%m-%d")
        end_date = view.index[-1].strftime("%Y-%m-%d")
        self.status_var.set(
            f"Range: {start_date} ~ {end_date} | Bars: {len(view)} | Total: {len(self.df)} | "
            "Up/Down zoom, Left/Right page"
        )

        self.canvas.draw_idle()
