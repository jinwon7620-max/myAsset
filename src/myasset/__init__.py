from pathlib import Path

import pandas as pd

from myasset.loaders import load_all

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"


def print_monthly_summary(tx: pd.DataFrame) -> None:
    is_saving = tx["description"].str.contains("적금")
    is_card = tx["kind"].str.contains("카드대금")

    tx = tx[~is_card].assign(month=tx["date"].dt.strftime("%Y-%m"), 
                   저축액=tx["amount"].where(is_saving, 0))

    summary = tx.groupby("month").agg(
        수입=("amount", lambda s: s[s > 0].sum()),
        지출=("amount", lambda s: -s[s < 0].sum()),
        저축=("저축액", lambda s:-s[s < 0].sum())
    )
    summary["지출"] = summary["지출"] - summary["저축"]
    summary["순증감"] = summary["수입"] - summary["지출"]
    print(summary.map(lambda v: f"{v:>12,}").to_string())


def main() -> None:
    print(f"원본 폴더: {RAW_DIR}")
    tx = load_all(RAW_DIR)
    if tx.empty:
        print("읽을 거래가 없습니다. data/raw/ 에 파일을 넣어주세요.")
        return

    print(f"\n총 {len(tx)}건 ({tx['date'].min():%Y-%m-%d} ~ {tx['date'].max():%Y-%m-%d})")
    print(tx["source"].value_counts().to_string())

    print("\n[표준 형식 미리보기]")
    print(tx.head(10).to_string(index=False))

    print("\n[월별 요약]")
    print_monthly_summary(tx)
