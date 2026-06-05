import os
import time

import pandas as pd
from tqcenter import tq


def main() -> None:
    tq.initialize(__file__)
    try:
        market = "5"  # all A shares

        stock_list = tq.get_stock_list(market)
        stock_list2 = tq.get_stock_list(market, list_type=1)

        print(f'get_stock_list("{market}") count =', len(stock_list) if stock_list else 0)
        print("sample =", stock_list[:5] if stock_list else stock_list)

        print(f'get_stock_list("{market}", list_type=1) count =', len(stock_list2) if stock_list2 else 0)
        print("sample =", stock_list2[:5] if stock_list2 else stock_list2)

        data_dir = os.path.join(os.path.dirname(__file__), "data")
        os.makedirs(data_dir, exist_ok=True)
        ts = time.strftime("%Y%m%d_%H%M%S")

        code_file = os.path.join(data_dir, f"a_share_codes_m{market}_{ts}.csv")
        code_name_file = os.path.join(data_dir, f"a_share_codes_name_m{market}_{ts}.csv")

        pd.DataFrame({"Code": stock_list if stock_list else []}).to_csv(
            code_file, index=False, encoding="utf-8-sig"
        )
        pd.DataFrame(stock_list2 if stock_list2 else []).to_csv(
            code_name_file, index=False, encoding="utf-8-sig"
        )

        print("saved file =", code_file)
        print("saved file =", code_name_file)
    finally:
        # Ensure connection is closed if any step fails midway.
        tq.close()


if __name__ == "__main__":
    main()

