"""Produce every comparison table used by the report and dashboard.

Statistics: median, 25th/75th percentiles and 95% percentile-bootstrap confidence
intervals (1,000 resamples, fixed seed). Every row carries its respondent count.
Small groups are labelled rather than silently ranked.

Usage: python scripts/analyze.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
TABLES = ROOT / "outputs" / "tables"

N_BOOT = 1_000
SEED = 42

BAND_ORDER = ["0-2 years", "3-5 years", "6-10 years", "11-15 years", "16+ years"]
ARRANGEMENT_ORDER = ["Fully remote", "Hybrid", "On-site", "Flexible (own choice)"]
FOCUS_LANGUAGES = [
    "Python", "JavaScript", "TypeScript", "Java", "C#",
    "C++", "Go", "Rust", "PHP", "R",
]
FOCUS_ROLE_LABELS = {
    "Data scientist", "Data or business analyst", "Data engineer", "AI/ML engineer",
    "Developer, back-end", "Developer, front-end", "Developer, full-stack",
    "DevOps engineer or professional", "Software engineer", "Engineering manager",
}

NIGERIA = "Nigeria"
USA = "United States of America"
UK = "United Kingdom of Great Britain and Northern Ireland"
GERMANY = "Germany"
INDIA = "India"
CANADA = "Canada"
BENCHMARK_COUNTRIES = [NIGERIA, USA, UK, GERMANY, INDIA, CANADA]
COUNTRY_SHORT = {
    NIGERIA: "Nigeria",
    USA: "United States",
    UK: "United Kingdom",
    GERMANY: "Germany",
    INDIA: "India",
    CANADA: "Canada",
}


def reliability(n: int) -> str:
    if n >= 100:
        return "Good"
    if n >= 30:
        return "Moderate"
    if n >= 10:
        return "Low precision"
    return "Very small - not interpreted"


def boot_median(values: np.ndarray) -> tuple[float, float]:
    if len(values) == 0:
        return float("nan"), float("nan")
    rng = np.random.default_rng(SEED)
    draws = rng.integers(0, len(values), size=(N_BOOT, len(values)))
    meds = np.median(values[draws], axis=1)
    return tuple(np.percentile(meds, [2.5, 97.5]))


def boot_median_diff(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    if len(a) == 0 or len(b) == 0:
        return float("nan"), float("nan")
    rng = np.random.default_rng(SEED + 1)
    a_draws = np.median(a[rng.integers(0, len(a), size=(N_BOOT, len(a)))], axis=1)
    b_draws = np.median(b[rng.integers(0, len(b), size=(N_BOOT, len(b)))], axis=1)
    return tuple(np.percentile(a_draws - b_draws, [2.5, 97.5]))


def stats_row(frame: pd.DataFrame, label_col: str, label, value_col: str = "salary_usd") -> dict:
    values = frame[value_col].dropna().to_numpy(dtype=float)
    if len(values) == 0:
        return {
            label_col: label, "n": 0, "median": np.nan, "ci_low": np.nan,
            "ci_high": np.nan, "p25": np.nan, "p75": np.nan, "mean": np.nan,
            "reliability": "No data",
        }
    low, high = boot_median(values)
    return {
        label_col: label,
        "n": int(len(values)),
        "median": round(float(np.median(values)), 2),
        "ci_low": round(float(low), 2),
        "ci_high": round(float(high), 2),
        "p25": round(float(np.percentile(values, 25)), 2),
        "p75": round(float(np.percentile(values, 75)), 2),
        "mean": round(float(np.mean(values)), 2),
        "reliability": reliability(len(values)),
    }


def group_table(df: pd.DataFrame, col: str, order: list | None = None,
                min_n: int = 1, value_col: str = "salary_usd") -> pd.DataFrame:
    work = df.copy()
    work[col] = work[col].fillna("Not reported")
    rows = [stats_row(group, col, label, value_col)
            for label, group in work.groupby(col, dropna=False) if len(group) >= min_n]
    out = pd.DataFrame(rows)
    if order is not None and not out.empty:
        full_order = list(order) + ["Not reported"]
        out[col] = pd.Categorical(out[col], categories=full_order, ordered=True)
        out = out.sort_values(col).reset_index(drop=True)
        out[col] = out[col].astype(str)
    else:
        out = out.sort_values("median", ascending=False).reset_index(drop=True)
    return out


def save(frame: pd.DataFrame, name: str) -> None:
    frame.to_csv(TABLES / name, index=False)
    print(f"{name:38s} {len(frame):4d} rows")


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(CLEAN / "salary_analysis.csv", low_memory=False)
    lang = pd.read_csv(CLEAN / "salary_long_languages.csv", low_memory=False)

    # 1. Overall ---------------------------------------------------------------------
    overall = pd.DataFrame([stats_row(df, "scope", "Global analysis sample")])
    save(overall, "summary_overall.csv")

    # 2. Roles -----------------------------------------------------------------------
    roles = group_table(df, "role")
    roles.insert(1, "is_focus_role", roles["role"].isin(FOCUS_ROLE_LABELS))
    save(roles, "salary_by_role.csv")

    # 3. Languages -------------------------------------------------------------------
    languages = group_table(lang, "language", min_n=10)
    languages["share_of_respondents_pct"] = (languages["n"] / len(df) * 100).round(2)
    languages.insert(1, "is_focus_language", languages["language"].isin(FOCUS_LANGUAGES))
    languages = languages.sort_values("median", ascending=False).reset_index(drop=True)
    save(languages, "salary_by_language.csv")

    # 4. Experience ------------------------------------------------------------------
    experience = group_table(df, "experience_band", order=BAND_ORDER)
    save(experience, "salary_by_experience.csv")

    # 5. Work arrangement ------------------------------------------------------------
    arrangement = group_table(df, "work_arrangement", order=ARRANGEMENT_ORDER)
    save(arrangement, "salary_by_work_setting.csv")

    # 6. Experience x role (focus roles only) ---------------------------------------
    focus = df[df["is_focus_role"]]
    exp_role_rows = []
    for role in sorted(focus["role_group"].unique()):
        for band in BAND_ORDER:
            sub = focus[(focus["role_group"] == role) & (focus["experience_band"] == band)]
            if len(sub) >= 5:
                row = stats_row(sub, "role_group", role)
                row["experience_band"] = band
                exp_role_rows.append(row)
    exp_role = pd.DataFrame(exp_role_rows)[
        ["role_group", "experience_band", "n", "median", "ci_low", "ci_high", "reliability"]
    ].sort_values(["role_group", "experience_band"]).reset_index(drop=True)
    save(exp_role, "experience_by_role.csv")

    # 7. Experience x arrangement ----------------------------------------------------
    three = df[df["work_arrangement"].isin(["Fully remote", "Hybrid", "On-site"])]
    exp_setting_rows = []
    for setting in ["Fully remote", "Hybrid", "On-site"]:
        for band in BAND_ORDER:
            sub = three[(three["work_arrangement"] == setting) & (three["experience_band"] == band)]
            if len(sub) >= 5:
                row = stats_row(sub, "work_arrangement", setting)
                row["experience_band"] = band
                exp_setting_rows.append(row)
    exp_setting = pd.DataFrame(exp_setting_rows)[
        ["work_arrangement", "experience_band", "n", "median", "ci_low", "ci_high", "reliability"]
    ].sort_values(["experience_band", "work_arrangement"]).reset_index(drop=True)
    save(exp_setting, "experience_by_setting.csv")

    # 8. Country benchmarks ----------------------------------------------------------
    country_rows = [stats_row(df, "country", "Global (all countries)")]
    for country in BENCHMARK_COUNTRIES:
        if country == NIGERIA:
            sub = df[df["is_nigeria"]]
        else:
            sub = df[df["country"] == country]
        row = stats_row(sub, "country", COUNTRY_SHORT[country])
        ratio = sub["ppp_ratio"].dropna()
        row["ppp_ratio"] = round(float(ratio.iloc[0]), 4) if len(ratio) else np.nan
        ppp_row = stats_row(sub, "country", COUNTRY_SHORT[country], value_col="salary_ppp_intl")
        row["median_ppp_intl"] = ppp_row["median"]
        row["ppp_ci_low"] = ppp_row["ci_low"]
        row["ppp_ci_high"] = ppp_row["ci_high"]
        country_rows.append(row)
    countries = pd.DataFrame(country_rows)
    countries["median_vs_global_pct"] = (
        100 * (countries["median"] / countries.loc[0, "median"] - 1)
    ).round(1)
    save(countries, "country_benchmarks.csv")

    # 9. Country ranking (large samples only) ---------------------------------------
    country_counts = df["country"].value_counts()
    large = [c for c in country_counts[country_counts >= 50].index]
    country_rank = pd.DataFrame([
        stats_row(df[df["country"] == c], "country", c) for c in large
    ]).sort_values("median", ascending=False).reset_index(drop=True)
    save(country_rank, "country_ranking_n50.csv")

    # 10. Nigeria-specific roles and languages --------------------------------------
    nigeria = df[df["is_nigeria"]]
    save(group_table(nigeria, "role_group", min_n=1), "nigeria_by_role.csv")
    nigeria_lang = group_table(lang[lang["country"] == NIGERIA], "language", min_n=1)
    save(nigeria_lang, "nigeria_by_language.csv")

    # 11. Remote versus on-site ------------------------------------------------------
    gap_rows = []
    scopes = [
        ("Global", df),
        ("Nigeria", nigeria),
        ("United States", df[df["country"] == USA]),
        ("Other countries", df[~df["is_nigeria"] & (df["country"] != USA)]),
    ]
    for scope, frame in scopes:
        remote = frame.loc[frame["work_arrangement"] == "Fully remote", "salary_usd"].to_numpy(float)
        onsite = frame.loc[frame["work_arrangement"] == "On-site", "salary_usd"].to_numpy(float)
        r_low, r_high = boot_median(remote)
        o_low, o_high = boot_median(onsite)
        d_low, d_high = boot_median_diff(remote, onsite)
        med_r = float(np.median(remote)) if len(remote) else np.nan
        med_o = float(np.median(onsite)) if len(onsite) else np.nan
        gap_rows.append({
            "scope": scope,
            "n_remote": len(remote),
            "median_remote": round(med_r, 2),
            "remote_ci_low": round(r_low, 2),
            "remote_ci_high": round(r_high, 2),
            "n_onsite": len(onsite),
            "median_onsite": round(med_o, 2),
            "onsite_ci_low": round(o_low, 2),
            "onsite_ci_high": round(o_high, 2),
            "median_difference": round(med_r - med_o, 2),
            "diff_ci_low": round(d_low, 2),
            "diff_ci_high": round(d_high, 2),
            "diff_pct": round(100 * (med_r / med_o - 1), 1) if med_o else np.nan,
            "reliability": reliability(min(len(remote), len(onsite))),
        })
    save(pd.DataFrame(gap_rows), "remote_vs_onsite.csv")

    # 12. Floor sensitivity for the Nigeria gap --------------------------------------
    pre = pd.read_csv(CLEAN / "salary_pre_floor.csv", low_memory=False)
    pre = pre[pre["employment"].isin(
        {"Employed", "Independent contractor, freelancer, or self-employed"})
        & ~pre["role"].isin({"Student", "Retired"})
        & pre["country"].notna() & pre["currency"].notna()
        & pre["salary_usd"].le(1_000_000)]
    sensitivity_rows = []
    for floor in [100, 500, 1_000, 2_000]:
        sub = pre[pre["salary_usd"] >= floor]
        ng = sub[sub["country"] == NIGERIA]["salary_usd"].to_numpy(float)
        gl = sub["salary_usd"].to_numpy(float)
        ng_low, ng_high = boot_median(ng)
        sensitivity_rows.append({
            "floor_usd": floor,
            "nigeria_n": len(ng),
            "nigeria_median": round(float(np.median(ng)), 2),
            "nigeria_ci_low": round(ng_low, 2),
            "nigeria_ci_high": round(ng_high, 2),
            "global_n": len(gl),
            "global_median": round(float(np.median(gl)), 2),
            "nigeria_pct_of_global": round(100 * np.median(ng) / np.median(gl), 1),
        })
    save(pd.DataFrame(sensitivity_rows), "nigeria_floor_sensitivity.csv")

    # 13. Key figures for the dashboard / report ------------------------------------
    cleaning_log = pd.read_csv(CLEAN / "cleaning_log.csv")
    raw_respondents = int(cleaning_log.loc[0, "n_remaining"])
    nigeria_benchmark = countries[countries["country"] == "Nigeria"].iloc[0]
    global_median = float(overall.loc[0, "median"])
    key = {
        "survey_year": 2026,
        "raw_respondents": raw_respondents,
        "analysis_n": int(len(df)),
        "nigeria_n": int(len(nigeria)),
        "global_median": global_median,
        "global_ci": [float(overall.loc[0, "ci_low"]), float(overall.loc[0, "ci_high"])],
        "nigeria_median": float(nigeria_benchmark["median"]),
        "nigeria_ci": [float(nigeria_benchmark["ci_low"]), float(nigeria_benchmark["ci_high"])],
        "nigeria_pct_of_global": round(float(nigeria_benchmark["median"]) / global_median * 100, 1),
        "nigeria_ppp_median": float(nigeria_benchmark["median_ppp_intl"]),
        "median_role_top": roles.iloc[0][["role", "median", "n"]].to_dict(),
        "median_language_top": languages[languages["is_focus_language"]].iloc[0][
            ["language", "median", "n"]
        ].to_dict(),
        "best_experience_band": experience.loc[experience["median"].idxmax(), "experience_band"],
        "remote_median": float(arrangement.loc[arrangement["work_arrangement"] == "Fully remote", "median"].iloc[0]),
        "hybrid_median": float(arrangement.loc[arrangement["work_arrangement"] == "Hybrid", "median"].iloc[0]),
        "onsite_median": float(arrangement.loc[arrangement["work_arrangement"] == "On-site", "median"].iloc[0]),
    }
    (TABLES / "key_figures.json").write_text(json.dumps(key, indent=2), encoding="utf-8")
    print("\nKey figures written to outputs/tables/key_figures.json")


if __name__ == "__main__":
    main()
