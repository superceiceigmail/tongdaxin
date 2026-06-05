from __future__ import annotations

import os
from pathlib import Path
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from app.gui.kline_window import KLineWindow
from app.integration.get_stock_list import DEFAULT_MULTI_MARKETS, fetch_and_save_stock_list
from app.repo.kline_repo import (
    load_front_adjusted_daily_kline_cached_incremental,
    prefetch_front_adjusted_daily_kline_for_all,
)
from app.repo.stock_info_repo import prefetch_stock_full_info_for_all
from app.repo.stock_repo import load_stock_list
from tqcenter import tq


class StockListApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("TDX Stock List")
        self.root.geometry("900x620")

        project_root = Path(__file__).resolve().parents[2]
        self.data_dir = os.path.join(project_root, "data")
        self.df = None
        self.bulk_fetch_running = False
        self.bulk_info_running = False

        self.tq_ready = False
        self._init_tq()

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.refresh_data()

    def _init_tq(self) -> None:
        try:
            tq.initialize(__file__)
            self.tq_ready = True
        except Exception as exc:  # pragma: no cover - GUI path
            self.tq_ready = False
            print(f"TQ init failed: {exc}")

    def _on_close(self) -> None:
        if self.tq_ready:
            try:
                tq.close()
            except Exception:
                pass
        self.root.destroy()

    def _build_ui(self) -> None:
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill=tk.X)

        ttk.Label(top, text="Search (Code/Name):").pack(side=tk.LEFT)

        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(top, textvariable=self.search_var, width=40)
        search_entry.pack(side=tk.LEFT, padx=8)
        search_entry.bind("<KeyRelease>", lambda _e: self.render_table())

        ttk.Button(top, text="Refresh", command=self.refresh_data).pack(side=tk.LEFT)
        self.bulk_fetch_btn = ttk.Button(top, text="Fetch All Daily K", command=self._on_bulk_fetch_click)
        self.bulk_fetch_btn.pack(side=tk.LEFT, padx=(8, 0))
        self.bulk_info_btn = ttk.Button(top, text="Fetch All Basic Info", command=self._on_bulk_info_fetch_click)
        self.bulk_info_btn.pack(side=tk.LEFT, padx=(8, 0))

        self.count_var = tk.StringVar(value="Rows: 0")
        ttk.Label(top, textvariable=self.count_var).pack(side=tk.RIGHT)

        table_frame = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        table_frame.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(table_frame, columns=("Code", "Name"), show="headings")
        self.tree.heading("Code", text="Code")
        self.tree.heading("Name", text="Name")
        self.tree.column("Code", width=180, anchor=tk.W)
        self.tree.column("Name", width=600, anchor=tk.W)
        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)
        self.tree.bind("<ButtonRelease-1>", self._on_row_open)

        y_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=y_scroll.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        bottom = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        bottom.pack(fill=tk.X)

        self.status_var = tk.StringVar(value="")
        ttk.Label(bottom, textvariable=self.status_var).pack(side=tk.LEFT)

        self.bulk_progress = ttk.Progressbar(bottom, orient=tk.HORIZONTAL, mode="determinate", length=280)
        self.bulk_progress.pack(side=tk.RIGHT)

    def _set_bulk_task_state(self, running: bool, task: str) -> None:
        if task == "kline":
            self.bulk_fetch_running = running
        elif task == "info":
            self.bulk_info_running = running

        any_running = self.bulk_fetch_running or self.bulk_info_running
        state = tk.DISABLED if any_running else tk.NORMAL
        self.bulk_fetch_btn.configure(state=state)
        self.bulk_info_btn.configure(state=state)

    def _apply_refreshed_stock_df(self, latest_df) -> None:
        self.df = latest_df
        self.render_table()

    def _refresh_stock_codes_before_bulk(self) -> list[str]:
        # Refresh symbol universe from API right before bulk jobs to avoid missing new listings.
        fetch_and_save_stock_list(
            market="5",
            markets=DEFAULT_MULTI_MARKETS,
            data_dir=self.data_dir,
            manage_connection=False,
        )
        latest_df, _source = load_stock_list(self.data_dir)
        if latest_df.empty:
            raise ValueError("Stock list refresh succeeded but no symbols were loaded.")

        self.root.after(0, lambda: self._apply_refreshed_stock_df(latest_df))
        return latest_df["Code"].astype(str).tolist()

    def _on_bulk_fetch_click(self) -> None:
        if self.bulk_fetch_running or self.bulk_info_running:
            return
        if not self.tq_ready:
            messagebox.showerror("TQ not ready", "TQ interface initialization failed. Please restart after TDX is ready.")
            return
        if self.df is None or self.df.empty:
            messagebox.showwarning("No symbols", "No stock list loaded.")
            return

        total = len(self.df["Code"].astype(str).tolist())
        if not messagebox.askyesno("Bulk fetch", f"Fetch front-adjusted daily K-line for {total} symbols?"):
            return

        self.bulk_progress.configure(mode="indeterminate")
        self.bulk_progress.start(10)
        self.status_var.set("Refreshing stock list from API before K-line bulk fetch...")
        self._set_bulk_task_state(True, task="kline")

        def worker() -> None:
            try:
                stock_codes = self._refresh_stock_codes_before_bulk()
            except Exception as exc:
                def fail_ui() -> None:
                    self.bulk_progress.stop()
                    self.bulk_progress.configure(mode="determinate", value=0)
                    self._set_bulk_task_state(False, task="kline")
                    self.status_var.set("Failed to refresh stock list before K-line fetch.")
                    messagebox.showerror("Stock list refresh error", str(exc))

                self.root.after(0, fail_ui)
                return

            total_count = len(stock_codes)

            def setup_progress_ui() -> None:
                self.bulk_progress.stop()
                self.bulk_progress.configure(mode="determinate", maximum=total_count, value=0)
                self.status_var.set(f"Bulk fetch started: 0/{total_count}")

            self.root.after(0, setup_progress_ui)

            def progress(done: int, all_count: int, code: str, ok_count: int, fail_count: int) -> None:
                def update_ui() -> None:
                    self.bulk_progress.configure(value=done)
                    self.status_var.set(
                        f"Bulk fetch {done}/{all_count} | OK: {ok_count} | FAIL: {fail_count} | Last: {code}"
                    )

                self.root.after(0, update_ui)

            ok_count, fail_count = prefetch_front_adjusted_daily_kline_for_all(
                stock_codes=stock_codes,
                data_dir=self.data_dir,
                start_time="20000101",
                end_time="",
                progress_callback=progress,
            )

            def done_ui() -> None:
                self._set_bulk_task_state(False, task="kline")
                self.status_var.set(f"Bulk fetch finished | OK: {ok_count} | FAIL: {fail_count}")

            self.root.after(0, done_ui)

        threading.Thread(target=worker, daemon=True).start()

    def _on_bulk_info_fetch_click(self) -> None:
        if self.bulk_fetch_running or self.bulk_info_running:
            return
        if not self.tq_ready:
            messagebox.showerror("TQ not ready", "TQ interface initialization failed. Please restart after TDX is ready.")
            return
        if self.df is None or self.df.empty:
            messagebox.showwarning("No symbols", "No stock list loaded.")
            return

        total = len(self.df["Code"].astype(str).tolist())
        if not messagebox.askyesno("Bulk fetch", f"Fetch stock basic info for {total} symbols?"):
            return

        self.bulk_progress.configure(mode="indeterminate")
        self.bulk_progress.start(10)
        self.status_var.set("Refreshing stock list from API before basic-info bulk fetch...")
        self._set_bulk_task_state(True, task="info")

        def worker() -> None:
            try:
                stock_codes = self._refresh_stock_codes_before_bulk()
            except Exception as exc:
                def fail_ui() -> None:
                    self.bulk_progress.stop()
                    self.bulk_progress.configure(mode="determinate", value=0)
                    self._set_bulk_task_state(False, task="info")
                    self.status_var.set("Failed to refresh stock list before basic-info fetch.")
                    messagebox.showerror("Stock list refresh error", str(exc))

                self.root.after(0, fail_ui)
                return

            total_count = len(stock_codes)

            def setup_progress_ui() -> None:
                self.bulk_progress.stop()
                self.bulk_progress.configure(mode="determinate", maximum=total_count, value=0)
                self.status_var.set(f"Basic info fetch started: 0/{total_count}")

            self.root.after(0, setup_progress_ui)

            def progress(done: int, all_count: int, code: str, ok_count: int, fail_count: int) -> None:
                def update_ui() -> None:
                    self.bulk_progress.configure(value=done)
                    self.status_var.set(
                        f"Basic info {done}/{all_count} | OK: {ok_count} | FAIL: {fail_count} | Last: {code}"
                    )

                self.root.after(0, update_ui)

            ok_count, fail_count = prefetch_stock_full_info_for_all(
                stock_codes=stock_codes,
                data_dir=self.data_dir,
                progress_callback=progress,
            )

            def done_ui() -> None:
                self._set_bulk_task_state(False, task="info")
                self.status_var.set(f"Basic info fetch finished | OK: {ok_count} | FAIL: {fail_count}")

            self.root.after(0, done_ui)

        threading.Thread(target=worker, daemon=True).start()

    def refresh_data(self) -> None:
        try:
            self.df, source_path = load_stock_list(self.data_dir)
        except Exception as exc:  # pragma: no cover - GUI path
            messagebox.showerror("Load error", str(exc))
            self.df = None
            self.status_var.set("Failed to load stock data.")
            self.count_var.set("Rows: 0")
            self.clear_table()
            return

        if source_path is None:
            self.status_var.set("No data file found in data/. Run get_stock_list.py first.")
        else:
            self.status_var.set(f"Loaded: {source_path.name}")

        self.render_table()

    def clear_table(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

    def render_table(self) -> None:
        self.clear_table()
        if self.df is None or self.df.empty:
            self.count_var.set("Rows: 0")
            return

        keyword = self.search_var.get().strip().lower()
        rows = self.df
        if keyword:
            mask = rows["Code"].str.lower().str.contains(keyword) | rows["Name"].str.lower().str.contains(keyword)
            rows = rows[mask]

        for row in rows.itertuples(index=False):
            self.tree.insert("", tk.END, values=(row.Code, row.Name))

        self.count_var.set(f"Rows: {len(rows)}")

    def _selected_code_name(self) -> tuple[str, str] | None:
        selected = self.tree.selection()
        if not selected:
            return None
        values = self.tree.item(selected[0], "values")
        if len(values) != 2:
            return None
        return str(values[0]), str(values[1])

    def _on_row_select(self, _event: tk.Event) -> None:
        selected = self._selected_code_name()
        if selected is None:
            return
        code, name = selected
        self.status_var.set(f"Selected: {code} | {name}")

    def _on_row_open(self, _event: tk.Event) -> None:
        selected = self._selected_code_name()
        if selected is None:
            return
        code, name = selected

        if not self.tq_ready:
            messagebox.showerror("TQ not ready", "TQ interface initialization failed. Please restart after TDX is ready.")
            return

        self.status_var.set(f"Loading K-line: {code} ...")
        self._load_kline_async(code, name)

    def _load_kline_async(self, code: str, name: str) -> None:
        def worker() -> None:
            try:
                kline_df = load_front_adjusted_daily_kline_cached_incremental(
                    code,
                    data_dir=self.data_dir,
                    start_time="20000101",
                    end_time="",
                )
            except Exception as exc:  # pragma: no cover - GUI path
                self.root.after(0, lambda: messagebox.showerror("K-line load error", str(exc)))
                self.root.after(0, lambda: self.status_var.set(f"Failed to load K-line: {code}"))
                return

            def show_window() -> None:
                if kline_df.empty:
                    messagebox.showwarning("No K-line data", f"No daily K-line data found for {code}.")
                    self.status_var.set(f"No K-line data: {code}")
                    return
                KLineWindow(self.root, code, name, kline_df, data_dir=self.data_dir)
                self.status_var.set(f"Opened K-line: {code} | {name}")

            self.root.after(0, show_window)

        threading.Thread(target=worker, daemon=True).start()


def main() -> None:
    root = tk.Tk()
    app = StockListApp(root)
    # Keep reference to avoid potential GC in some tkinter environments.
    _ = app
    root.mainloop()


if __name__ == "__main__":
    main()

