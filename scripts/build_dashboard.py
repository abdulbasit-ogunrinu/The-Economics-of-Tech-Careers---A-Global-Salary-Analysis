"""Build a responsive static HTML dashboard and PNG from the analysis outputs.

Usage: python scripts/build_dashboard.py
"""

from __future__ import annotations

import json
import math
from html import escape
from pathlib import Path

import pandas as pd

from analyze import N_BOOT

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "outputs" / "tables"
OUT = ROOT / "outputs"

CSS = """
:root {
  --primary:#C57E54; --primary-deep:#9E5E3C; --primary-soft:#F3E1D5;
  --secondary:#BA956D; --secondary-deep:#806344; --secondary-soft:#EDE2D4;
  --bg:#EEEBE7; --panel:#FBF9F6; --ink:#3B332C; --muted:#7C7066;
  --line:#DCD5CB; --grid:#E5DED5; --good:var(--secondary-deep);
  --warn:#A87835; --bad:var(--primary-deep);
  --shadow:0 1px 2px rgba(59,51,44,.04), 0 8px 24px rgba(59,51,44,.05);
}
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink); line-height:1.45;
       font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif; font-variant-numeric:tabular-nums; }
.wrap { max-width:1320px; margin:0 auto; padding:24px 20px 56px; }
.masthead { background:linear-gradient(135deg,var(--primary-deep) 0%,var(--primary-deep) 30%,var(--primary) 100%);
            color:#FFF8F2; border-radius:16px; padding:26px 28px; box-shadow:var(--shadow); }
.eyebrow { font-size:11px; letter-spacing:1.4px; text-transform:uppercase; color:rgba(255,248,242,.86); font-weight:700; }
h1 { font-size:30px; margin:6px 0 8px; letter-spacing:-.5px; }
.sub { color:rgba(255,248,242,.9); font-size:13.5px; max-width:920px; }
.meta-row { display:flex; flex-wrap:wrap; gap:8px; margin-top:18px; }
.meta { background:rgba(62,42,29,.16); border:1px solid rgba(255,248,242,.22);
        border-radius:999px; padding:5px 11px; font-size:11.5px; }
.method-strip { display:grid; grid-template-columns:repeat(auto-fit,minmax(215px,1fr)); gap:1px;
                background:var(--line); border:1px solid var(--line); border-radius:12px;
                overflow:hidden; margin:18px 0; }
.method { background:var(--panel); padding:12px 14px; font-size:11.5px; color:var(--muted); }
.method b { display:block; color:var(--ink); font-size:10.5px; text-transform:uppercase;
            letter-spacing:.6px; margin-bottom:2px; }
.section-label { display:flex; align-items:center; gap:10px; margin:26px 0 12px; font-size:11.5px;
                 text-transform:uppercase; letter-spacing:1px; color:var(--muted); font-weight:700; }
.section-label::after { content:""; flex:1; height:1px; background:var(--line); }
.kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:14px; }
.card, .panel { background:var(--panel); border:1px solid var(--line); border-radius:14px; box-shadow:var(--shadow); }
.card { padding:16px 18px; position:relative; overflow:hidden; }
.card::before { content:""; position:absolute; left:0; top:0; bottom:0; width:3px; background:var(--primary); }
.card.accent::before { background:var(--primary-deep); }
.card.teal::before { background:var(--secondary); }
.kpi-top { display:flex; justify-content:space-between; align-items:center; gap:8px; }
.kpi-label { font-size:10.5px; text-transform:uppercase; letter-spacing:.8px; color:var(--muted); font-weight:700; }
.pill { display:inline-block; padding:2px 8px; border-radius:999px; font-size:9.5px; font-weight:700;
        letter-spacing:.3px; background:var(--primary-soft); color:var(--primary-deep); white-space:nowrap; }
.pill.good { background:var(--secondary-soft); color:var(--secondary-deep); }
.pill.warn { background:#F2E4CE; color:var(--warn); }
.pill.bad { background:var(--primary-soft); color:var(--primary-deep); }
.kpi-value { font-size:25px; font-weight:750; color:var(--primary); margin:10px 0 4px; letter-spacing:-.5px; }
.card.accent .kpi-value { color:var(--primary-deep); }
.card.teal .kpi-value { color:var(--secondary); }
.kpi-note { font-size:11.5px; color:var(--muted); min-height:32px; }
.meter { height:4px; background:var(--line); border-radius:999px; overflow:hidden; margin-top:10px; }
.meter i { display:block; height:100%; border-radius:999px; background:var(--primary); }
.card.accent .meter i { background:var(--primary-deep); }
.card.teal .meter i { background:var(--secondary); }
.meter-label { font-size:9.5px; color:var(--muted); margin-top:4px; text-transform:uppercase; letter-spacing:.4px; }
.readout { display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:16px; }
.panel { padding:18px 20px; }
.panel h2 { font-size:15px; margin:0 0 4px; color:var(--primary); }
.panel .deck { font-size:12px; color:var(--muted); margin:0 0 14px; }
.insight-value { font-size:24px; font-weight:750; color:var(--primary); letter-spacing:-.4px; }
.insight-value span { font-size:12px; font-weight:600; color:var(--muted); letter-spacing:0; }
.compare { margin-top:12px; display:grid; gap:9px; }
.compare-row { display:grid; grid-template-columns:minmax(105px,1fr) minmax(70px,1.3fr) 58px;
               align-items:center; gap:10px; font-size:11.5px; color:var(--muted); }
.compare-row b { text-align:right; color:var(--ink); font-variant-numeric:tabular-nums; }
.bar { display:block; height:7px; background:var(--line); border-radius:999px; overflow:hidden; }
.bar i { display:block; height:100%; border-radius:999px; background:var(--primary); }
.bar.teal i { background:var(--secondary); }
.bar.orange i { background:var(--primary-deep); }
.bar.amber i { background:var(--secondary); }
.fact-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; margin-top:12px; }
.fact { background:#F7F3EE; border:1px solid var(--line); border-radius:10px; padding:10px 12px; }
.fact b { display:block; font-size:16px; color:var(--primary); }
.fact span { font-size:10px; color:var(--muted); text-transform:uppercase; letter-spacing:.4px; }
.grid2 { display:grid; grid-template-columns:repeat(auto-fit,minmax(430px,1fr)); gap:16px; margin-top:16px; }
.table-wrap { overflow-x:auto; }
table { width:100%; border-collapse:collapse; font-size:12px; }
th { text-align:left; color:var(--muted); font-size:10px; text-transform:uppercase; letter-spacing:.5px;
     border-bottom:1px solid var(--line); padding:8px 6px; white-space:nowrap; }
td { padding:8px 6px; border-bottom:1px solid #EFEAE3; vertical-align:middle; }
tbody tr:last-child td { border-bottom:0; }
th.num, td.num { text-align:right; font-variant-numeric:tabular-nums; }
th.bar-col, td.bar-col { width:84px; }
.delta { font-weight:700; padding:2px 6px; border-radius:6px; font-size:10.5px; white-space:nowrap; }
.delta.up { background:var(--secondary-soft); color:var(--secondary-deep); }
.delta.down { background:var(--primary-soft); color:var(--primary-deep); }
.chart-note { font-size:11px; color:var(--muted); margin:12px 0 0; padding-top:10px; border-top:1px solid var(--line); }
img { width:100%; height:auto; display:block; border-radius:8px; margin-top:10px; background:var(--panel); }
.full { margin-top:16px; }
.footnote { font-size:11.5px; color:var(--muted); margin-top:22px; border-top:1px solid var(--line); padding-top:14px; }
@media (max-width:760px) {
  .wrap { padding:16px 12px 40px; }
  h1 { font-size:24px; }
  .grid2, .readout { grid-template-columns:1fr; }
  .masthead { padding:20px; }
}
@media print {
  body { background:var(--bg); }
  .masthead { -webkit-print-color-adjust:exact; print-color-adjust:exact; }
  .card, .panel { box-shadow:none; break-inside:avoid; }
}
"""


def round_half_up(value: float, digits: int = 0) -> float:
    factor = 10 ** digits
    return math.copysign(math.floor(abs(value) * factor + 0.5) / factor, value)


def money(value: float, compact: bool = False) -> str:
    if pd.isna(value):
        return "—"
    if compact and abs(value) >= 1000:
        rounded = round_half_up(value / 1000, 1)
        return f"${rounded:,.1f}k"
    rounded = round_half_up(value, 0)
    return f"${rounded:,.0f}"


def integer(value: float) -> str:
    if pd.isna(value):
        return "—"
    return f"{int(value):,}"


def signed_pct(value: float, digits: int = 1) -> str:
    if pd.isna(value):
        return "—"
    if abs(value) < 0.05:
        return f"{0.0:.{digits}f}%"
    return f"{value:+.{digits}f}%"


def delta_span(value: float, digits: int = 1, money_delta: bool = False) -> str:
    if pd.isna(value):
        return "—"
    threshold = 0.0 if money_delta else -0.05
    cls = "up" if value >= threshold else "down"
    shown = money(value) if money_delta else signed_pct(value, digits)
    if money_delta and value > 0:
        shown = f"+{shown}"
    return f'<span class="delta {cls}">{escape(shown)}</span>'


def ci_range(row: pd.Series, low: str = "ci_low", high: str = "ci_high") -> str:
    if pd.isna(row[low]) or pd.isna(row[high]):
        return "—"
    return f"{money(row[low], True)}–{money(row[high], True)}"


def bar_html(value: float, scale: float, color: str = "") -> str:
    width = 0.0 if pd.isna(value) or scale <= 0 else max(0.0, min(100.0, value / scale * 100))
    return f'<span class="bar {color}"><i style="width:{width:.1f}%"></i></span>'


def reliability_tag(label: float) -> str:
    text = str(label)
    if text == "Good":
        cls, short = "good", "Good"
    elif "Moderate" in text:
        cls, short = "warn", "Moderate"
    elif "Low" in text:
        cls, short = "warn", "Low precision"
    else:
        cls, short = "bad", "Very small"
    return f'<span class="pill {cls}">{short}</span>'


def render_table(headers: list[str], rows: list[list[str]], num_cols: set[int], bar_cols: set[int] | None = None) -> str:
    bar_cols = bar_cols or set()
    head = "".join(
        f'<th class="{"num" if i in num_cols else "bar-col" if i in bar_cols else ""}">{escape(h)}</th>'
        for i, h in enumerate(headers)
    )
    body = []
    for row in rows:
        cells = "".join(
            f'<td class="{"num" if i in num_cols else "bar-col" if i in bar_cols else ""}">{cell}</td>'
            for i, cell in enumerate(row)
        )
        body.append(f"<tr>{cells}</tr>")
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def kpi_card(item: dict[str, object]) -> str:
    cls = f" {item['cls']}" if item.get("cls") else ""
    meter = ""
    if item.get("meter") is not None:
        width = max(0.0, min(100.0, float(item["meter"])))
        meter = (
            f'<div class="meter"><i style="width:{width:.1f}%"></i></div>'
            f'<div class="meter-label">{escape(str(item["meter_label"]))}</div>'
        )
    return (
        f'<div class="card{cls}">'
        f'<div class="kpi-top"><span class="kpi-label">{escape(str(item["label"]))}</span>'
        f'<span class="pill">{escape(str(item["tag"]))}</span></div>'
        f'<div class="kpi-value">{escape(str(item["value"]))}</div>'
        f'<div class="kpi-note">{escape(str(item["note"]))}</div>{meter}</div>'
    )


def compare_row(label: str, value: float, scale: float = 100.0, color: str = "", shown: str | None = None) -> str:
    width = 0.0 if pd.isna(value) or scale <= 0 else max(0.0, min(100.0, value / scale * 100))
    text = shown if shown is not None else f"{value:,.1f}"
    return (
        f'<div class="compare-row"><span>{escape(label)}</span>'
        f'<span class="bar {color}"><i style="width:{width:.1f}%"></i></span>'
        f'<b>{escape(text)}</b></div>'
    )


def fact(value: str, label: str) -> str:
    return f'<div class="fact"><b>{escape(value)}</b><span>{escape(label)}</span></div>'


def main() -> None:
    key = json.loads((TABLES / "key_figures.json").read_text(encoding="utf-8"))
    global_median = float(key["global_median"])
    clean_country_count = int(
        pd.read_csv(ROOT / "data" / "clean" / "salary_analysis.csv", usecols=["country"])["country"].nunique()
    )
    ppp_year = int(
        pd.read_csv(ROOT / "data" / "raw" / "worldbank_ppp_latest.csv", usecols=["year"])["year"].max()
    )

    countries = pd.read_csv(TABLES / "country_benchmarks.csv")
    countries["index"] = countries["median"] / global_median * 100
    max_country_index = countries["index"].max()

    nigeria_row = countries[countries["country"] == "Nigeria"].iloc[0]
    us_row = countries[countries["country"] == "United States"].iloc[0]
    us_median = float(us_row["median"])
    ppp_pct_of_us = float(nigeria_row["median_ppp_intl"]) / us_median * 100

    roles = pd.read_csv(TABLES / "salary_by_role.csv")
    roles = roles[roles["n"] >= 100].head(10).copy()
    roles["vs_global_pct"] = (roles["median"] / global_median - 1) * 100
    max_role_median = roles["median"].max()

    languages = pd.read_csv(TABLES / "salary_by_language.csv")
    languages = languages[languages["is_focus_language"]].sort_values("median", ascending=False).copy()
    languages["vs_global_pct"] = (languages["median"] / global_median - 1) * 100
    max_language_median = languages["median"].max()

    band_order = {"0-2 years": 0, "3-5 years": 1, "6-10 years": 2, "11-15 years": 3, "16+ years": 4}
    experience = pd.read_csv(TABLES / "salary_by_experience.csv")
    experience = experience[experience["experience_band"] != "Not reported"].copy()
    experience["_order"] = experience["experience_band"].map(band_order).fillna(99)
    experience = experience.sort_values("_order").reset_index(drop=True)
    experience["step"] = experience["median"].diff()
    experience["step_pct"] = experience["median"].pct_change() * 100
    max_experience_median = experience["median"].max()
    exp_ratio = experience["median"].iloc[-1] / experience["median"].iloc[0]
    largest_step_idx = experience["step"].idxmax()
    largest_step_value = experience.loc[largest_step_idx, "step"]
    largest_step_label = (
        f"{experience.loc[largest_step_idx - 1, 'experience_band'].replace('-', '–')} → "
        f"{experience.loc[largest_step_idx, 'experience_band'].replace('-', '–')}"
    )
    senior_step = experience["step"].iloc[-1]
    senior_step_label = (
        f"{experience['experience_band'].iloc[-2].replace('-', '–')} → "
        f"{experience['experience_band'].iloc[-1].replace('-', '–')}"
    )

    settings = pd.read_csv(TABLES / "salary_by_work_setting.csv")
    settings = settings[settings["work_arrangement"] != "Not reported"].copy()
    onsite_median = float(settings.loc[settings["work_arrangement"] == "On-site", "median"].iloc[0])
    settings["vs_onsite_pct"] = (settings["median"] / onsite_median - 1) * 100

    remote = pd.read_csv(TABLES / "remote_vs_onsite.csv")
    global_remote = remote[remote["scope"] == "Global"].iloc[0]
    other_countries_remote = remote[remote["scope"] == "Other countries"].iloc[0]
    nigeria_remote = remote[remote["scope"] == "Nigeria"].iloc[0]
    remote_view = remote[remote["scope"] != "Nigeria"].copy()
    outside_us_pct = float(other_countries_remote["diff_pct"])
    nigeria_onsite_n = int(nigeria_remote["n_onsite"])
    diff_ci_text = f"{money(global_remote['diff_ci_low'], True)}–{money(global_remote['diff_ci_high'], True)}"
    remote_index = global_remote["median_remote"] / global_median * 100
    hybrid_index = float(key["hybrid_median"]) / global_median * 100
    onsite_index = onsite_median / global_median * 100

    nigeria_splits = pd.concat([
        pd.read_csv(TABLES / "nigeria_by_role.csv"),
        pd.read_csv(TABLES / "nigeria_by_language.csv"),
    ], ignore_index=True)
    nigeria_small_share = float((nigeria_splits["n"] < 10).mean() * 100)
    min_experience_n = int(experience["n"].min())
    top_two_languages = ", ".join(languages["language"].head(2))
    top_role_name = str(roles.iloc[0]["role"])
    largest_sample_role = roles.loc[roles["n"].idxmax(), "role"]
    largest_sample_role_n = int(roles["n"].max())

    kpis = [
        {
            "label": "Global median",
            "value": money(global_median),
            "note": f"95% CI {ci_range(pd.Series({'ci_low': key['global_ci'][0], 'ci_high': key['global_ci'][1]}))} · n = {integer(key['analysis_n'])}",
            "tag": "BASELINE",
            "meter": 100.0,
            "meter_label": "Global = 100 index",
            "cls": "",
        },
        {
            "label": "Nigeria median",
            "value": money(key["nigeria_median"]),
            "note": f"n = {integer(key['nigeria_n'])} · {key['nigeria_pct_of_global']:.1f}% of global",
            "tag": "NOMINAL USD",
            "meter": float(key["nigeria_pct_of_global"]),
            "meter_label": f"{key['nigeria_pct_of_global']:.1f}% of global",
            "cls": "accent",
        },
        {
            "label": "Nigeria, PPP-adjusted",
            "value": money(key["nigeria_ppp_median"]),
            "note": f"{ppp_pct_of_us:.1f}% of US median · supplementary view",
            "tag": "PPP VIEW",
            "meter": ppp_pct_of_us,
            "meter_label": f"{ppp_pct_of_us:.1f}% of US median",
            "cls": "teal",
        },
        {
            "label": "Remote vs on-site",
            "value": signed_pct(float(global_remote["diff_pct"])),
            "note": f"{money(global_remote['median_difference'])} difference · 95% CI {diff_ci_text}",
            "tag": "ASSOCIATION",
            "meter": float(global_remote["diff_pct"]),
            "meter_label": "Gap vs on-site median",
            "cls": "",
        },
        {
            "label": "Top role",
            "value": str(key["median_role_top"]["role"]),
            "note": f"{money(key['median_role_top']['median'])} · n = {integer(key['median_role_top']['n'])}",
            "tag": "n ≥ 100",
            "meter": float(key["median_role_top"]["median"]) / global_median * 100,
            "meter_label": f"{float(key['median_role_top']['median']) / global_median * 100:.0f} index vs global",
            "cls": "",
        },
        {
            "label": "Top focus language",
            "value": str(key["median_language_top"]["language"]),
            "note": f"{money(key['median_language_top']['median'])} · n = {integer(key['median_language_top']['n'])}",
            "tag": "FOCUS SET",
            "meter": float(key["median_language_top"]["median"]) / global_median * 100,
            "meter_label": f"{float(key['median_language_top']['median']) / global_median * 100:.0f} index vs global",
            "cls": "teal",
        },
    ]
    kpi_html = "".join(kpi_card(item) for item in kpis)

    country_rows = []
    for _, row in countries.iterrows():
        ppp = money(row["median_ppp_intl"]) if pd.notna(row["median_ppp_intl"]) else "—"
        country_rows.append([
            escape(str(row["country"])),
            integer(row["n"]),
            money(row["median"]),
            f"<b>{row['index']:,.0f}</b>",
            delta_span(row["median_vs_global_pct"]),
            bar_html(row["index"], max_country_index),
            ppp,
        ])
    country_table = render_table(
        ["Country", "n", "Median USD", "Index", "vs global", "Scale", "PPP intl $"],
        country_rows,
        {1, 2, 3, 4, 6},
        {5},
    )

    role_rows = []
    for _, row in roles.iterrows():
        role_rows.append([
            escape(str(row["role"])),
            integer(row["n"]),
            money(row["median"]),
            ci_range(row),
            delta_span(row["vs_global_pct"]),
            bar_html(row["median"], max_role_median),
        ])
    role_table = render_table(
        ["Role", "n", "Median USD", "95% CI", "vs global", "Scale"],
        role_rows,
        {1, 2, 3, 4},
        {5},
    )

    lang_rows = []
    for _, row in languages.iterrows():
        lang_rows.append([
            escape(str(row["language"])),
            integer(row["n"]),
            money(row["median"]),
            delta_span(row["vs_global_pct"]),
            f"{row['share_of_respondents_pct']:.1f}%",
            bar_html(row["median"], max_language_median, "teal"),
        ])
    lang_table = render_table(
        ["Language", "n", "Median USD", "vs global", "Share", "Scale"],
        lang_rows,
        {1, 2, 3, 4},
        {5},
    )

    exp_rows = []
    for _, row in experience.iterrows():
        step = (
            delta_span(row["step"], money_delta=True)
            if pd.notna(row["step"]) and row["step"] != 0
            else "—"
        )
        step_pct = (
            delta_span(row["step_pct"])
            if pd.notna(row["step_pct"]) and row["step_pct"] != 0
            else "—"
        )
        exp_rows.append([
            escape(str(row["experience_band"]).replace("-", "–")),
            integer(row["n"]),
            money(row["median"]),
            step,
            step_pct,
            bar_html(row["median"], max_experience_median, "amber"),
        ])
    exp_table = render_table(
        ["Experience", "n", "Median USD", "Step", "Step %", "Scale"],
        exp_rows,
        {1, 2, 3, 4},
        {5},
    )

    setting_rows = []
    for _, row in settings.iterrows():
        setting_rows.append([
            escape(str(row["work_arrangement"])),
            integer(row["n"]),
            money(row["median"]),
            f"{money(row['p25'], True)}–{money(row['p75'], True)}",
            delta_span(row["vs_onsite_pct"]),
            reliability_tag(row["reliability"]),
        ])
    setting_table = render_table(
        ["Arrangement", "n", "Median USD", "IQR", "vs on-site", "Reliability"],
        setting_rows,
        {1, 2, 3, 4},
    )

    remote_rows = []
    for _, row in remote_view.iterrows():
        remote_rows.append([
            escape(str(row["scope"])),
            f"{integer(row['n_remote'])} / {integer(row['n_onsite'])}",
            money(row["median_remote"]),
            money(row["median_onsite"]),
            delta_span(row["median_difference"], money_delta=True),
            ci_range(row, "diff_ci_low", "diff_ci_high"),
            delta_span(row["diff_pct"]),
        ])
    remote_table = render_table(
        ["Scope", "n remote / on-site", "Remote", "On-site", "Difference", "95% CI", "Gap"],
        remote_rows,
        {1, 2, 3, 4, 5, 6},
    )

    gap_compare = "".join([
        compare_row("Nigeria, nominal", float(key["nigeria_pct_of_global"]), 100, "orange",
                    f"{key['nigeria_pct_of_global']:.1f}"),
        compare_row("Nigeria, PPP vs US", ppp_pct_of_us, 100, "teal", f"{ppp_pct_of_us:.1f}"),
        compare_row("Global baseline", 100.0, 100, "", "100.0"),
    ])
    exp_facts = "".join([
        fact(f"{exp_ratio:.1f}×", "Entry to 16+ years"),
        fact(money(largest_step_value, True), f"Largest step · {largest_step_label}"),
        fact(money(senior_step, True), senior_step_label),
        fact(integer(experience["n"].iloc[-1]), "n at 16+ years"),
    ])
    arrange_compare = "".join([
        compare_row("Fully remote", remote_index, 100, "teal", f"{remote_index:.0f}"),
        compare_row("Hybrid", hybrid_index, 100, "", f"{hybrid_index:.0f}"),
        compare_row("On-site", onsite_index, 100, "orange", f"{onsite_index:.0f}"),
    ])
    arrange_facts = "".join([
        fact(money(global_remote["median_difference"]), "Remote − on-site median"),
        fact(diff_ci_text, "95% CI of difference"),
        fact(signed_pct(float(global_remote["diff_pct"])), "Global gap"),
        fact(signed_pct(outside_us_pct), "Outside the United States"),
    ])

    meta_chips = "".join([
        f'<span class="meta">{escape(text)}</span>'
        for text in [
            f"Survey year · {key['survey_year']}",
            f"Valid responses · {integer(key['raw_respondents'])}",
            f"Analysis sample · {integer(key['analysis_n'])} across {clean_country_count} countries",
            "Median total annual compensation (USD)",
        ]
    ])

    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Economics of Tech Careers — Analytical Dashboard</title><style>{CSS}</style></head>
<body><div class="wrap">
<header class="masthead">
  <div class="eyebrow">Analytics readout · Stack Overflow Developer Survey {key['survey_year']}</div>
  <h1>The Economics of Tech Careers</h1>
  <div class="sub">A benchmark-led view of global technology compensation, with sample sizes, confidence intervals and purchasing-power context kept visible.</div>
  <div class="meta-row">{meta_chips}</div>
</header>

<div class="method-strip">
  <div class="method"><b>Outcome</b>Median total annual compensation, before tax; bonuses and perks included</div>
  <div class="method"><b>Uncertainty</b>95% percentile bootstrap intervals, {N_BOOT:,} resamples</div>
  <div class="method"><b>Scale</b>Index columns use global median = 100; bar columns are scaled to the largest value shown</div>
  <div class="method"><b>Design</b>Cross-sectional survey; differences are associations, not causal effects</div>
</div>

<div class="section-label">Key figures</div>
<div class="kpis">{kpi_html}</div>

<div class="section-label">Analytical readout</div>
<div class="readout">
  <div class="panel">
    <h2>Nominal gap, PPP lens</h2>
    <p class="deck">Index view: global median = 100. PPP narrows the Nigerian gap but does not close it.</p>
    <div class="insight-value">{money(key['nigeria_median'])} <span>→ {money(key['nigeria_ppp_median'], True)} international $</span></div>
    <div class="compare">{gap_compare}</div>
    <p class="chart-note">World Bank {ppp_year} conversion factors; PPP is supplementary to the primary USD comparison.</p>
  </div>
  <div class="panel">
    <h2>Seniority gradient</h2>
    <p class="deck">Median pay by experience band, with the change from the preceding band.</p>
    <div class="insight-value">{money(experience['median'].iloc[0], True)} <span>→ {money(experience['median'].iloc[-1], True)} · {exp_ratio:.1f}×</span></div>
    <div class="fact-grid">{exp_facts}</div>
    <p class="chart-note">Growth is steepest in mid-career and flattens after 11–15 years.</p>
  </div>
  <div class="panel">
    <h2>Arrangement spread</h2>
    <p class="deck">Index view: global median = 100. Remote advantage persists outside the US.</p>
    <div class="insight-value">+{global_remote['diff_pct']:.1f}% <span>remote vs on-site median</span></div>
    <div class="compare">{arrange_compare}</div>
    <div class="fact-grid">{arrange_facts}</div>
  </div>
</div>

<div class="section-label">Benchmarks and drivers</div>
<div class="grid2">
  <div class="panel"><h2>Nigeria vs global and peers</h2>
    <p class="deck">Index and gap columns make the size of each difference explicit. PPP shown where available.</p>{country_table}
    <p class="chart-note">Every group reports n; Nigeria is {escape(str(nigeria_row['reliability']).lower())} precision at n = {integer(key['nigeria_n'])}.</p>
  </div>
  <div class="panel"><h2>Country median distribution</h2>
    <p class="deck">Log scale keeps low-median groups visible alongside high-income benchmarks.</p>
    <img src="country_benchmarks.png" alt="Country medians on a log scale">
    <p class="chart-note">Bars show medians with 95% bootstrap intervals and respondent counts.</p>
  </div>
</div>

<div class="grid2">
  <div class="panel"><h2>Highest-paying roles</h2>
    <p class="deck">Roles with at least 100 respondents, ranked by median and indexed to the global median.</p>{role_table}
    <p class="chart-note">Top-ranked role: {escape(top_role_name)}. Largest sample in this view: {escape(str(largest_sample_role))} (n = {integer(largest_sample_role_n)}).</p>
  </div>
  <div class="panel"><h2>Role benchmarks with intervals</h2>
    <p class="deck">Error bars are 95% bootstrap intervals; n is printed beside each estimate.</p>
    <img src="salary_by_role.png" alt="Salary by role with confidence intervals">
  </div>
</div>

<div class="grid2">
  <div class="panel"><h2>Focus language stack</h2>
    <p class="deck">Ten requested languages, ranked by median. Groups overlap because languages are multi-select.</p>{lang_table}
    <p class="chart-note">Language differences reflect the mix of role, seniority and country among users.</p>
  </div>
  <div class="panel"><h2>Language medians</h2>
    <p class="deck">{escape(top_two_languages)} lead the focus set; intervals and n remain visible.</p>
    <img src="salary_by_language.png" alt="Salary by programming language">
  </div>
</div>

<div class="grid2">
  <div class="panel"><h2>Experience progression</h2>
    <p class="deck">Step columns show the change from the previous band, not just the level.</p>{exp_table}
    <p class="chart-note">Every band has at least {integer(min_experience_n)} respondents, so the ordering is well supported.</p>
  </div>
  <div class="panel"><h2>Experience curve</h2>
    <p class="deck">Medians with 95% bootstrap intervals; the largest jump is at {escape(str(experience.loc[largest_step_idx, 'experience_band']).replace('-', '–'))}.</p>
    <img src="salary_by_experience.png" alt="Salary by experience band">
  </div>
</div>

<div class="grid2">
  <div class="panel"><h2>Working arrangements</h2>
    <p class="deck">Interquartile range and reliability labels sit beside each median to expose spread and precision.</p>{setting_table}
    <p class="chart-note">Flexible (own choice) is retained but excluded from the three-way remote/hybrid/on-site comparison.</p>
  </div>
  <div class="panel"><h2>Arrangement medians</h2>
    <p class="deck">Remote leads at the median, but country and employer composition are likely contributors.</p>
    <img src="salary_by_work_setting.png" alt="Salary by work arrangement">
  </div>
</div>

<div class="grid2">
  <div class="panel"><h2>Remote vs on-site gaps</h2>
    <p class="deck">Median differences with bootstrap intervals, split by scope. Nigeria is excluded here because n = {nigeria_onsite_n} on-site.</p>{remote_table}
    <p class="chart-note">The gap outside the US ({outside_us_pct:+.1f}%) is close to the global figure ({global_remote['diff_pct']:+.1f}%).</p>
  </div>
  <div class="panel"><h2>Gap by scope</h2>
    <p class="deck">A large remote advantage appears in both the US and the rest of the sample.</p>
    <img src="remote_vs_onsite.png" alt="Remote versus on-site compensation gap">
  </div>
</div>

<div class="grid2">
  <div class="panel"><h2>Nigeria detail</h2>
    <p class="deck">Role and language medians among Nigerian respondents. {nigeria_small_share:.0f}% of these splits have fewer than ten respondents.</p>
    <img src="nigeria_detail.png" alt="Nigeria role and language medians">
    <p class="chart-note">Indicative only; no reliable high-paying Nigerian niche can be identified from this sample.</p>
  </div>
  <div class="panel"><h2>Nominal vs PPP</h2>
    <p class="deck">PPP-adjusted medians for the six benchmark countries, using World Bank {ppp_year} factors.</p>
    <img src="nigeria_ppp_comparison.png" alt="Nominal versus PPP-adjusted compensation">
  </div>
</div>

<div class="grid2">
  <div class="panel"><h2>Distribution shape</h2>
    <p class="deck">Log scale; extreme outliers hidden so the interquartile ranges remain readable.</p>
    <img src="salary_distribution.png" alt="Salary distributions">
  </div>
  <div class="panel"><h2>Experience within arrangement</h2>
    <p class="deck">Shaded bands are 95% bootstrap intervals. The remote lead emerges at mid-career.</p>
    <img src="experience_by_setting.png" alt="Experience by work arrangement">
  </div>
</div>

<div class="panel full"><h2>How to read this dashboard</h2>
  <p class="deck">Index columns compare a group with the global median (100) unless labelled otherwise. Green deltas are above the comparison baseline; coral deltas are below it. Reliability bands are n ≥ 100 Good, 30–99 Moderate, 10–29 Low precision, and fewer than 10 Very small and not interpreted. Compensation is total annual pay before tax, not basic salary. Survey respondents self-select, so all patterns are associations rather than causal effects.</p>
</div>
<div class="footnote">Source: Stack Exchange Inc. ({key['survey_year']}), Stack Overflow Developer Survey {key['survey_year']}, licensed ODbL 1.0. PPP factors: World Bank Open Data, {ppp_year}. Generated by <code>scripts/build_dashboard.py</code>.</div>
</div></body></html>"""

    (OUT / "dashboard.html").write_text(html, encoding="utf-8")
    print("Wrote dashboard.html")

    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1400, "height": 1000}, device_scale_factor=1)
            page.goto((OUT / "dashboard.html").as_uri(), wait_until="load")
            page.screenshot(path=str(OUT / "dashboard.png"), full_page=True)
            browser.close()
        print("Wrote dashboard.png")
    except Exception as exc:  # noqa: BLE001 - screenshot is optional
        print(f"PNG screenshot skipped: {exc}")


if __name__ == "__main__":
    main()
