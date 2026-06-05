from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional, Sequence

import pandas as pd

from tqcenter import tq


KLINE_FIELDS: Sequence[str] = ("Open", "High", "Low", "Close", "Volume", "Amount")
DEFAULT_START_TIME = "20000101"
CACHE_SUBDIR = "kline_daily_front"


def get_kline_cache_dir(data_dir: str | Path) -> Path:
    cache_dir = Path(data_dir) / CACHE_SUBDIR
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir


def get_kline_cache_path(data_dir: str | Path, stock_code: str) -> Path:
    safe_code = stock_code.replace(".", "_")
    return get_kline_cache_dir(data_dir) / f"{safe_code}_front_1d.csv"


def load_front_adjusted_daily_kline(
    stock_code: str,
    start_time: str = DEFAULT_START_TIME,
    end_time: str = "",
) -> pd.DataFrame:
    """Load front-adjusted daily kline and normalize to a single-symbol DataFrame."""
    data = tq.get_market_data(
        field_list=list(KLINE_FIELDS),
        stock_list=[stock_code],
        period="1d",
        start_time=start_time,
        end_time=end_time,
        count=-1,
        dividend_type="front",
        fill_data=True,
    )

    if not isinstance(data, dict) or not data:
        return pd.DataFrame(columns=list(KLINE_FIELDS))

    series_list = []
    for field in KLINE_FIELDS:
        field_df = data.get(field)
        if not isinstance(field_df, pd.DataFrame) or stock_code not in field_df.columns:
            series = pd.Series(dtype=float, name=field)
        else:
            series = pd.to_numeric(field_df[stock_code], errors="coerce")
            series.name = field
        series_list.append(series)

    result = pd.concat(series_list, axis=1)
    if result.empty:
        return result

    result.index = pd.to_datetime(result.index, errors="coerce")
    result = result[~result.index.isna()].copy()
    result = result.sort_index()
    result = result.dropna(subset=["Open", "High", "Low", "Close"], how="any")
    return result


def _empty_kline_frame() -> pd.DataFrame:
    return pd.DataFrame(columns=list(KLINE_FIELDS))


def _normalize_kline_df(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return _empty_kline_frame()

    normalized = df.copy()
    for field in KLINE_FIELDS:
        if field not in normalized.columns:
            normalized[field] = pd.NA

    normalized = normalized[list(KLINE_FIELDS)]
    normalized.index = pd.to_datetime(normalized.index, errors="coerce")
    normalized = normalized[~normalized.index.isna()].copy()
    normalized = normalized.sort_index()
    normalized = normalized[~normalized.index.duplicated(keep="last")]
    normalized = normalized.dropna(subset=["Open", "High", "Low", "Close"], how="any")
    return normalized


def load_kline_cache(data_dir: str | Path, stock_code: str) -> pd.DataFrame:
    cache_path = get_kline_cache_path(data_dir, stock_code)
    if not cache_path.exists():
        return _empty_kline_frame()

    cached = pd.read_csv(cache_path)
    if cached.empty:
        return _empty_kline_frame()

    if "Date" not in cached.columns:
        return _empty_kline_frame()

    cached = cached.set_index("Date")
    return _normalize_kline_df(cached)


def save_kline_cache(data_dir: str | Path, stock_code: str, df: pd.DataFrame) -> None:
    cache_path = get_kline_cache_path(data_dir, stock_code)
    to_save = _normalize_kline_df(df)
    if to_save.empty:
        return
    out = to_save.copy()
    out.index = out.index.strftime("%Y-%m-%d")
    out.index.name = "Date"
    out.to_csv(cache_path, encoding="utf-8-sig")


def merge_kline(base_df: pd.DataFrame, new_df: pd.DataFrame) -> pd.DataFrame:
    if base_df is None or base_df.empty:
        return _normalize_kline_df(new_df)
    if new_df is None or new_df.empty:
        return _normalize_kline_df(base_df)
    merged = pd.concat([base_df, new_df], axis=0)
    return _normalize_kline_df(merged)


def load_front_adjusted_daily_kline_cached_incremental(
    stock_code: str,
    data_dir: str | Path,
    start_time: str = DEFAULT_START_TIME,
    end_time: str = "",
) -> pd.DataFrame:
    cached = load_kline_cache(data_dir, stock_code)
    if cached.empty:
        fetch_start = start_time
    else:
        # Re-fetch from the last cached date to handle revised values and deduplicate.
        fetch_start = cached.index[-1].strftime("%Y%m%d")

    latest = load_front_adjusted_daily_kline(stock_code, start_time=fetch_start, end_time=end_time)
    merged = merge_kline(cached, latest)
    if not merged.empty:
        save_kline_cache(data_dir, stock_code, merged)
    return merged


def prefetch_front_adjusted_daily_kline_for_all(
    stock_codes: list[str],
    data_dir: str | Path,
    start_time: str = DEFAULT_START_TIME,
    end_time: str = "",
    progress_callback: Optional[Callable[[int, int, str, int, int], None]] = None,
) -> tuple[int, int]:
    total = len(stock_codes)
    ok_count = 0
    fail_count = 0

    for idx, stock_code in enumerate(stock_codes, start=1):
        try:
            load_front_adjusted_daily_kline_cached_incremental(
                stock_code=stock_code,
                data_dir=data_dir,
                start_time=start_time,
                end_time=end_time,
            )
            ok_count += 1
        except Exception:
            fail_count += 1

        if progress_callback is not None:
            progress_callback(idx, total, stock_code, ok_count, fail_count)

    return ok_count, fail_count


