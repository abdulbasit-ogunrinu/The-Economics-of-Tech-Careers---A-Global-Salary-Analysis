# The Economics of Tech Careers: A Global Salary Analysis

**Comprehensive project documentation — method, findings and answers**

This README documents the project purpose, data pipeline, methodology, visualisations, key findings and answers to every research question.

> **Dashboard:** [Open `outputs/dashboard.html`](outputs/dashboard.html) — the GitHub Pages–ready static dashboard. Keep this filename unchanged; the page and its charts use relative paths, so the link resolves when the repository is published at its root. [PNG version](outputs/dashboard.png).

---

## 1. Project overview

**One-line project:** Explain how total annual compensation in the global technology workforce varies by role, programming language, experience and working arrangement, and assess how Nigerian developers compare with international peers — keeping sample sizes and uncertainty visible throughout.

**Data:** Stack Overflow Developer Survey 2026 — 30,903 valid responses from 169 countries, fielded 23 June to 5 August 2026. After documented cleaning, **12,117 respondents** with usable compensation data remain.

**Primary outcome:** total annual compensation in USD (salary, bonuses and perks, before tax and deductions). This is *not* basic salary.

**Central story:** Nigeria versus global compensation, explained through roles, languages, experience and work arrangements.

---

## 2. Research questions

### Main research question

> How do salaries vary across technology roles, programming languages, professional experience and working arrangements globally, and how does the compensation of Nigerian tech workers compare with that of their international peers?

### Specific research questions

1. Which technology roles and programming languages are associated with the highest median annual compensation globally?
2. How does compensation vary across different levels of professional experience?
3. How do salaries differ between remote, hybrid and on-site technology workers?
4. How does the median compensation of Nigerian technology workers compare with global and selected country-level benchmarks?
5. Which technology roles and programming language stacks command the highest compensation among Nigerian respondents?
6. Does remote work appear to offer a compensation advantage compared with on-site employment?
7. How does the relationship between experience and compensation differ across technology roles and working arrangements?
8. How reliable are the observed salary differences, considering sample sizes, self-selection and differences in national purchasing power?

---

## 3. Aim and objectives

**Aim:** To investigate compensation patterns in the global technology workforce by analysing salary differences across roles, languages, experience levels and working arrangements, while comparing Nigerian technology workers with international peers and identifying the factors associated with higher compensation.

| # | Objective | Output |
|---|---|---|
| 1 | Acquire and prepare the 2026 Stack Overflow survey data, focusing on compensation, role, languages, experience, work setting, country and employment | `data/raw/`, `data/clean/`, `data/metadata.md` |
| 2 | Compare median compensation across roles, language stacks and experience bands | `outputs/tables/salary_by_role.csv`, `salary_by_language.csv`, `salary_by_experience.csv` |
| 3 | Examine remote, hybrid and on-site compensation, including experience-stratified views | `outputs/tables/salary_by_work_setting.csv`, `experience_by_setting.csv`, `remote_vs_onsite.csv` |
| 4 | Compare Nigeria with global and selected country benchmarks, nominal and PPP | `outputs/tables/country_benchmarks.csv`, `nigeria_floor_sensitivity.csv` |
| 5 | Communicate patterns with charts, confidence intervals and a one-page dashboard | `outputs/*.png`, `outputs/dashboard.html`, this README |

**Success criterion:** a reader can reproduce every number in this README from `data/clean/`, and can see the respondent count `n` beside every median.

---

## 4. Hypotheses

| Hypothesis | Finding |
|---|---|
| H1: High-paying roles (data/AI/engineering management) and systems languages (Go, Rust, C++) sit above the global median. | Supported with a qualification. Engineering manager leads roles at $134,000; Go leads the ten focus languages at $97,806, with Rust ($90,982) and C++ ($89,108) also above the $85,118 median. Data scientist, data engineer and AI/ML engineer sit at $90,982–$95,337, but data/business analyst is below the median at $67,161. |
| H2: Compensation rises monotonically with experience, but flattens after the senior band. | Supported. Medians rise from $35,777 at 0–2 years to $106,371 at 16+ years, with the largest step between 3–5 and 6–10 years. Growth slows after 11–15 years. |
| H3: Remote workers earn more than on-site workers, largely because they are disproportionately in higher-paying labour markets. | Partly supported. The global remote–on-site gap is +63.1%, and it stays at +61.8% outside the United States, so it is not purely a US effect. Country composition remains a plausible explanation. |
| H4: Nigerian respondents earn substantially less than global peers in nominal USD, but the gap narrows after PPP adjustment. | Supported. Nigeria is 4.0% of the global median in nominal USD and 17.3% of the US median after PPP adjustment — much narrower, but still large. |

---

## 5. Data sources and acquisition

### Primary source

| Source | What it provides | Use in this project |
|---|---|---|
| [Stack Overflow Developer Survey 2026 — results](https://survey.stackoverflow.co/2026) and [data & files](https://github.com/StackExchange/Survey/tree/main/packages/archive/2026) | Public response CSV (122,407,316 bytes), schema CSV, chapter-level JSON | Primary source for all compensation, role, language, experience, country and work-arrangement fields |
| [Stack Overflow 2026 methodology](https://survey.stackoverflow.co/2026/methodology) | Validity rules, compensation conversion and quality-flag description | Basis for the cleaning rules and interpretation |
| [World Bank Open Data](https://data.worldbank.org/) `PA.NUS.PPP` and `PA.NUS.FCRF` | PPP conversion factor and official exchange rate by country and year | Supplementary PPP-adjusted comparison for the six benchmark countries |

### Files and download

- `data/raw/survey_results_public_2026.csv` — 122,407,316 bytes
- `data/raw/survey_results_schema_2026.csv` — 93,937 bytes
- `data/raw/worldbank_ppp_latest.csv` and `worldbank_ppp_panel.csv` — 2025 values (latest year present in the downloaded files)

The GitHub archive stores the CSVs as Git LFS pointers. `scripts/download_data.py` fetches the real payloads from `media.githubusercontent.com` and verifies each byte count against the pointer. `scripts/download_ppp.py` fetches the World Bank indicators.

The 122 MB survey response CSV is intentionally **not committed**: it exceeds GitHub's 100 MiB per-file limit and is listed in `.gitignore`. A fresh clone must run `scripts/download_data.py` to recreate it before the analysis pipeline.

**Citation:** Stack Exchange Inc. (2026). *Stack Overflow Developer Survey 2026*. Response data licensed under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).

---

## 6. Definitions and guardrails

### Core definitions

| Term | Definition used |
|---|---|
| Total compensation | `ConvertedCompYearly`: yearly USD value of reported salary, bonuses and perks before tax and deductions |
| Median | 50th percentile of reported compensation; the primary statistic because the distribution is right-skewed |
| Confidence interval | 95% percentile bootstrap around the median, 1,000 resamples, fixed seed 42 |
| Experience band | Analytical grouping of `WorkExp`: 0–2, 3–5, 6–10, 11–15, 16+ years; these are not official survey categories |
| Work arrangement | `Remote` → Fully remote; both hybrid labels → Hybrid; `In-person` → On-site; `Your choice` → Flexible (own choice) |
| Language | Value from the multi-select `LanguagesHaveWorkedWith` field; language groups overlap |
| PPP-adjusted pay | `USD × (WB LCU per USD / WB LCU per international $)`, using 2025 World Bank factors |
| Reliability | `n ≥ 100` Good; `30–99` Moderate; `10–29` Low precision; `< 10` Very small — not interpreted |

### Cleaning funnel

| Step | Rule | Removed | Remaining |
|---|---|---:|---:|
| 00 | All valid survey responses | — | 30,903 |
| 01 | Compensation answered (`ConvertedCompYearly` present) | 17,396 | 13,507 |
| 02 | Positive compensation | 0 | 13,507 |
| 03 | USD 1,000 ≤ compensation ≤ USD 1,000,000 | 532 | 12,975 |
| 04 | Employed or self-employed/freelance | 808 | 12,167 |
| 05 | Student and retired roles excluded | 50 | 12,117 |
| 06 | Country and currency reported | 0 | 12,117 |

The USD 1,000 floor removes obvious unit errors — entries of `1`, and monthly naira amounts entered as annual pay. The ceiling removes extreme entries such as a reported USD 30m salary. No winsorising or imputation is applied. The two hybrid labels are combined because the research question distinguishes remote, hybrid and on-site, not hybrid subtypes. "Flexible (own choice)" is retained as a separate category but excluded from the three-way comparison.

### Validation against Stack Overflow's published figures

Stack Overflow reports a compensation chart sample of 12,040. This project's independently cleaned sample is 12,117. Median pay by role was compared with the [published role medians](https://survey.stackoverflow.co/2026/work/data/compensation) in `outputs/tables/validation_vs_official.csv`:

- 16 of 22 roles match exactly or within 1%;
- the largest absolute difference is 3.22% (Founder or entrepreneur);
- Engineering manager: $134,000 here vs $133,263 published; full-stack developer: $79,610 in both.

This close agreement indicates that the documented filters reproduce the survey's intended compensation population.

---

## 7. What was built

### Pipeline

1. `scripts/download_data.py` — fetch and verify the raw survey CSV and schema.
2. `scripts/download_ppp.py` — fetch World Bank PPP and exchange-rate indicators.
3. `scripts/build_dataset.py` — rename, filter, derive bands and mappings, attach PPP ratios, write clean tables, cleaning log, metadata and the validation table.
4. `scripts/analyze.py` — build all comparison tables with medians, percentiles, respondent counts and bootstrap intervals.
5. `scripts/build_charts.py` — render the ten report charts.
6. `scripts/build_dashboard.py` — render the responsive HTML dashboard and its PNG screenshot.

### File structure

```text
The Economics of Tech Careers - A Global Salary Analysis/
├── README.md                       This document
├── requirements.txt                Python dependencies
├── data/
│   ├── raw/                        Survey CSV + schema, World Bank PPP files
│   ├── clean/                      salary_analysis.csv, salary_long_languages.csv,
│   │                               salary_pre_floor.csv, cleaning_log.csv
│   └── metadata.md                 Source, mappings, exclusions, sample notes
├── outputs/
│   ├── dashboard.html              Responsive one-page dashboard
│   ├── dashboard.png               PNG version
│   ├── *.png                       Ten report charts
│   └── tables/                     Analysis tables + key_figures.json
└── scripts/                        Six pipeline scripts + two inspection utilities
```

---

## 8. Deliverables

| Deliverable | Description | Location |
|---|---|---|
| Raw dataset | Original survey CSV and schema | `data/raw/` |
| Cleaned dataset | Filtered, standardised respondent-level salary data | `data/clean/salary_analysis.csv` |
| Language-long dataset | One row per respondent–language pair | `data/clean/salary_long_languages.csv` |
| Cleaning log | Every filter with counts removed and remaining | `data/clean/cleaning_log.csv` |
| Salary by role | 40 role medians with n, percentiles and bootstrap CIs | `outputs/tables/salary_by_role.csv` |
| Salary by language | 49 language medians with overlap share | `outputs/tables/salary_by_language.csv` |
| Experience analysis | Overall bands and role/arrangement splits | `outputs/tables/salary_by_experience.csv`, `experience_by_role.csv`, `experience_by_setting.csv` |
| Remote vs on-site | Median differences with bootstrap CIs by scope | `outputs/tables/remote_vs_onsite.csv` |
| Nigeria vs global | Nominal and PPP benchmarks, country ranking, floor sensitivity | `outputs/tables/country_benchmarks.csv`, `country_ranking_n50.csv`, `nigeria_floor_sensitivity.csv` |
| Confidence intervals | 95% bootstrap intervals on every comparison | All analysis tables |
| Validation | Comparison with Stack Overflow's published role medians | `outputs/tables/validation_vs_official.csv` |
| Visualisations | Ten charts covering every dimension | `outputs/*.png` |
| Static dashboard | Responsive one-page HTML + PNG | `outputs/dashboard.html`, `outputs/dashboard.png` |
| Research report | Findings, limitations and conclusions | This README |

---

## 9. Findings and visualisations

### 9.1 Global benchmark and the Nigeria gap

![Country medians](outputs/country_benchmarks.png)

The global median total annual compensation in the cleaned sample is **$85,118** (95% CI $83,788–$85,296; n = 12,117). The distribution is strongly skewed: the 25th percentile is $50,140 and the 75th is $132,997, while the mean is $102,278.

Nigerian respondents report a median of **$3,442** (95% CI $2,600–$4,848; n = 54) — just **4.0%** of the global median. The Nigerian 25th and 75th percentiles are $2,197 and $10,985. This is the single largest gap in the benchmark set.

| Group | n | Median USD | 95% CI | vs global |
|---|---:|---:|---|---:|
| Global | 12,117 | $85,118 | $83,788–$85,296 | — |
| Nigeria | 54 | $3,442 | $2,600–$4,848 | −96.0% |
| United States | 2,896 | $155,000 | $150,000–$160,000 | +82.1% |
| United Kingdom | 856 | $96,465 | $93,098–$99,748 | +13.3% |
| Germany | 1,220 | $85,296 | $81,884–$85,410 | +0.2% |
| India | 476 | $19,586 | $16,504–$20,891 | −77.0% |
| Canada | 540 | $94,315 | $90,060–$99,279 | +10.8% |

Among countries with at least 50 respondents, Israel leads at $163,287 (n = 85), followed by the United States and Switzerland ($139,873; n = 230). Germany sits almost exactly at the global median, which is a useful reminder that "global" is not the same as "American".

### 9.2 Compensation by role

![Salary by role](outputs/salary_by_role.png)

Among roles with at least 100 respondents, engineering manager is highest at **$134,000** (n = 381), followed by senior executive ($133,999; n = 182) and cloud infrastructure engineer ($110,158; n = 130). Site reliability engineer has a higher median ($119,033) but only 80 respondents, so it falls below the cutoff; developer advocate ($128,124; n = 21) and marketing/sales ($120,276; n = 8) are lower-precision outliers and are not ranked here.

The ten requested focus roles rank as follows:

| Focus role | n | Median USD | 95% CI |
|---|---:|---:|---|
| Engineering Manager | 381 | $134,000 | $125,101–$146,240 |
| Software Engineer | 106 | $102,716 | $92,060–$125,724 |
| AI/ML Engineer | 198 | $95,337 | $85,151–$108,190 |
| Data Scientist | 155 | $90,982 | $77,904–$102,355 |
| Data Engineer | 235 | $90,982 | $82,458–$99,754 |
| DevOps Engineer | 309 | $85,296 | $79,610–$90,982 |
| Back-end Developer | 1,933 | $85,296 | $81,884–$88,708 |
| Full-stack Developer | 3,777 | $79,610 | $77,102–$80,333 |
| Front-end Developer | 441 | $70,320 | $65,962–$77,296 |
| Data Analyst | 119 | $67,161 | $56,864–$76,068 |

Management and data/AI roles sit above the global median; front-end and analyst roles sit below it. Full-stack has by far the largest sample, so its estimate is the most precise.

### 9.3 Compensation by programming language

![Salary by language](outputs/salary_by_language.png)

Languages are multi-select, so respondents appear in several columns and the groups overlap. Across all 49 languages with at least 10 respondents, Ruby has the highest median ($114,499; n = 524), followed by Objective-C ($109,590; n = 184), Swift ($104,000; n = 487) and Scala ($102,355; n = 182).

Among the ten languages specified in the project brief:

| Language | n | Median USD | 95% CI | Share of respondents |
|---|---:|---:|---|---:|
| Go | 1,437 | $97,806 | $93,098–$102,355 | 11.9% |
| Rust | 1,396 | $90,982 | $86,999–$93,490 | 11.5% |
| Python | 4,856 | $89,419 | $87,063–$90,982 | 40.1% |
| C++ | 1,723 | $89,108 | $85,296–$91,282 | 14.2% |
| TypeScript | 4,096 | $88,708 | $85,580–$90,982 | 33.8% |
| C# | 2,450 | $87,305 | $85,286–$90,000 | 20.2% |
| JavaScript | 5,400 | $85,096 | $83,022–$86,441 | 44.6% |
| Java | 2,221 | $81,884 | $79,610–$85,296 | 18.3% |
| R | 330 | $80,000 | $74,117–$88,354 | 2.7% |
| PHP | 1,452 | $68,237 | $64,866–$70,511 | 12.0% |

The spread across the ten focus languages is about $29,600 between top and bottom. It would be wrong to read this as a language "premium": language choice is correlated with role, seniority, country and industry, and the same respondent can appear in several groups.

### 9.4 Experience progression

![Salary by experience](outputs/salary_by_experience.png)

| Experience band | n | Median USD | 95% CI |
|---|---:|---:|---|
| 0–2 years | 751 | $35,777 | $32,867–$39,899 |
| 3–5 years | 1,483 | $50,040 | $47,766–$53,210 |
| 6–10 years | 2,595 | $73,923 | $72,775–$76,231 |
| 11–15 years | 2,389 | $93,826 | $90,982–$96,669 |
| 16+ years | 4,851 | $106,371 | $103,960–$108,426 |

Median pay roughly triples from entry level to 16+ years. The largest absolute step is between 3–5 and 6–10 years (+$23,883); growth slows to +$19,903 between 11–15 and 16+ years. The pattern is consistent with steep early-career progression followed by a flatter senior plateau.

### 9.5 Working arrangements

![Salary by work setting](outputs/salary_by_work_setting.png)

| Arrangement | n | Median USD | 95% CI |
|---|---:|---:|---|
| Fully remote | 4,381 | $97,422 | $95,308–$100,000 |
| Hybrid | 4,605 | $83,640 | $81,793–$85,296 |
| On-site | 1,621 | $59,748 | $56,864–$62,138 |
| Flexible (own choice) | 1,505 | $83,678 | $79,798–$85,512 |

Fully remote respondents report a median **$37,674 higher** than on-site respondents (95% CI of the difference $34,531–$42,415; +63.1%). Hybrid and "flexible" respondents are almost identical at about $83,600.

![Remote versus on-site](outputs/remote_vs_onsite.png)

The gap is not purely American: US remote workers earn $170,000 versus $120,000 on-site (+41.7%; n = 1,406 / 429), and outside the US the medians are $73,621 versus $45,491 (+61.8%; n = 2,941 / 1,188). For Nigeria the point estimate is negative (−28.0%), but the on-site group contains only four respondents, so it must not be interpreted.

![Salary distributions](outputs/salary_distribution.png)

### 9.6 Nigeria against peers, nominal and PPP

![Nominal versus PPP](outputs/nigeria_ppp_comparison.png)

Applying World Bank 2025 PPP conversion factors narrows but does not close the gap:

| Country | Median nominal USD | Median PPP international $ | PPP ratio used |
|---|---:|---:|---:|
| Nigeria | $3,442 | $26,798 | 7.7857 |
| United States | $155,000 | $155,000 | 1.0000 |
| United Kingdom | $96,465 | $108,195 | 1.1216 |
| Germany | $85,296 | $106,318 | 1.2465 |
| India | $19,586 | $84,978 | 4.3387 |
| Canada | $94,315 | $113,023 | 1.1984 |

Nigeria's PPP-adjusted median is 17.3% of the US figure, up from 2.2% in nominal USD. India shows an even larger PPP lift, from 12.6% to 54.8% of the US median. This demonstrates why nominal USD alone overstates the living-standard gap — but even after adjustment, Nigerian respondents remain far behind.

### 9.7 Nigerian roles and languages

![Nigeria detail](outputs/nigeria_detail.png)

Nigerian compensation data are thin: 54 respondents after cleaning, spread across 16 role groups and 31 languages. The only role group with more than ten respondents is full-stack developer (n = 21, median $2,563). Back-end (n = 8, $3,040), mobile (n = 6, $3,296) and front-end (n = 3, $2,051) follow, but all are low precision or very small.

The largest language groups are JavaScript (n = 22, median $2,673), SQL (n = 19, $3,515) and Python (n = 18, $3,515). Rust shows a striking $26,365 median, but with only seven respondents and an interval from $2,197 to $50,000, it is an unstable estimate and is excluded from interpretation.

These figures answer Q5 descriptively but cannot support a claim that one Nigerian stack reliably pays more than another.

### 9.8 Reliability and sensitivity

![Experience by setting](outputs/experience_by_setting.png)

The experience–pay relationship is not uniform across arrangements. At 16+ years, remote workers median $120,000 (n = 2,044), hybrid $101,000 (n = 1,744) and on-site $90,000 (n = 442). At 0–2 years the ordering reverses: remote $24,395 (n = 121), hybrid $42,774 (n = 286), on-site $31,389 (n = 279). The remote advantage therefore appears at mid-career, not at entry level.

Because the USD 1,000 floor has the largest effect on lower-income countries, the Nigeria comparison was re-run at four floors:

| Floor | Nigeria n | Nigeria median | Global median | Nigeria as % of global |
|---:|---:|---:|---:|---:|
| $100 | 77 | $2,197 | $84,138 | 2.6% |
| $500 | 64 | $2,673 | $85,034 | 3.1% |
| $1,000 (primary) | 54 | $3,442 | $85,118 | 4.0% |
| $2,000 | 43 | $4,394 | $85,296 | 5.2% |

The conclusion is robust to this choice: under every floor, Nigerian respondents earn between 2.6% and 5.2% of the global median. The exact magnitude depends on how aggressively unit-error records are removed.

---

## 10. Answers to the specific research questions

### Q1. Which roles and languages are associated with the highest median compensation globally?

Engineering manager has the highest median among well-sampled roles at **$134,000** (95% CI $125,101–$146,240; n = 381). Senior executive is close at $133,999, and site reliability and cloud infrastructure engineers exceed $110,000. Among the ten focus languages, **Go** leads at **$97,806** (n = 1,437), followed by Rust at $90,982. Across all languages, Ruby ($114,499), Objective-C ($109,590) and Swift ($104,000) are higher, but smaller and more specialised samples. These are associations, not causal effects of choosing a role or language.

### Q2. How does compensation vary across professional experience?

Median compensation rises from **$35,777** at 0–2 years to **$50,040** at 3–5, **$73,923** at 6–10, **$93,826** at 11–15 and **$106,371** at 16+ years. The steepest gain occurs around the 6–10 year band; growth flattens after 11–15 years. All five bands have "Good" sample sizes (751 to 4,851 respondents).

### Q3. How do salaries differ between remote, hybrid and on-site workers?

Fully remote respondents median **$97,422**, hybrid **$83,640**, on-site **$59,748**, and flexible **$83,678**. The remote–on-site median difference is **$37,674** (+63.1%), with a 95% bootstrap interval of $34,531–$42,415. The gap remains large outside the United States (+61.8%). The cross-sectional design cannot separate an effect of remote work from the fact that remote respondents are employed in different country and company labour markets.

### Q4. How does Nigerian compensation compare with global and country benchmarks?

Nigerian respondents median **$3,442** (n = 54) against a global median of **$85,118** — 4.0% of the global figure. Peers are $155,000 (US), $96,465 (UK), $85,296 (Germany), $19,586 (India) and $94,315 (Canada). Nigeria is the lowest of all six benchmark groups. After PPP adjustment the Nigerian median becomes $26,798 international dollars, 17.3% of the US figure, so the gap remains substantial: relative pay rises from 2.2% to 17.3% of the US median.

### Q5. Which roles and language stacks command the highest compensation among Nigerian respondents?

The only Nigerian role group with more than ten respondents is full-stack developer (n = 21, median $2,563). Back-end (n = 8), mobile (n = 6) and front-end (n = 3) have very small samples. The largest language groups are JavaScript (n = 22, $2,673), SQL (n = 19, $3,515) and Python (n = 18, $3,515). Rust's $26,365 median rests on seven respondents and is not interpreted. The available evidence does not identify a reliably high-paying Nigerian stack.

### Q6. Does remote work appear to offer a compensation advantage compared with on-site employment?

In the global sample, yes as an association: remote respondents earn $37,674 more at the median (+63.1%), and the gap persists outside the US (+61.8%). For Nigeria the data cannot answer the question — 34 remote respondents median $3,955 versus only four on-site respondents median $5,493. There is therefore **no evidence in this survey that remote work specifically helps Nigerian developers reach international pay levels**; that hypothesis would require a larger, targeted sample and information on who employs each respondent.

### Q7. How does the experience–pay relationship differ across roles and arrangements?

Within arrangements, remote workers lead at 6–10 years ($77,986 vs $76,218 hybrid and $60,162 on-site) and increasingly at 11–15 ($100,000 vs $90,982 and $76,513) and 16+ years ($120,000 vs $101,000 and $90,000). At 0–2 years, however, remote is lowest ($24,395 vs $42,774 hybrid and $31,389 on-site). Within roles, engineering managers move from $99,279 at 6–10 years to $143,000 at 16+, while DevOps medians are broadly flat from 11–15 ($95,248) to 16+ ($94,315). Progression is therefore role- and arrangement-dependent, not a single universal curve.

### Q8. How reliable are the observed salary differences?

Reliability was assessed in four ways. First, every comparison reports `n` and a reliability label; only groups with at least 30 respondents are treated as moderate or better. Second, all medians carry 95% bootstrap confidence intervals, and the remote–on-site difference has its own interval. Third, the cleaning funnel is published and the resulting role medians match Stack Overflow's published figures closely, with 16 of 22 roles within 1%. Fourth, the Nigeria result survives an alternative-floor sensitivity check, ranging from 2.6% to 5.2% of the global median. The remaining limitations are structural: self-selection, a small Nigerian sample, overlapping language groups, missing employer information and national PPP factors that cannot capture living costs within countries.

---

## 11. Complete answer to the main question

Compensation in the global technology workforce is strongly stratified. Median total annual pay is $85,118, but it ranges from about $35,777 for respondents with 0–2 years of experience to $106,371 for those with 16+ years, from $67,161 for data analysts to $134,000 for engineering managers, and from $59,748 for on-site workers to $97,422 for fully remote workers. Among the ten requested languages, Go, Rust and Python sit above the global median while PHP sits well below it.

Nigerian respondents are a clear outlier on the downside: a median of $3,442, or 4.0% of the global median and 2.2% of the US median. PPP adjustment raises this to $26,798 international dollars, 17.3% of the US figure, so the gap is real in living-standard terms as well as nominal ones. The finding is robust to the treatment of implausibly low values. Nigerian role and language detail is too thin to identify a reliable high-paying niche. Remote work is associated with a large global pay advantage, but the survey contains no evidence that it closes the gap for Nigerian workers specifically; the Nigerian on-site comparison group has only four respondents.

The most defensible conclusion is that global technology pay rewards seniority, management and certain higher-paying labour markets and arrangements, while Nigerian respondents in this survey remain at a large disadvantage. Because the data are self-selected and observational, these patterns describe differences between groups, not the effect of any single skill or working arrangement.

---

## 12. Executive summary

1. Global median total annual compensation: **$85,118** (n = 12,117; 95% CI $83,788–$85,296).
2. Nigeria median: **$3,442** (n = 54), just **4.0%** of the global median; PPP-adjusted **$26,798** international dollars.
3. Highest-paying well-sampled role: **engineering manager, $134,000** (n = 381).
4. Highest-paying focus language: **Go, $97,806** (n = 1,437).
5. Experience progression: **$35,777 → $106,371** from 0–2 to 16+ years, with the biggest step at 6–10 years.
6. Fully remote workers median **$97,422** versus **$59,748** on-site, a **+63.1%** gap that also holds outside the US.
7. The remote advantage appears from mid-career; at 0–2 years remote is the lowest-paid arrangement.
8. The Nigeria gap survives alternative cleaning floors (2.6%–5.2% of global) and is therefore not an artefact of one filter.
9. All findings are associations from a self-selected survey; sample sizes and confidence intervals are shown throughout.

---

## 13. Static dashboard

A responsive one-page dashboard was built from the final tables using an analytical card layout, index bars, delta chips, confidence intervals and embedded charts. It uses the project palette: primary `#C57E54`, secondary `#BA956D` and background `#EEEBE7`.

- Dashboard entry point (GitHub Pages): [`outputs/dashboard.html`](outputs/dashboard.html)
- PNG image: [`outputs/dashboard.png`](outputs/dashboard.png)

It opens with a method strip and an analytical readout that isolates the nominal/PPP gap, the experience gradient and the remote/on-site spread. The benchmark sections then pair tables with their charts, showing respondent counts, bootstrap intervals, interquartile ranges and global-index scales beside each median. Coverage includes country benchmarks, roles, languages, experience, working arrangements, remote versus on-site, Nigeria detail and the distribution/stratification charts. It is generated by `scripts/build_dashboard.py`.

---

## 14. Limitations and caveats

- Stack Overflow respondents self-select and are not representative of all technology workers.
- The compensation question is optional: 17,396 of 30,903 respondents did not answer it.
- Nigeria has only 54 usable compensation responses; role and language splits are usually below ten respondents.
- The survey's own quality flags are not included in the public CSV, so filters were documented and applied independently. They reproduce published role medians closely but are not identical.
- The USD 1,000 floor affects lower-income countries most; a sensitivity analysis is provided, but the exact Nigerian median remains filter-dependent.
- Programming languages are multi-select. Language groups overlap, and a language's median reflects the mix of roles, seniority and countries among its users.
- Remote workers may be employed by international companies while on-site workers serve local markets. The remote–on-site gap may reflect different labour markets, not an effect of remote work.
- PPP factors are annual national averages from 2025, while survey conversion occurred in mid-2026; PPP figures are supplementary approximations and say nothing about within-country living costs.
- Compensation is total annual pay before tax, including bonuses and perks; it is not basic salary and is not adjusted for hours worked.
- One survey year is used throughout. Survey question wording changes across waves, so no historical pooling is attempted.

---

## 15. Reproducing the analysis

### Dependencies

```bash
python -m pip install -r requirements.txt
```

### Commands

```bash
python scripts/download_data.py
python scripts/download_ppp.py
python scripts/build_dataset.py
python scripts/analyze.py
python scripts/build_charts.py
python scripts/build_dashboard.py
```

`download_data.py` re-fetches the 122 MB survey CSV and verifies its byte size. `build_dataset.py` rebuilds all clean tables, the cleaning log, metadata and the validation table. `analyze.py` regenerates every comparison table and `key_figures.json`. `build_charts.py` and `build_dashboard.py` regenerate the visual outputs; the dashboard PNG requires Playwright with a Chromium browser installed, and the step is skipped gracefully if unavailable.

**Success criterion:** a reader can reproduce every number in this README from `data/clean/`, and can see exactly which filters produced the analysis sample.
