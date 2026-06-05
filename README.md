# tongdaxin stock list GUI

This project pulls A-share stock list data via TDX and shows it in a desktop GUI.

## Files

- `get_stock_list.py`: fetches stock list and exports CSV files into `data/`.
- `stock_repo.py`: loads the latest exported CSV from `data/`.
- `stock_gui.py`: GUI home page showing stock `Code` and `Name`.
- `test_stock_repo.py`: tiny validation script for data loading.

## Quick Start (Windows PowerShell)

```powershell
Set-Location "C:\new_tdx64\PYPlugins\user"
python -m pip install -r requirements.txt
python get_stock_list.py
python stock_gui.py
```

## Verify Data Loader

```powershell
Set-Location "C:\new_tdx64\PYPlugins\user"
python test_stock_repo.py
```

If `data/` has no exported file, run `python get_stock_list.py` first.

