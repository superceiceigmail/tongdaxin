from __future__ import annotations

import os
import time
from pathlib import Path

import pandas as pd
from tqcenter import tq


def fetch_and_save_stock_list(
    market: str = "5",
    data_dir: str | os.PathLike[str] | None = None,
    manage_connection: bool = True,
) -> tuple[Path, Path]:
    """Fetch stock list from API and persist both code-only and code-name CSV files."""
    if manage_connection:
        tq.initialize(__file__)

    try:
        stock_list = tq.get_stock_list(market)
        stock_list2 = tq.get_stock_list(market, list_type=1)

        print(f'get_stock_list("{market}") count =', len(stock_list) if stock_list else 0)
        print("sample =", stock_list[:5] if stock_list else stock_list)

        print(f'get_stock_list("{market}", list_type=1) count =', len(stock_list2) if stock_list2 else 0)
        print("sample =", stock_list2[:5] if stock_list2 else stock_list2)

        if data_dir is None:
            project_root = Path(__file__).resolve().parents[2]
            save_dir = project_root / "data"
        else:
            save_dir = Path(data_dir)
        os.makedirs(save_dir, exist_ok=True)

        ts = time.strftime("%Y%m%d_%H%M%S")
        code_file = save_dir / f"a_share_codes_m{market}_{ts}.csv"
        code_name_file = save_dir / f"a_share_codes_name_m{market}_{ts}.csv"

        pd.DataFrame({"Code": stock_list if stock_list else []}).to_csv(
            code_file, index=False, encoding="utf-8-sig"
        )
        pd.DataFrame(stock_list2 if stock_list2 else []).to_csv(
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
