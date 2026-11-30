"""Inspect compensation outliers and the Nigerian subsample before setting filters."""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
COLS = [
    "ResponseId", "Country", "Currency", "Compensation", "ConvertedCompYearly",
    "Role", "WorkSetting", "WorkExp", "Employment", "Education",
    "LanguagesHaveWorkedWith",
]


def show(title: str, value) -> None:
    print(f"\n=== {title} ===")
    print(value.to_string())


def main() -> None:
    df = pd.read_csv(ROOT / "data/raw/survey_results_public_2026.csv", usecols=COLS, low_memory=False)
    pay = df[df["ConvertedCompYearly"].notna()].copy()

    show("THRESHOLD COUNTS", pd.Series({
        "comp_answer": len(pay),
        "below_1k": (pay["ConvertedCompYearly"] < 1000).sum(),
        "below_10k": (pay["ConvertedCompYearly"] < 10000).sum(),
        "above_500k": (pay["ConvertedCompYearly"] > 500000).sum(),
        "above_1m": (pay["ConvertedCompYearly"] > 1_000_000).sum(),
        "above_5m": (pay["ConvertedCompYearly"] > 5_000_000).sum(),
    }))

    view = ["Country", "Currency", "Compensation", "ConvertedCompYearly", "Role", "Employment"]
    show("LOWEST 15", pay.nsmallest(15, "ConvertedCompYearly")[view])
    show("HIGHEST 15", pay.nlargest(15, "ConvertedCompYearly")[view])

    nigeria = pay[pay["Country"] == "Nigeria"].copy()
    show("NIGERIA EMPLOYMENT", nigeria["Employment"].value_counts(dropna=False))
    show("NIGERIA ROLES", nigeria["Role"].value_counts(dropna=False))
    show("NIGERIA COMP", nigeria["ConvertedCompYearly"].describe(percentiles=[.1, .25, .5, .75, .9]))
    show("NIGERIA LOWEST 10", nigeria.nsmallest(10, "ConvertedCompYearly")[view])
    show("NIGERIA HIGHEST 10", nigeria.nlargest(10, "ConvertedCompYearly")[view])


if __name__ == "__main__":
    main()
