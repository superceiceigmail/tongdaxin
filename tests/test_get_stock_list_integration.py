from __future__ import annotations

import tempfile
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from app.integration.get_stock_list import fetch_and_save_stock_list


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp_dir:
        data_dir = Path(tmp_dir)

        with patch("app.integration.get_stock_list.tq.get_stock_list") as mocked_get:
            mocked_get.side_effect = [
                ["000001.SZ", "000002.SZ"],
                [
                    {"Code": "000001.SZ", "Name": "平安银行"},
                    {"Code": "000002.SZ", "Name": "万科A"},
                ],
            ]
            code_file, code_name_file = fetch_and_save_stock_list(
                market="5",
                data_dir=data_dir,
                manage_connection=False,
            )

        assert code_file.exists(), "Code-only CSV should be saved."
        assert code_name_file.exists(), "Code-name CSV should be saved."

        code_df = pd.read_csv(code_file, encoding="utf-8-sig")
        name_df = pd.read_csv(code_name_file, encoding="utf-8-sig")

        assert list(code_df.columns) == ["Code"]
        assert list(name_df.columns) == ["Code", "Name"]
        assert len(code_df) == 2
        assert len(name_df) == 2

    print("PASS")
    print("saved files ok")


if __name__ == "__main__":
    main()

