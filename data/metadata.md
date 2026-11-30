# Data and cleaning metadata

## Source

- Primary source: Stack Overflow Developer Survey 2026 public response data (ODbL 1.0).
- Files: `data/raw/survey_results_public_2026.csv` (122,407,316 bytes), `data/raw/survey_results_schema_2026.csv` (93,937 bytes).
- Downloaded from the Git LFS media endpoint for `StackExchange/Survey/packages/archive/2026`; byte sizes verified against the LFS pointers.
- Survey fielded 23 June – 5 August 2026; 30,903 valid responses from 169 countries.
- Licence: ODbL 1.0. Attribute: Stack Exchange Inc. (2026), Stack Overflow Developer Survey 2026.
- Supplementary source: World Bank Open Data, `PA.NUS.PPP` and `PA.NUS.FCRF`, 2025 values (latest year present in the downloaded files), fetched by `scripts/download_ppp.py`.

## Outcome variable

`ConvertedCompYearly` is the survey's derived total annual compensation in USD: salary, bonuses and perks before tax and deductions, converted from the reported currency using the survey's exchange-rate workflow. It is **total compensation**, not basic salary.

## Cleaning funnel

| Step | Rule | Removed | Remaining |
|---|---|---:|---:|
| 00_raw_all_respondents | All valid survey responses | 0 | 30,903 |
| 01_answered_compensation | ConvertedCompYearly is present | 17,396 | 13,507 |
| 02_positive_compensation | ConvertedCompYearly > 0 | 0 | 13,507 |
| 03_plausible_compensation | 1,000 <= USD <= 1,000,000 | 532 | 12,975 |
| 04_employed_or_self_employed | Employed or independent contractor/freelancer | 808 | 12,167 |
| 05_no_student_or_retired_role | Role is not Student or Retired | 50 | 12,117 |
| 06_country_and_currency_present | Country and Currency are both reported | 0 | 12,117 |

The USD 1,000 floor removes obvious unit errors such as a reported `1` or monthly naira amounts entered as annual pay. This affects lower-income countries most, so `scripts/analyze.py` repeats the Nigeria comparison with a USD 100 floor as a sensitivity check.
The USD 1,000,000 ceiling removes implausible extreme values such as a reported USD 30m salary.
No winsorising or imputation is applied; all remaining values are used as reported.

## Derived fields and mappings

| Field | Derivation |
|---|---|
| `salary_usd` | `ConvertedCompYearly`, float |
| `salary_ppp_intl` | `salary_usd × (WB LCU per USD / WB LCU per international $)`; only for the six benchmark countries |
| `role_group` | The ten requested focus roles are normalised to short labels; all other survey role labels are retained unchanged |
| `experience_band` | `0-2`, `3-5`, `6-10`, `11-15`, `16+` years from `WorkExp` |
| `work_arrangement` | `Remote` → Fully remote; both hybrid labels → Hybrid; `In-person` → On-site; `Your choice` → Flexible (own choice); missing → Not reported |
| `languages` | `LanguagesHaveWorkedWith` split on `;`; multi-select, so groups overlap |

The two hybrid labels differ only in which side of the arrangement dominates. They are combined because the research question distinguishes remote, hybrid and on-site, not hybrid subtypes. 'Flexible (own choice)' is kept as a separate category and excluded from the three-way comparison because it is not a fixed arrangement.

## Sample notes

- Analysis rows: 12,117.
- Nigeria rows after cleaning: 54 (0.45% of the analysis sample).
- Nigeria median nominal USD: 3,442.
- Rows with a usable experience band: 12,069.
- Rows with a usable work arrangement: 12,112.
- Rows reporting at least one language: 8,482.

## Known limitations

- Stack Overflow respondents self-select and are not representative of all technology workers.
- The survey's own quality flags (`CompensationStatsInclude`, `CompensationChartInclude`) are not present in the public CSV, so this project applies its own documented filters.
- Country-level PPP factors are annual national averages; the survey conversion happened in mid-2026, so PPP figures are approximate and supplementary only.
- Language medians overlap because respondents may report several languages.
- All differences are associations. Remote work, language choice and role are not randomly assigned.
