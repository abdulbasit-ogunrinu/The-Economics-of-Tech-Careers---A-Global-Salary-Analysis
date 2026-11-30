"""Quick structural inspection of the raw 2026 survey extract."""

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
    print("SHAPE", df.shape)
    show("NONMISSING", df.notna().sum())

    for col in ["WorkSetting", "Employment", "Role"]:
        show(col, df[col].value_counts(dropna=False))

    nigeria = df.loc[df["Country"].astype(str).str.contains("Niger", case=False, na=False), "Country"]
    show("NIGERIA COUNTRY LABELS", nigeria.value_counts())

    show(
        "COMPENSATION PERCENTILES",
        df["ConvertedCompYearly"].describe(percentiles=[0.001, 0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99, 0.999]),
    )
    show("LANGUAGE SAMPLES", df["LanguagesHaveWorkedWith"].dropna().head(5))

    paid = df[df["ConvertedCompYearly"].notna()]
    show("PAID WORKSETTING", paid["WorkSetting"].value_counts(dropna=False))
    show("PAID NIGERIA", paid.loc[paid["Country"].astype(str).str.contains("Niger", case=False, na=False), "Country"].value_counts())
    show("PAID EMPLOYMENT", paid["Employment"].value_counts(dropna=False).head(20))
    show("WORKEXP SAMPLE", paid["WorkExp"].dropna().head(20))


if __name__ == "__main__":
    main()
