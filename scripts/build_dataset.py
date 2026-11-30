"""Build the analysis-ready salary dataset from the Stack Overflow 2026 survey.

Every exclusion is counted and written to data/clean/cleaning_log.csv so that the
cleaning decisions can be audited. The rules are deliberately simple and uniform:

  * positive numeric converted annual compensation in USD;
  * USD 1,000 <= compensation <= USD 1,000,000 (implausible entries removed);
  * employed or self-employed/freelance respondents only;
  * student and retired roles removed;
  * country and currency reported (Stack Overflow's own compensation rule).

The lower bound removes obvious unit errors (monthly figures and "1" placeholders),
especially in lower-income countries. A sensitivity analysis in analyze.py re-runs the
Nigeria comparison with a USD 100 floor so the effect of this choice is visible.

Usage: python scripts/build_dataset.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
TABLES = ROOT / "outputs" / "tables"

SOURCE = "Stack Overflow Developer Survey 2026 public response data (ODbL 1.0)"

KEEP_COLS = [
    "ResponseId", "Country", "Currency", "Compensation", "ConvertedCompYearly",
    "Role", "WorkSetting", "WorkExp", "Employment", "Education",
    "LanguagesHaveWorkedWith", "Age", "Gender", "OrgSize",
]

EMPLOYED = {
    "Employed",
    "Independent contractor, freelancer, or self-employed",
}
EXCLUDED_ROLES = {"Student", "Retired"}

WORK_SETTING_MAP = {
    "Remote": "Fully remote",
    "Hybrid (some remote, leans heavy to in-person)": "Hybrid",
    "Hybrid (some in-person, leans heavy to flexibility)": "Hybrid",
    "In-person": "On-site",
    "Your choice (very flexible, you can come in when you want or just as needed)": "Flexible (own choice)",
}

FOCUS_ROLES = {
    "Data scientist": "Data Scientist",
    "Data or business analyst": "Data Analyst",
    "Data engineer": "Data Engineer",
    "AI/ML engineer": "AI/ML Engineer",
    "Developer, back-end": "Back-end Developer",
    "Developer, front-end": "Front-end Developer",
    "Developer, full-stack": "Full-stack Developer",
    "DevOps engineer or professional": "DevOps Engineer",
    "Software engineer": "Software Engineer",
    "Engineering manager": "Engineering Manager",
}

COUNTRY_TO_ISO3 = {
    "Nigeria": "NGA",
    "United States of America": "USA",
    "United Kingdom of Great Britain and Northern Ireland": "GBR",
    "Germany": "DEU",
    "India": "IND",
    "Canada": "CAN",
}

COMP_FLOOR = 1_000.0
COMP_CEILING = 1_000_000.0

# Published by Stack Overflow at https://survey.stackoverflow.co/2026/work/data/compensation
OFFICIAL_ROLE_MEDIANS = {
    "Engineering manager": (378, 133263),
    "Senior executive (C-suite, VP, etc.)": (176, 131498),
    "Cloud infrastructure engineer": (129, 110000),
    "Architect, software or solutions": (1023, 102355),
    "Solutions engineer, implementation engineer, or forward-deployed engineer": (144, 101710),
    "Software engineer": (105, 101218),
    "AI/ML engineer": (194, 95337),
    "Founder or entrepreneur": (111, 94012),
    "Data scientist": (155, 90982),
    "Data engineer": (233, 90000),
    "Developer, back-end": (1922, 85296),
    "Developer, embedded applications or devices": (412, 85296),
    "DevOps engineer or professional": (307, 85096),
    "Developer, mobile": (346, 84277),
    "Developer, desktop or enterprise applications": (559, 80000),
    "Developer, full-stack": (3761, 79610),
    "Developer, game or graphics": (108, 77002),
    "Developer, front-end": (441, 70320),
    "Data or business analyst": (119, 67161),
    "Academic researcher": (253, 61413),
    "System administrator": (122, 55230),
    "Other": (106, 51000),
}


def band(years: float) -> str | float:
    if pd.isna(years) or years < 0:
        return np.nan
    if years <= 2:
        return "0-2 years"
    if years <= 5:
        return "3-5 years"
    if years <= 10:
        return "6-10 years"
    if years <= 15:
        return "11-15 years"
    return "16+ years"


def main() -> None:
    CLEAN.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)

    raw = pd.read_csv(RAW / "survey_results_public_2026.csv", usecols=KEEP_COLS, low_memory=False)
    log: list[dict] = []

    def record(step: str, frame: pd.DataFrame, removed: int, rule: str) -> None:
        log.append({
            "step": step,
            "rule": rule,
            "n_removed": int(removed),
            "n_remaining": int(len(frame)),
        })
        print(f"{step:46s} removed {removed:6,d}  remaining {len(frame):6,d}")

    record("00_raw_all_respondents", raw, 0, "All valid survey responses")

    df = raw.rename(columns={
        "ResponseId": "response_id",
        "Country": "country",
        "Currency": "currency",
        "Compensation": "compensation_raw",
        "ConvertedCompYearly": "salary_usd",
        "Role": "role",
        "WorkSetting": "work_setting_raw",
        "WorkExp": "experience_years",
        "Employment": "employment",
        "Education": "education",
        "LanguagesHaveWorkedWith": "languages_raw",
        "Age": "age",
        "Gender": "gender",
        "OrgSize": "org_size",
    }).copy()

    before = len(df)
    df = df[df["salary_usd"].notna()]
    record("01_answered_compensation", df, before - len(df), "ConvertedCompYearly is present")

    before = len(df)
    df = df[df["salary_usd"] > 0]
    record("02_positive_compensation", df, before - len(df), "ConvertedCompYearly > 0")

    # Keep a pre-floor copy so the floor choice can be stress-tested later.
    pre_floor = df[["response_id", "country", "currency", "salary_usd",
                    "employment", "role"]].copy()
    pre_floor.to_csv(CLEAN / "salary_pre_floor.csv", index=False)

    before = len(df)
    df = df[df["salary_usd"].between(COMP_FLOOR, COMP_CEILING)]
    record("03_plausible_compensation", df, before - len(df),
           f"{COMP_FLOOR:,.0f} <= USD <= {COMP_CEILING:,.0f}")

    before = len(df)
    df = df[df["employment"].isin(EMPLOYED)]
    record("04_employed_or_self_employed", df, before - len(df),
           "Employed or independent contractor/freelancer")

    before = len(df)
    df = df[~df["role"].isin(EXCLUDED_ROLES)]
    record("05_no_student_or_retired_role", df, before - len(df),
           "Role is not Student or Retired")

    before = len(df)
    df = df[df["country"].notna() & df["currency"].notna()]
    record("06_country_and_currency_present", df, before - len(df),
           "Country and Currency are both reported")

    # ---- derived analytical fields -------------------------------------------------
    df["role_group"] = df["role"].map(FOCUS_ROLES).fillna(df["role"]).fillna("Not reported")
    df["is_focus_role"] = df["role"].isin(FOCUS_ROLES)
    df["work_arrangement"] = df["work_setting_raw"].map(WORK_SETTING_MAP).fillna("Not reported")
    df["experience_band"] = df["experience_years"].apply(band)
    df["is_nigeria"] = df["country"].eq("Nigeria")
    df["salary_usd"] = df["salary_usd"].astype(float)
    df["salary_log"] = np.log(df["salary_usd"])

    ppp = pd.read_csv(RAW / "worldbank_ppp_latest.csv")
    ppp_map = ppp.set_index("iso3")["ppp_ratio"].to_dict()
    df["country_iso3"] = df["country"].map(COUNTRY_TO_ISO3)
    df["ppp_ratio"] = df["country_iso3"].map(ppp_map)
    df["salary_ppp_intl"] = df["salary_usd"] * df["ppp_ratio"]

    df["languages"] = df["languages_raw"].fillna("").apply(
        lambda text: [item.strip() for item in str(text).split(";") if item.strip()]
    )
    df["language_count"] = df["languages"].apply(len)

    order = [
        "response_id", "country", "country_iso3", "currency", "compensation_raw",
        "salary_usd", "salary_log", "ppp_ratio", "salary_ppp_intl",
        "role", "role_group", "is_focus_role", "experience_years", "experience_band",
        "work_setting_raw", "work_arrangement", "employment", "education",
        "age", "gender", "org_size", "languages_raw", "languages", "language_count",
        "is_nigeria",
    ]
    clean = df[order].sort_values("response_id").reset_index(drop=True)

    out_csv = CLEAN / "salary_analysis.csv"
    clean.to_csv(out_csv, index=False)

    lang = clean[["response_id", "country", "salary_usd", "salary_ppp_intl",
                  "role_group", "experience_band", "work_arrangement", "languages"]].explode("languages")
    lang = lang[lang["languages"].notna()].rename(columns={"languages": "language"})
    lang.to_csv(CLEAN / "salary_long_languages.csv", index=False)

    pd.DataFrame(log).to_csv(CLEAN / "cleaning_log.csv", index=False)

    # ---- validation against Stack Overflow's published medians ---------------------
    grouped = clean.groupby("role")["salary_usd"].agg(n="size", median="median")
    validation = []
    for role, (official_n, official_median) in OFFICIAL_ROLE_MEDIANS.items():
        if role in grouped.index:
            row = grouped.loc[role]
            validation.append({
                "role": role,
                "official_n": official_n,
                "official_median_usd": official_median,
                "our_n": int(row["n"]),
                "our_median_usd": round(float(row["median"]), 2),
                "median_abs_diff_usd": round(float(row["median"]) - official_median, 2),
                "median_pct_diff": round(100 * (float(row["median"]) / official_median - 1), 2),
            })
    pd.DataFrame(validation).sort_values("official_median_usd", ascending=False).to_csv(
        TABLES / "validation_vs_official.csv", index=False
    )

    write_metadata(clean, pd.DataFrame(log))
    print(f"\nWrote {out_csv} ({len(clean):,} rows)")
    print(f"Nigeria rows in clean data: {int(clean['is_nigeria'].sum()):,}")


def write_metadata(clean: pd.DataFrame, log: pd.DataFrame) -> None:
    nigeria = clean[clean["is_nigeria"]]
    public_csv = RAW / "survey_results_public_2026.csv"
    schema_csv = RAW / "survey_results_schema_2026.csv"
    ppp_year = int(pd.read_csv(RAW / "worldbank_ppp_latest.csv", usecols=["year"])["year"].max())
    lines = [
        "# Data and cleaning metadata",
        "",
        "## Source",
        "",
        f"- Primary source: {SOURCE}.",
        f"- Files: `data/raw/survey_results_public_2026.csv` ({public_csv.stat().st_size:,} bytes), "
        f"`data/raw/survey_results_schema_2026.csv` ({schema_csv.stat().st_size:,} bytes).",
        "- Downloaded from the Git LFS media endpoint for "
        "`StackExchange/Survey/packages/archive/2026`; byte sizes verified against the LFS pointers.",
        "- Survey fielded 23 June – 5 August 2026; 30,903 valid responses from 169 countries.",
        "- Licence: ODbL 1.0. Attribute: Stack Exchange Inc. (2026), Stack Overflow Developer Survey 2026.",
        f"- Supplementary source: World Bank Open Data, `PA.NUS.PPP` and `PA.NUS.FCRF`, {ppp_year} values "
        "(latest year present in the downloaded files), fetched by `scripts/download_ppp.py`.",
        "",
        "## Outcome variable",
        "",
        "`ConvertedCompYearly` is the survey's derived total annual compensation in USD: "
        "salary, bonuses and perks before tax and deductions, converted from the reported "
        "currency using the survey's exchange-rate workflow. It is **total compensation**, not basic salary.",
        "",
        "## Cleaning funnel",
        "",
        "| Step | Rule | Removed | Remaining |",
        "|---|---|---:|---:|",
    ]
    for row in log.itertuples(index=False):
        lines.append(f"| {row.step} | {row.rule} | {row.n_removed:,} | {row.n_remaining:,} |")

    lines += [
        "",
        "The USD 1,000 floor removes obvious unit errors such as a reported `1` or monthly naira "
        "amounts entered as annual pay. This affects lower-income countries most, so "
        "`scripts/analyze.py` repeats the Nigeria comparison with a USD 100 floor as a sensitivity check.",
        "The USD 1,000,000 ceiling removes implausible extreme values such as a reported USD 30m salary.",
        "No winsorising or imputation is applied; all remaining values are used as reported.",
        "",
        "## Derived fields and mappings",
        "",
        "| Field | Derivation |",
        "|---|---|",
        "| `salary_usd` | `ConvertedCompYearly`, float |",
        "| `salary_ppp_intl` | `salary_usd × (WB LCU per USD / WB LCU per international $)`; "
        "only for the six benchmark countries |",
        "| `role_group` | The ten requested focus roles are normalised to short labels; "
        "all other survey role labels are retained unchanged |",
        "| `experience_band` | `0-2`, `3-5`, `6-10`, `11-15`, `16+` years from `WorkExp` |",
        "| `work_arrangement` | `Remote` → Fully remote; both hybrid labels → Hybrid; "
        "`In-person` → On-site; `Your choice` → Flexible (own choice); missing → Not reported |",
        "| `languages` | `LanguagesHaveWorkedWith` split on `;`; multi-select, so groups overlap |",
        "",
        "The two hybrid labels differ only in which side of the arrangement dominates. They are "
        "combined because the research question distinguishes remote, hybrid and on-site, not "
        "hybrid subtypes. 'Flexible (own choice)' is kept as a separate category and excluded "
        "from the three-way comparison because it is not a fixed arrangement.",
        "",
        "## Sample notes",
        "",
        f"- Analysis rows: {len(clean):,}.",
        f"- Nigeria rows after cleaning: {len(nigeria):,} "
        f"({len(nigeria) / len(clean) * 100:.2f}% of the analysis sample).",
        f"- Nigeria median nominal USD: {nigeria['salary_usd'].median():,.0f}.",
        f"- Rows with a usable experience band: {clean['experience_band'].notna().sum():,}.",
        f"- Rows with a usable work arrangement: {(clean['work_arrangement'] != 'Not reported').sum():,}.",
        f"- Rows reporting at least one language: {(clean['language_count'] > 0).sum():,}.",
        "",
        "## Known limitations",
        "",
        "- Stack Overflow respondents self-select and are not representative of all technology workers.",
        "- The survey's own quality flags (`CompensationStatsInclude`, `CompensationChartInclude`) "
        "are not present in the public CSV, so this project applies its own documented filters.",
        "- Country-level PPP factors are annual national averages; the survey conversion happened "
        "in mid-2026, so PPP figures are approximate and supplementary only.",
        "- Language medians overlap because respondents may report several languages.",
        "- All differences are associations. Remote work, language choice and role are not randomly assigned.",
        "",
    ]
    (ROOT / "data" / "metadata.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
