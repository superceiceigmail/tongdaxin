from __future__ import annotations

import tempfile
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from app.repo.kline_repo import (
    get_kline_cache_path,
    load_front_adjusted_daily_kline,
    load_front_adjusted_daily_kline_cached_incremental,
)


def _mock_market_data() -> dict:
    idx = pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"])
    cols = ["688318.SH"]
    return {
        "Open": pd.DataFrame([[10.0], [10.2], [10.1]], index=idx, columns=cols),
        "High": pd.DataFrame([[10.3], [10.5], [10.4]], index=idx, columns=cols),
        "Low": pd.DataFrame([[9.9], [10.0], [9.8]], index=idx, columns=cols),
        "Close": pd.DataFrame([[10.1], [10.1], [10.3]], index=idx, columns=cols),
        "Volume": pd.DataFrame([[1000], [1200], [1500]], index=idx, columns=cols),
        "Amount": pd.DataFrame([[10000], [12100], [15400]], index=idx, columns=cols),
    }


def _mock_market_data_by_dates(stock_code: str, dates: list[str], base: float) -> dict:
    idx = pd.to_datetime(dates)
    cols = [stock_code]
    return {
        "Open": pd.DataFrame([[base + i * 0.1] for i in range(len(idx))], index=idx, columns=cols),
        "High": pd.DataFrame([[base + 0.2 + i * 0.1] for i in range(len(idx))], index=idx, columns=cols),
        "Low": pd.DataFrame([[base - 0.2 + i * 0.1] for i in range(len(idx))], index=idx, columns=cols),
        "Close": pd.DataFrame([[base + 0.05 + i * 0.1] for i in range(len(idx))], index=idx, columns=cols),
        "Volume": pd.DataFrame([[1000 + i] for i in range(len(idx))], index=idx, columns=cols),
        "Amount": pd.DataFrame([[10000 + i] for i in range(len(idx))], index=idx, columns=cols),
    }


def main() -> None:
    with patch("app.repo.kline_repo.tq.get_market_data", return_value=_mock_market_data()) as mocked:
        df = load_front_adjusted_daily_kline("688318.SH", start_time="20000101", end_time="")

    assert mocked.called, "get_market_data was not called."
    assert not df.empty, "K-line DataFrame should not be empty."
    assert list(df.columns) == ["Open", "High", "Low", "Close", "Volume", "Amount"]
    assert isinstance(df.index, pd.DatetimeIndex), "Index should be datetime index."
    assert df.index.is_monotonic_increasing, "K-line should be sorted by time."

    stock_code = "688318.SH"
    with tempfile.TemporaryDirectory() as tmp_dir:
        data_dir = Path(tmp_dir)

        def fake_get_market_data(*_args, **kwargs):
            start_time = kwargs.get("start_time", "")
            if start_time == "20000101":
                return _mock_market_data_by_dates(stock_code, ["2024-01-02", "2024-01-03"], base=10.0)
            if start_time == "20240103":
                return _mock_market_data_by_dates(stock_code, ["2024-01-03", "2024-01-04"], base=20.0)
            return {}

        with patch("app.repo.kline_repo.tq.get_market_data", side_effect=fake_get_market_data) as mocked_cached:
            first = load_front_adjusted_daily_kline_cached_incremental(stock_code, data_dir=data_dir)
            second = load_front_adjusted_daily_kline_cached_incremental(stock_code, data_dir=data_dir)

        assert mocked_cached.call_count == 2, "Incremental loader should call API once per open."
        assert len(first) == 2, "First load should save initial data."
        assert len(second) == 3, "Second load should merge incremental data with deduplication."
        assert second.index[-1].strftime("%Y-%m-%d") == "2024-01-04"

        cache_path = get_kline_cache_path(data_dir, stock_code)
        assert cache_path.exists(), "Cache file should be created after incremental load."

    print("PASS")
    print("rows =", len(df))
    print("range =", df.index[0].strftime("%Y-%m-%d"), "~", df.index[-1].strftime("%Y-%m-%d"))


if __name__ == "__main__":
    main()

