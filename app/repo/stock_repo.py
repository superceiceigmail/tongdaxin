from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Optional

import pandas as pd


NAME_FILE_PATTERN = re.compile(r"^a_share_codes_name_m[0-9A-Za-z_-]+_(\d{8})_(\d{6})\.csv$")


def _timestamp_key(file_path: Path) -> tuple[str, str]:
    match = NAME_FILE_PATTERN.match(file_path.name)
    if not match:
        return ("", "")
    return match.group(1), match.group(2)


def find_latest_name_csv(data_dir: str | os.PathLike[str]) -> Optional[Path]:
    root = Path(data_dir)
    if not root.exists():
        return None

    candidates = [p for p in root.glob("a_share_codes_name_m*_*.csv") if p.is_file()]
    if not candidates:
        return None

    # Prefer filename timestamps from exporter; fallback to mtime when filename doesn't match.
    with_ts = [p for p in candidates if NAME_FILE_PATTERN.match(p.name)]
    if with_ts:
        return max(with_ts, key=_timestamp_key)
    return max(candidates, key=lambda p: p.stat().st_mtime)


def load_stock_list(data_dir: str | os.PathLike[str]) -> tuple[pd.DataFrame, Optional[Path]]:
    root = Path(data_dir)
    if not root.exists():
        return pd.DataFrame(columns=["Code", "Name"]), None

    candidates = [p for p in root.glob("a_share_codes_name_m*_*.csv") if p.is_file()]
    if not candidates:
        return pd.DataFrame(columns=["Code", "Name"]), None

    with_ts = [p for p in candidates if NAME_FILE_PATTERN.match(p.name)]
    ordered = sorted(with_ts, key=_timestamp_key, reverse=True) if with_ts else sorted(
        candidates, key=lambda p: p.stat().st_mtime, reverse=True
    )

    for csv_path in ordered:
        try:
            df = pd.read_csv(csv_path, encoding="utf-8-sig")
        except (pd.errors.EmptyDataError, pd.errors.ParserError):
            continue

        # Normalize potential column variants.
        col_map = {c.lower(): c for c in df.columns}
        code_col = col_map.get("code")
        name_col = col_map.get("name")

        if code_col is None:
            continue
        if name_col is None:
            df["Name"] = ""
            name_col = "Name"

        normalized = df[[code_col, name_col]].copy()
        normalized.columns = ["Code", "Name"]
        normalized["Code"] = normalized["Code"].astype(str)
        normalized["Name"] = normalized["Name"].astype(str)
        return normalized, csv_path

    return pd.DataFrame(columns=["Code", "Name"]), None


