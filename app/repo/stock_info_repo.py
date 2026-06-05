from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from tqcenter import tq


HS_STOCK_KIND_MAP = {
    "0": "指数",
    "1": "A股主板",
    "2": "北证A股",
    "3": "创业板",
    "4": "科创板",
    "5": "B股",
    "6": "债券",
    "7": "基金",
    "8": "权证",
    "9": "其它",
    "10": "非沪深京品种",
}

FLAG_FIELDS = {
    "BelongHS300",
    "BelongHasKQZ",
    "BelongRZRQ",
    "BelongHSGT",
    "IsHKGP",
    "IsQH",
    "IsQQ",
    "IsSTGP",
    "IsQuitGP",
    "TodayDRFlag",
    "IsT0Fund",
    "IsZCZGP",
    "IsKzz",
}

DATE_FIELDS = {
    "J_start",
    "HqDate",
    "ReportDate",
    "RecentGGJYDate",
    "RecentHGDate",
    "RecentIncentDate",
    "NoticeDate_Recent",
    "RecentReleaseDate",
    "RecentDZDate",
    "ZTDate_Recent",
    "DTDate_Recent",
    "TopDate_Recent",
    "StopJYDate_Recent",
}

SECTION_FIELDS: Dict[str, List[Tuple[str, str]]] = {
    "基础信息": [
        ("Name", "证券名称"),
        ("MainBusiness", "主营构成"),
        ("Unit", "交易单位"),
        ("VolBase", "量比基量"),
        ("MinPrice", "最小价格变动"),
        ("XsFlag", "价格小数位"),
        ("DelayMin", "延时分钟数"),
        ("Fz", "开收市时间"),
        ("J_start", "上市日期"),
        ("tdx_dyname", "通达信地域"),
        ("rs_hyname", "通达信行业"),
        ("blockzscode", "行业板块指数代码"),
    ],
    "市场属性": [
        ("BelongHS300", "沪深300"),
        ("BelongHasKQZ", "含可转债"),
        ("BelongRZRQ", "融资融券标的"),
        ("BelongHSGT", "沪深股通"),
        ("IsHKGP", "港股"),
        ("IsQH", "期货"),
        ("IsQQ", "期权"),
        ("IsSTGP", "ST股票"),
        ("IsQuitGP", "退市整理"),
        ("TodayDRFlag", "当日除权除息"),
        ("HSStockKind", "沪深京品种类型"),
        ("IsT0Fund", "T+0基金"),
        ("IsZCZGP", "注册制A股"),
        ("IsKzz", "可转债"),
        ("Kzz_HSCode", "可转债正股代码"),
    ],
    "股本与财务": [
        ("ActiveCapital", "流通股本(万股)"),
        ("J_zgb", "总股本(万股)"),
        ("J_zzc", "总资产(万元)"),
        ("J_ldzc", "流动资产(万元)"),
        ("J_gdzc", "固定资产(万元)"),
        ("J_wxzc", "无形资产(万元)"),
        ("J_ldfz", "流动负债(万元)"),
        ("J_cqfz", "少数股东权益(万元)"),
        ("J_zbgjj", "资本公积金(万元)"),
        ("J_jzc", "净资产(万元)"),
        ("J_yysy", "营业收入(万元)"),
        ("J_yycb", "营业成本(万元)"),
        ("J_yszk", "应收账款(万元)"),
        ("J_yyly", "营业利润(万元)"),
        ("J_tzsy", "投资收益(万元)"),
        ("J_jyxjl", "经营现金净流量(万元)"),
        ("J_zxjl", "总现金净流量(万元)"),
        ("J_ch", "存货(万元)"),
        ("J_lyze", "利润总额(万元)"),
        ("J_shly", "税后利润(万元)"),
        ("J_jly", "净利润(万元)"),
        ("J_wfply", "未分配利润(万元)"),
        ("J_jyl", "净资产收益率"),
        ("J_mgwfp", "每股未分配"),
        ("J_mgsy", "每股收益"),
        ("J_mgsy2", "季报每股收益"),
        ("J_mggjj", "每股公积金"),
        ("J_mgjzc", "每股净资产"),
        ("J_mgjzc2", "季报每股净资产"),
        ("J_gdqyb", "股东权益比"),
        ("J_gdrs", "股东人数"),
        ("FreeLtgb", "自由流通股本(万股)"),
        ("KfEarnMoney", "扣非净利润(万元)"),
        ("RDInputFee", "研发费用(万元)"),
        ("CashZJ", "货币资金(万元)"),
        ("PreReceiveZJ", "合同负债(万元)"),
        ("OtherQYJzc", "其它权益工具(万元)"),
        ("StaffNum", "员工人数"),
    ],
    "行情扩展": [
        ("HqDate", "行情日期"),
        ("fHSL", "换手率"),
        ("fLianB", "量比"),
        ("Wtb", "委比"),
        ("Zsz", "总市值(亿)"),
        ("Ltsz", "流通市值(亿)"),
        ("ZAF", "涨幅"),
        ("ZAFPre5", "5日涨幅"),
        ("ZAFPre10", "10日涨幅"),
        ("ZAFPre20", "20日涨幅"),
        ("ZAFPre60", "60日涨幅"),
        ("ZAFYear", "年初至今涨幅"),
        ("DynaPE", "动态市盈率"),
        ("MorePE", "市盈率"),
        ("StaticPE_TTM", "市盈率(TTM)"),
        ("DYRatio", "股息率"),
        ("PB_MRQ", "市净率(MRQ)"),
        ("HisHigh", "52周最高"),
        ("HisLow", "52周最低"),
        ("IPO_Price", "发行价"),
        ("BetaValue", "贝塔系数"),
    ],
    "近期事件": [
        ("ReportDate", "最近财报公告日"),
        ("NoticeDate_Recent", "最近业绩预告日"),
        ("RecentReleaseDate", "最近解禁日"),
        ("RecentHGDate", "最近回购预案日"),
        ("RecentIncentDate", "最近股权激励预案日"),
        ("RecentDZDate", "最近定增日"),
        ("ZTDate_Recent", "近2年最近涨停日"),
        ("DTDate_Recent", "近2年最近跌停日"),
        ("TopDate_Recent", "近2年最近龙虎榜日"),
        ("StopJYDate_Recent", "最近停牌日"),
    ],
}

CACHE_SUBDIR = "stock_basic_info"


def _is_empty_value(value: object) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and value.strip().lower() in {"", "none", "nan", "null", "--"}:
        return True
    if isinstance(value, (list, dict)) and len(value) == 0:
        return True
    return False


def _format_flag(value: object) -> str:
    text = str(value).strip().lower()
    if text in {"1", "true", "yes"}:
        return "是"
    if text in {"0", "false", "no"}:
        return "否"
    if _is_empty_value(value):
        return "--"
    return str(value)


def _format_yyyymmdd(text: str) -> str:
    if len(text) == 8 and text.isdigit():
        try:
            return datetime.strptime(text, "%Y%m%d").strftime("%Y-%m-%d")
        except ValueError:
            return text
    return text


def _format_fz(value: object) -> str:
    if isinstance(value, list):
        parts = [str(v).strip() for v in value if str(v).strip() and str(v).strip() != "0"]
        if len(parts) >= 4:
            slots = [
                f"{parts[0]}-{parts[1]}",
                f"{parts[2]}-{parts[3]}",
            ]
            if len(parts) >= 6:
                slots.append(f"{parts[4]}-{parts[5]}")
            if len(parts) >= 8:
                slots.append(f"{parts[6]}-{parts[7]}")
            return ", ".join([p for p in slots if p != "-"])
        return ", ".join(parts) if parts else "--"
    text = str(value).strip()
    return text if text else "--"


def _format_field_value(field: str, value: object) -> str:
    if field in FLAG_FIELDS:
        return _format_flag(value)
    if field == "HSStockKind":
        return HS_STOCK_KIND_MAP.get(str(value).strip(), str(value).strip() or "--")
    if field == "Fz":
        return _format_fz(value)
    if field in DATE_FIELDS:
        return _format_yyyymmdd(str(value).strip()) or "--"

    if _is_empty_value(value):
        return "--"
    return str(value).strip()


def _collect_all_fields() -> List[str]:
    fields: List[str] = []
    for section_items in SECTION_FIELDS.values():
        for field, _label in section_items:
            if field not in fields:
                fields.append(field)
    return fields


def get_stock_info_field_list() -> List[str]:
    # get_stock_info requires non-empty field_list.
    return [f for f in _collect_all_fields() if f.startswith("J_") or f in {
        "Name", "Unit", "VolBase", "MinPrice", "XsFlag", "Fz", "DelayMin", "QHVolBaseRate", "HKVolBaseRate",
        "BelongHS300", "BelongHasKQZ", "BelongRZRQ", "BelongHSGT", "IsHKGP", "IsQH", "IsQQ", "IsSTGP",
        "IsQuitGP", "TodayDRFlag", "HSStockKind", "ActiveCapital", "tdx_dyname", "rs_hyname", "blockzscode",
        "underly_setcode", "underly_code",
    }]


def get_more_info_field_list() -> List[str]:
    stock_fields = set(get_stock_info_field_list())
    return [f for f in _collect_all_fields() if f not in stock_fields]


def get_stock_info_cache_dir(data_dir: str | Path) -> Path:
    cache_dir = Path(data_dir) / CACHE_SUBDIR
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir


def get_stock_info_cache_path(data_dir: str | Path, stock_code: str) -> Path:
    safe_code = stock_code.replace(".", "_")
    return get_stock_info_cache_dir(data_dir) / f"{safe_code}_info.json"


def load_stock_full_info_cache_raw(data_dir: str | Path, stock_code: str) -> Dict:
    path = get_stock_info_cache_path(data_dir, stock_code)
    if not path.exists():
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        raw = payload.get("raw", {}) if isinstance(payload, dict) else {}
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def save_stock_full_info_cache_raw(data_dir: str | Path, stock_code: str, raw: Dict) -> None:
    if not isinstance(raw, dict) or not raw:
        return
    path = get_stock_info_cache_path(data_dir, stock_code)
    payload = {
        "stock_code": stock_code,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "raw": raw,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def merge_info_raw(cached_raw: Dict, latest_raw: Dict) -> Dict:
    merged = dict(cached_raw) if isinstance(cached_raw, dict) else {}
    if isinstance(latest_raw, dict):
        for key, value in latest_raw.items():
            if not _is_empty_value(value):
                merged[key] = value
            elif key not in merged:
                merged[key] = value
    return merged


def fetch_stock_full_info_raw(stock_code: str) -> Dict:
    stock_part = tq.get_stock_info(stock_code=stock_code, field_list=get_stock_info_field_list())
    more_part = tq.get_more_info(stock_code=stock_code, field_list=get_more_info_field_list())

    stock_part = stock_part if isinstance(stock_part, dict) else {}
    more_part = more_part if isinstance(more_part, dict) else {}

    merged = {}
    merged.update(stock_part)
    merged.update(more_part)
    return merged


def format_stock_info_sections(raw: Dict) -> Dict[str, List[Tuple[str, str]]]:
    if not isinstance(raw, dict):
        return {section: [] for section in SECTION_FIELDS}

    sections: Dict[str, List[Tuple[str, str]]] = {}
    for section, items in SECTION_FIELDS.items():
        rows: List[Tuple[str, str]] = []
        for field, label in items:
            rows.append((label, _format_field_value(field, raw.get(field, "--"))))
        sections[section] = rows
    return sections


def load_stock_full_info_sections_cached_incremental(
    stock_code: str,
    data_dir: str | Path,
) -> Dict[str, List[Tuple[str, str]]]:
    cached_raw = load_stock_full_info_cache_raw(data_dir, stock_code)
    latest_raw = fetch_stock_full_info_raw(stock_code)
    merged_raw = merge_info_raw(cached_raw, latest_raw)
    if merged_raw:
        save_stock_full_info_cache_raw(data_dir, stock_code, merged_raw)
    return format_stock_info_sections(merged_raw)


def prefetch_stock_full_info_for_all(
    stock_codes: List[str],
    data_dir: str | Path,
    progress_callback: Optional[Callable[[int, int, str, int, int], None]] = None,
) -> tuple[int, int]:
    total = len(stock_codes)
    ok_count = 0
    fail_count = 0

    for idx, stock_code in enumerate(stock_codes, start=1):
        try:
            load_stock_full_info_sections_cached_incremental(stock_code, data_dir)
            ok_count += 1
        except Exception:
            fail_count += 1

        if progress_callback is not None:
            progress_callback(idx, total, stock_code, ok_count, fail_count)

    return ok_count, fail_count


def load_stock_basic_info_sections(stock_code: str) -> Dict[str, List[Tuple[str, str]]]:
    # Compatibility API for existing callers/tests.
    raw = tq.get_stock_info(stock_code=stock_code, field_list=get_stock_info_field_list())
    raw = raw if isinstance(raw, dict) else {}
    return format_stock_info_sections(raw)

