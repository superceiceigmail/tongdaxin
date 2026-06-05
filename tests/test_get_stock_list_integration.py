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

        with patch("app.integration.get_stock_list.tq.get_stock_list") as mocked_get_multi:
            mocked_get_multi.side_effect = [
                ["000001.SZ", "000002.SZ"],
                [
                    {"Code": "000001.SZ", "Name": "平安银行"},
                    {"Code": "000002.SZ", "Name": "万科A"},
                ],
                ["000002.SZ", "000300.SH"],
                [
                    {"Code": "000300.SH", "Name": "沪深300"},
                    {"Code": "000002.SZ", "Name": ""},
                ],
            ]
            code_file2, code_name_file2 = fetch_and_save_stock_list(
                market="5",
                markets=["5", "23"],
                data_dir=data_dir,
                manage_connection=False,
            )

        code_df2 = pd.read_csv(code_file2, encoding="utf-8-sig")
        name_df2 = pd.read_csv(code_name_file2, encoding="utf-8-sig")

        assert set(code_df2["Code"].tolist()) == {"000001.SZ", "000002.SZ", "000300.SH"}
        assert len(code_df2) == 3
        assert len(name_df2) == 3
        merged = {row["Code"]: row["Name"] for _, row in name_df2.iterrows()}
        assert merged["000002.SZ"] == "万科A"
        assert merged["000300.SH"] == "沪深300"

        with patch("app.integration.get_stock_list.tq.get_stock_list") as mocked_get_empty:
            mocked_get_empty.side_effect = [[], []]
            _code_file3, code_name_file3 = fetch_and_save_stock_list(
                market="91",
                data_dir=data_dir,
                manage_connection=False,
            )

        empty_name_df = pd.read_csv(code_name_file3, encoding="utf-8-sig")
        assert list(empty_name_df.columns) == ["Code", "Name"]
        assert empty_name_df.empty

    print("PASS")
    print("saved files ok")


if __name__ == "__main__":
    main()

