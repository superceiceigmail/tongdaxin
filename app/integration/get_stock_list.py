from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Iterable

import pandas as pd
from tqcenter import tq


DEFAULT_MULTI_MARKETS = [
    "9",
    "10",
    "11",
    "12",
    "13",
    "14",
    "15",
    "16",
    "17",
    "18",
    "22",
    "23",
    "24",
    "25",
    "26",
    "27",
    "28",
    "30",
    "31",
    "32",
    "33",
    "34",
    "35",
    "36",
    "91",
]


def _normalize_code_name_rows(value: object) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    if not value:
        return rows

    for item in value:
        if isinstance(item, dict):
            code = str(item.get("Code", "")).strip()
            name = str(item.get("Name", "")).strip()
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            code = str(item[0]).strip()
            name = str(item[1]).strip()
        else:
            continue
        if code:
            rows.append((code, name))
    return rows


def fetch_and_save_stock_list(
    market: str = "5",
    markets: Iterable[str] | None = None,
    data_dir: str | os.PathLike[str] | None = None,
    manage_connection: bool = True,
) -> tuple[Path, Path]:
    """Fetch stock list from API and persist both code-only and code-name CSV files."""
    if manage_connection:
        tq.initialize(__file__)

    try:
        if markets is None:
            markets_to_fetch = [str(market)]
        else:
            markets_to_fetch = [str(m).strip() for m in markets if str(m).strip()]
            if not markets_to_fetch:
                markets_to_fetch = [str(market)]

        code_to_name: dict[str, str] = {}
        all_codes: list[str] = []

        for mk in markets_to_fetch:
            stock_list = tq.get_stock_list(mk)
            stock_list2 = tq.get_stock_list(mk, list_type=1)

            print(f'get_stock_list("{mk}") count =', len(stock_list) if stock_list else 0)
            print("sample =", stock_list[:5] if stock_list else stock_list)

            print(f'get_stock_list("{mk}", list_type=1) count =', len(stock_list2) if stock_list2 else 0)
            print("sample =", stock_list2[:5] if stock_list2 else stock_list2)

            for code in stock_list or []:
                code_text = str(code).strip()
                if code_text:
                    all_codes.append(code_text)
                    code_to_name.setdefault(code_text, "")

            for code, name in _normalize_code_name_rows(stock_list2):
                all_codes.append(code)
                if code not in code_to_name or not code_to_name[code]:
                    code_to_name[code] = name

        dedup_codes = list(dict.fromkeys(all_codes))
        stock_list = dedup_codes
        stock_list2 = [{"Code": code, "Name": code_to_name.get(code, "")} for code in dedup_codes]

        market_tag = "multi" if len(markets_to_fetch) > 1 else markets_to_fetch[0]

        if data_dir is None:
            project_root = Path(__file__).resolve().parents[2]
            save_dir = project_root / "data"
        else:
            save_dir = Path(data_dir)
        os.makedirs(save_dir, exist_ok=True)

        ts = time.strftime("%Y%m%d_%H%M%S")
        code_file = save_dir / f"a_share_codes_m{market_tag}_{ts}.csv"
        code_name_file = save_dir / f"a_share_codes_name_m{market_tag}_{ts}.csv"

        pd.DataFrame({"Code": stock_list if stock_list else []}).to_csv(
            code_file, index=False, encoding="utf-8-sig"
        )
        pd.DataFrame(stock_list2 if stock_list2 else [], columns=["Code", "Name"]).to_csv(
            code_name_file, index=False, encoding="utf-8-sig"
        )

        print("saved file =", str(code_file))
        print("saved file =", str(code_name_file))
        return code_file, code_name_file
    finally:
        # GUI flow keeps a shared TQ connection and should pass manage_connection=False.
        if manage_connection:
            tq.close()


def main() -> None:
    fetch_and_save_stock_list(market="5", data_dir=None, manage_connection=True)


if __name__ == "__main__":
    main()
