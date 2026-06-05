from __future__ import annotations

import os
import tkinter as tk
from tkinter import ttk, messagebox

from stock_repo import load_stock_list


class StockListApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("TDX Stock List")
        self.root.geometry("900x620")

        self.data_dir = os.path.join(os.path.dirname(__file__), "data")
        self.df = None

        self._build_ui()
        self.refresh_data()

    def _build_ui(self) -> None:
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill=tk.X)

        ttk.Label(top, text="Search (Code/Name):").pack(side=tk.LEFT)

        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(top, textvariable=self.search_var, width=40)
        search_entry.pack(side=tk.LEFT, padx=8)
        search_entry.bind("<KeyRelease>", lambda _e: self.render_table())

        ttk.Button(top, text="Refresh", command=self.refresh_data).pack(side=tk.LEFT)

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

        y_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=y_scroll.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        bottom = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        bottom.pack(fill=tk.X)

        self.status_var = tk.StringVar(value="")
        ttk.Label(bottom, textvariable=self.status_var).pack(side=tk.LEFT)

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

    def _on_row_select(self, _event: tk.Event) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        if len(values) != 2:
            return
        self.status_var.set(f"Selected: {values[0]} | {values[1]}")


def main() -> None:
    root = tk.Tk()
    app = StockListApp(root)
    # Keep reference to avoid potential GC in some tkinter environments.
    _ = app
    root.mainloop()


if __name__ == "__main__":
    main()

