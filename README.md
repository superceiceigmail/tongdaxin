# tongdaxin stock list GUI

This project pulls A-share stock list data via TDX and shows it in a desktop GUI.

## Files

- `app/integration/get_stock_list.py`: fetches stock list and exports CSV files into `data/`.
- `app/repo/stock_repo.py`: loads the latest exported CSV from `data/`.
- `app/repo/kline_repo.py`: fetches/caches front-adjusted daily K-line data (`20000101` to now).
- `app/repo/stock_info_repo.py`: loads/merges `get_stock_info` + `get_more_info`, formats sections, and caches to local JSON.
- `app/gui/stock_gui.py`: GUI list page showing stock `Code` and `Name`.
- `app/gui/kline_window.py`: K-line detail window with keyboard zoom/page support.
- `tests/test_stock_repo.py`: tiny validation script for stock list loading.
- `tests/test_kline_repo.py`: tiny validation script for K-line DataFrame normalization.
- `tests/test_stock_info_repo.py`: tiny validation script for stock basic info formatting.
- `tests/test_get_stock_list_integration.py`: tiny validation script for stock list API export function.

## GUI Behavior

- Click a row in the stock table to open the symbol's front-adjusted daily K-line page.
- Data range is fixed to `2000-01-01` through current date.
- After first load, K-line is cached under `data/kline_daily_front/`; next open reads cache first, then pulls latest incremental data.
- `Fetch All Daily K` button performs bulk prefetch for all symbols and updates progress on the home page.
- `Fetch All Basic Info` button performs bulk prefetch/update for all symbols and stores data in `data/stock_basic_info/`.
- Both bulk buttons first refresh stock list from `get_stock_list` using configured multi-market categories (including 9/10/11/12/13/14/15/16/17/18/22/23/24/25/26/27/28/30/31/32/33/34/35/36/91), reducing missed new symbols.
- In K-line detail page, click `基本信息` to open a tabbed stock info dialog (cache-first, then update latest).
- Keyboard controls in K-line page:
  - `Up` / `Down`: zoom in / zoom out (change visible bar count)
  - `Left` / `Right`: page backward / forward

## Quick Start (Windows PowerShell)

```powershell
Set-Location "C:\new_tdx64\PYPlugins\user"
python -m pip install -r requirements.txt
python -m app.integration.get_stock_list
python -m app.gui.stock_gui
```

## Verify Data Loaders

```powershell
Set-Location "C:\new_tdx64\PYPlugins\user"
python -m tests.test_stock_repo
python -m tests.test_kline_repo
python -m tests.test_stock_info_repo
python -m tests.test_get_stock_list_integration
```

If `data/` has no exported file, run `python -m app.integration.get_stock_list` first.
