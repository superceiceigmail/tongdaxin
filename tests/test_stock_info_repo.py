from __future__ import annotations

import tempfile
from pathlib import Path
from unittest.mock import patch

from app.repo.stock_info_repo import (
    get_stock_info_cache_path,
    get_stock_info_field_list,
    load_stock_basic_info_sections,
    load_stock_full_info_sections_cached_incremental,
)


def _mock_stock_info() -> dict:
    return {
        "Name": "平安银行",
        "Unit": "100",
        "VolBase": "1",
        "MinPrice": "0.01",
        "XsFlag": "2",
        "DelayMin": "0",
        "Fz": ["0930", "1130", "1300", "1500", "0", "0", "0", "0"],
        "J_start": "19910403",
        "tdx_dyname": "深圳",
        "rs_hyname": "银行",
        "BelongHS300": "1",
        "BelongHasKQZ": "0",
        "BelongRZRQ": "1",
        "BelongHSGT": "1",
        "IsHKGP": "0",
        "IsQH": "0",
        "IsQQ": "0",
        "IsSTGP": "0",
        "IsQuitGP": "0",
        "TodayDRFlag": "0",
        "HSStockKind": "1",
        "ActiveCapital": "10000",
        "J_zgb": "12000",
        "J_mgsy": "0.95",
        "J_mgsy2": "0.21",
        "J_mgjzc": "18.5",
        "J_jzc": "1800000",
        "J_yysy": "200000",
        "J_jly": "50000",
        "J_jyl": "10.2",
        "J_gdrs": "123456",
        "J_yszk": "90000",
    }


def _mock_more_info() -> dict:
    return {
        "MainBusiness": "银行金融服务",
        "HqDate": "20260605",
        "Zsz": "4500",
        "Ltsz": "3200",
        "DynaPE": "9.6",
        "StaticPE_TTM": "8.8",
        "ReportDate": "20260430",
    }


def main() -> None:
    fields = get_stock_info_field_list()
    assert fields, "Field list should not be empty."

    with patch("app.repo.stock_info_repo.tq.get_stock_info", return_value=_mock_stock_info()) as mocked:
        sections = load_stock_basic_info_sections("000001.SZ")

    assert mocked.called, "get_stock_info was not called."
    assert mocked.call_args.kwargs["field_list"], "field_list passed to get_stock_info should not be empty."
    assert "基础信息" in sections and sections["基础信息"], "Basic section should not be empty."

    flattened = {k: v for group in sections.values() for k, v in group}
    assert flattened["证券名称"] == "平安银行"
    assert flattened["上市日期"] == "1991-04-03"
    assert flattened["沪深300"] == "是"
    assert flattened["含可转债"] == "否"
    assert flattened["应收账款(万元)"] == "90000"

    with tempfile.TemporaryDirectory() as tmp_dir:
        data_dir = Path(tmp_dir)
        with patch("app.repo.stock_info_repo.tq.get_stock_info", return_value=_mock_stock_info()) as mocked_si:
            with patch("app.repo.stock_info_repo.tq.get_more_info", return_value=_mock_more_info()) as mocked_mi:
                merged_sections = load_stock_full_info_sections_cached_incremental("000001.SZ", data_dir=data_dir)

        assert mocked_si.called and mocked_mi.called, "Both stock_info and more_info should be called."
        merged_flattened = {k: v for group in merged_sections.values() for k, v in group}
        assert merged_flattened["主营构成"] == "银行金融服务"
        assert merged_flattened["动态市盈率"] == "9.6"
        assert merged_flattened["最近财报公告日"] == "2026-04-30"

        cache_path = get_stock_info_cache_path(data_dir, "000001.SZ")
        assert cache_path.exists(), "Stock info cache file should be created."

    print("PASS")
    print("sections =", list(sections.keys()))


if __name__ == "__main__":
    main()
