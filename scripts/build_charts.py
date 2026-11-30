"""Render the report charts from the analysis tables.

Usage: python scripts/build_charts.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "outputs" / "tables"
OUT = ROOT / "outputs"

# Palette supplied for the dashboard: primary #C57E54, secondary #BA956D,
# background #EEEBE7. Deeper and lighter shades are used for contrast and emphasis.
PRIMARY = "#C57E54"
SECONDARY = "#BA956D"
BACKGROUND = "#EEEBE7"
DEEP = "#9E5E3C"
PRIMARY_LIGHT = "#D8A587"
SECONDARY_LIGHT = "#C9AF94"
GREY = "#9A8F84"
LIGHT = "#DCD5CB"
INK = "#3B332C"
MUTED = "#6F6459"
BAND_ORDER = ["0-2 years", "3-5 years", "6-10 years", "11-15 years", "16+ years"]
BAND_INDEX = {band: i for i, band in enumerate(BAND_ORDER)}

# Aliases retained for the existing chart functions.
NAVY = PRIMARY
TEAL = SECONDARY
ORANGE = DEEP

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "text.color": INK,
    "axes.labelcolor": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.grid.axis": "x",
    "grid.color": LIGHT,
    "grid.alpha": 0.55,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLES / name)


def save(fig, name: str) -> None:
    path = OUT / name
    fig.tight_layout()
    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote {path.name}")


def error_bars(ax, frame: pd.DataFrame, y_positions, color: str = GREY) -> None:
    xerr = [frame["median"] - frame["ci_low"], frame["ci_high"] - frame["median"]]
    ax.errorbar(frame["median"], y_positions, xerr=xerr, fmt="none",
                ecolor=color, elinewidth=1.2, capsize=3, zorder=1)


def annotate_n(ax, frame: pd.DataFrame, y_positions, offset: float = 0.0) -> None:
    span = frame["ci_high"].max() - frame["ci_low"].min()
    for y, row in zip(y_positions, frame.itertuples(index=False)):
        ax.text(row.ci_high + span * 0.015 + offset, y, f"n={row.n:,}",
                va="center", fontsize=8, color=MUTED)


def chart_roles() -> None:
    df = read("salary_by_role.csv")
    df = df[(df["n"] >= 100) & (df["reliability"] == "Good")].head(15).copy()
    fig, ax = plt.subplots(figsize=(10, 6.4))
    y = np.arange(len(df))
    ax.barh(y, df["median"], color=NAVY, height=0.68, zorder=2)
    error_bars(ax, df, y)
    ax.set_yticks(y, labels=df["role"], fontsize=9)
    ax.invert_yaxis()
    annotate_n(ax, df, y)
    ax.set_xlabel("Median total annual compensation (USD)")
    ax.set_title("Highest-paying technology roles with reliable samples (n ≥ 100)")
    ax.set_xlim(0, df["ci_high"].max() * 1.16)
    save(fig, "salary_by_role.png")


def chart_languages() -> None:
    df = read("salary_by_language.csv")
    df = df[df["is_focus_language"]].sort_values("median", ascending=False).copy()
    fig, ax = plt.subplots(figsize=(10, 5.8))
    y = np.arange(len(df))
    colors = [TEAL if lang in {"Go", "Rust"} else NAVY for lang in df["language"]]
    ax.barh(y, df["median"], color=colors, height=0.68, zorder=2)
    error_bars(ax, df, y)
    ax.set_yticks(y, labels=df["language"], fontsize=9)
    ax.invert_yaxis()
    annotate_n(ax, df, y)
    ax.set_xlabel("Median total annual compensation (USD)")
    ax.set_title("Median compensation among respondents using each language")
    ax.set_xlim(0, df["ci_high"].max() * 1.18)
    save(fig, "salary_by_language.png")


def chart_experience() -> None:
    df = read("salary_by_experience.csv")
    df = df[df["experience_band"] != "Not reported"].copy()
    df["_order"] = df["experience_band"].map(BAND_INDEX).fillna(99)
    df = df.sort_values("_order").reset_index(drop=True)
    band_colors = dict(zip(BAND_ORDER, [NAVY, PRIMARY_LIGHT, TEAL, SECONDARY_LIGHT, ORANGE]))
    colors = [band_colors.get(band, GREY) for band in df["experience_band"]]
    fig, ax = plt.subplots(figsize=(9, 5.4))
    x = np.arange(len(df))
    bars = ax.bar(x, df["median"], color=colors, width=0.62, zorder=2)
    ax.errorbar(x, df["median"], yerr=[df["median"] - df["ci_low"], df["ci_high"] - df["median"]],
                fmt="none", ecolor=INK, capsize=4, zorder=3)
    ax.set_xticks(x, labels=df["experience_band"])
    label_offset = df["ci_high"].max() * 0.02
    for bar, row in zip(bars, df.itertuples(index=False)):
        ax.text(bar.get_x() + bar.get_width() / 2, row.ci_high + label_offset,
                f"n={row.n:,}", ha="center", fontsize=8, color=MUTED)
    ax.set_ylabel("Median total annual compensation (USD)")
    ax.set_title("Compensation rises with professional experience")
    ax.set_ylim(0, df["ci_high"].max() * 1.18)
    ax.grid(axis="y")
    save(fig, "salary_by_experience.png")


def chart_arrangement() -> None:
    df = read("salary_by_work_setting.csv")
    df = df[df["work_arrangement"] != "Not reported"].copy()
    fig, ax = plt.subplots(figsize=(9, 5.2))
    x = np.arange(len(df))
    arrangement_colors = {
        "Fully remote": NAVY, "Hybrid": TEAL, "On-site": ORANGE,
        "Flexible (own choice)": GREY,
    }
    colors = [arrangement_colors.get(label, GREY) for label in df["work_arrangement"]]
    bars = ax.bar(x, df["median"], color=colors, width=0.62, zorder=2)
    ax.errorbar(x, df["median"], yerr=[df["median"] - df["ci_low"], df["ci_high"] - df["median"]],
                fmt="none", ecolor=INK, capsize=4, zorder=3)
    ax.set_xticks(x, labels=df["work_arrangement"], fontsize=9)
    label_offset = df["ci_high"].max() * 0.018
    for bar, row in zip(bars, df.itertuples(index=False)):
        ax.text(bar.get_x() + bar.get_width() / 2, row.ci_high + label_offset,
                f"n={row.n:,}", ha="center", fontsize=8, color=MUTED)
    ax.set_ylabel("Median total annual compensation (USD)")
    ax.set_title("Median compensation by working arrangement")
    ax.set_ylim(0, df["ci_high"].max() * 1.18)
    ax.grid(axis="y")
    save(fig, "salary_by_work_setting.png")


def chart_countries() -> None:
    df = read("country_benchmarks.csv").copy()
    fig, ax = plt.subplots(figsize=(10, 6))
    y = np.arange(len(df))
    colors = [GREY if c == "Global (all countries)" else
              (ORANGE if c == "Nigeria" else NAVY) for c in df["country"]]
    ax.barh(y, df["median"], color=colors, height=0.68, zorder=2)
    error_bars(ax, df, y)
    ax.set_yticks(y, labels=df["country"], fontsize=10)
    ax.invert_yaxis()
    annotate_n(ax, df, y)
    ax.set_xscale("log")
    lower = max(500.0, df["ci_low"].min() * 0.7)
    upper = df["ci_high"].max() * 1.5
    ax.set_xlim(lower, upper)
    ax.set_xlabel("Median total annual compensation (USD, log scale)")
    ax.set_title("Nigeria against global and selected country benchmarks")
    save(fig, "country_benchmarks.png")


def chart_ppp() -> None:
    df = read("country_benchmarks.csv")
    df = df[df["country"] != "Global (all countries)"].copy()
    fig, ax = plt.subplots(figsize=(10, 5.6))
    x = np.arange(len(df))
    w = 0.36
    ax.bar(x - w / 2, df["median"], w, label="Nominal USD", color=NAVY, zorder=2)
    ax.bar(x + w / 2, df["median_ppp_intl"], w, label="PPP international $", color=TEAL, zorder=2)
    ax.set_yscale("log")
    ax.set_xticks(x, labels=df["country"], fontsize=9)
    ax.set_ylabel("Median annual compensation (log scale)")
    ax.set_title("Nominal versus PPP-adjusted compensation")
    ax.legend(frameon=False)
    ax.grid(axis="y")
    save(fig, "nigeria_ppp_comparison.png")


def chart_remote_gap() -> None:
    df = read("remote_vs_onsite.csv")
    df = df[df["scope"] != "Nigeria"].copy()
    fig, ax = plt.subplots(figsize=(9, 5.2))
    x = np.arange(len(df))
    w = 0.36
    ax.bar(x - w / 2, df["median_remote"], w, label="Fully remote", color=NAVY, zorder=2)
    ax.bar(x + w / 2, df["median_onsite"], w, label="On-site", color=ORANGE, zorder=2)
    label_offset = df["median_remote"].max() * 0.035
    for i, row in enumerate(df.itertuples(index=False)):
        ax.text(i, row.median_remote + label_offset, f"n={row.n_remote:,}", ha="center", fontsize=8)
        ax.text(i, row.median_onsite + label_offset, f"n={row.n_onsite:,}", ha="center", fontsize=8)
        ax.text(i, max(row.median_remote, row.median_onsite) * 1.18,
                f"{row.diff_pct:+.0f}%", ha="center", fontsize=10,
                fontweight="bold", color=TEAL)
    ax.set_xticks(x, labels=df["scope"])
    ax.set_ylabel("Median total annual compensation (USD)")
    ax.set_ylim(0, df["median_remote"].max() * 1.35)
    ax.set_title("Remote workers report higher median compensation")
    ax.legend(frameon=False)
    ax.grid(axis="y")
    save(fig, "remote_vs_onsite.png")


def chart_nigeria_detail() -> None:
    roles = read("nigeria_by_role.csv")
    roles = roles[roles["n"] >= 3].sort_values("median", ascending=False).head(8)
    langs = read("nigeria_by_language.csv")
    langs = langs[langs["n"] >= 5].sort_values("median", ascending=False).head(10)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))
    for ax, frame, title in [
        (axes[0], roles, "Nigeria: median by role (n ≥ 3)"),
        (axes[1], langs, "Nigeria: median by language (n ≥ 5)"),
    ]:
        if frame.empty:
            ax.text(0.5, 0.5, "No groups meet the threshold", transform=ax.transAxes,
                    ha="center", va="center", fontsize=10, color=MUTED)
            ax.set_title(title)
            continue
        y = np.arange(len(frame))
        ax.barh(y, frame["median"], color=TEAL if ax is axes[1] else NAVY, height=0.68)
        ax.set_yticks(y, labels=frame.iloc[:, 0], fontsize=8)
        ax.invert_yaxis()
        ax.set_xscale("log")
        ax.set_xlabel("Median USD (log scale)")
        ax.set_title(title)
        for yi, row in zip(y, frame.itertuples(index=False)):
            ax.text(row.median * 1.12, yi, f"n={row.n}", va="center", fontsize=7)
        ax.set_xlim(frame["median"].min() * 0.7, frame["median"].max() * 2.2)
    fig.suptitle("Nigerian respondents: patterns are indicative only (small samples)",
                 fontsize=12, fontweight="bold")
    save(fig, "nigeria_detail.png")


def chart_distribution() -> None:
    df = pd.read_csv(ROOT / "data" / "clean" / "salary_analysis.csv",
                     usecols=["salary_usd", "work_arrangement"])
    keep = ["Fully remote", "Hybrid", "On-site"]
    df = df[df["work_arrangement"].isin(keep)]
    order = [df[df["work_arrangement"] == k]["salary_usd"].to_numpy() for k in keep]
    fig, ax = plt.subplots(figsize=(9, 5.4))
    parts = ax.boxplot(order, orientation="vertical", patch_artist=True, widths=0.55,
                       showfliers=False, tick_labels=keep)
    for patch, color in zip(parts["boxes"], [NAVY, TEAL, ORANGE]):
        patch.set_facecolor(color)
        patch.set_alpha(0.75)
    for median in parts["medians"]:
        median.set_color(INK)
        median.set_linewidth(1.6)
    ax.set_yscale("log")
    ax.set_ylabel("Total annual compensation (USD, log scale)")
    ax.set_title("Salary distributions by working arrangement (outliers hidden)")
    ax.grid(axis="y")
    save(fig, "salary_distribution.png")


def chart_experience_setting() -> None:
    df = read("experience_by_setting.csv")
    fig, ax = plt.subplots(figsize=(9.5, 5.6))
    colors = {"Fully remote": NAVY, "Hybrid": TEAL, "On-site": ORANGE}
    present = set(df["experience_band"])
    bands = [band for band in BAND_ORDER if band in present]
    bands += sorted(present - set(BAND_ORDER))
    x = np.arange(len(bands))
    for setting, group in df.groupby("work_arrangement"):
        aligned = group.set_index("experience_band").reindex(bands).reset_index()
        color = colors.get(setting, GREY)
        ax.plot(x, aligned["median"], marker="o", linewidth=2, color=color, label=setting)
        ax.fill_between(x, aligned["ci_low"], aligned["ci_high"], color=color, alpha=0.12)
    ax.set_xticks(x, labels=bands)
    ax.set_ylabel("Median total annual compensation (USD)")
    ax.set_title("Experience–pay relationship within each working arrangement")
    ax.legend(frameon=False)
    ax.grid(axis="y")
    save(fig, "experience_by_setting.png")


def main() -> None:
    chart_roles()
    chart_languages()
    chart_experience()
    chart_arrangement()
    chart_countries()
    chart_ppp()
    chart_remote_gap()
    chart_nigeria_detail()
    chart_distribution()
    chart_experience_setting()


if __name__ == "__main__":
    main()
