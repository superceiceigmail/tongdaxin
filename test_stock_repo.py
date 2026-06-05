from __future__ import annotations

import os

from stock_repo import load_stock_list


def main() -> None:
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    df, source = load_stock_list(data_dir)

    assert source is not None, "No stock list CSV found under data/."
    assert "Code" in df.columns, "Code column missing."
    assert "Name" in df.columns, "Name column missing."
    assert len(df) > 0, "Stock list is empty."

    print("PASS")
    print("source =", source)
    print("rows =", len(df))
    print("sample =", df.head(5).to_dict(orient="records"))


if __name__ == "__main__":
    main()

