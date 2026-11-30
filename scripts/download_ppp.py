"""Fetch World Bank PPP conversion factors and exchange rates for supplementary analysis.

Nominal USD is the primary comparison. For the PPP view we convert a USD salary
into international dollars with:

    intl_$ = USD × (LCU per USD) / (LCU per international $)

so `ppp_ratio = xrate_lcu_per_usd / ppp_lcu_per_intl`. The United States has a
ratio of 1 by construction. For each country we use the latest year in which
both indicators are present, so a missing series cannot produce a null ratio.

Usage: python scripts/download_ppp.py
"""

from datetime import date
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
COUNTRIES = ["NGA", "USA", "GBR", "DEU", "IND", "CAN"]
INDICATORS = {
    "PA.NUS.PPP": "ppp_lcu_per_intl",
    "PA.NUS.FCRF": "xrate_lcu_per_usd",
}
API = "https://api.worldbank.org/v2/country/{countries}/indicator/{indicator}"


def fetch(indicator: str) -> pd.DataFrame:
    url = API.format(countries=";".join(COUNTRIES), indicator=indicator)
    params = {"format": "json", "per_page": 500, "date": f"2019:{date.today().year}"}
    response = requests.get(url, params=params, timeout=60)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list) or len(payload) < 2 or payload[1] is None:
        raise RuntimeError(f"Unexpected World Bank response for {indicator}")

    value_col = INDICATORS[indicator]
    rows = []
    for obs in payload[1]:
        if obs["value"] is None:
            continue
        rows.append(
            {
                "iso3": obs["countryiso3code"],
                "country": obs["country"]["value"],
                "year": int(obs["date"]),
                value_col: float(obs["value"]),
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    frames = [fetch(code) for code in INDICATORS]
    merged = frames[0]
    for frame in frames[1:]:
        merged = merged.merge(frame, on=["iso3", "country", "year"], how="outer")

    merged = merged.sort_values(["iso3", "year"]).reset_index(drop=True)
    complete = merged.dropna(subset=["xrate_lcu_per_usd", "ppp_lcu_per_intl"]).copy()
    if complete.empty:
        raise RuntimeError("No year has both PPP and exchange-rate data for any country")
    complete["ppp_ratio"] = complete["xrate_lcu_per_usd"] / complete["ppp_lcu_per_intl"]
    latest = (
        complete.sort_values("year")
        .groupby("iso3", as_index=False)
        .tail(1)
        .sort_values("country")
        .reset_index(drop=True)
    )
    if latest["year"].nunique() > 1:
        print("Warning: benchmark countries use different latest years: "
              + ", ".join(f"{row.country}={row.year}" for row in latest.itertuples()))
    RAW.mkdir(parents=True, exist_ok=True)
    latest.to_csv(RAW / "worldbank_ppp_latest.csv", index=False)
    merged.to_csv(RAW / "worldbank_ppp_panel.csv", index=False)
    print(latest.to_string(index=False))


if __name__ == "__main__":
    main()
