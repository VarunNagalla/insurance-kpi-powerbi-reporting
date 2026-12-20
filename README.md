# Insurance KPI Reporting — SQL, Python Automation & Power BI

**Author:** Varun Nagalla · Data Analyst | Data Engineer · Greater Chicago Area · [LinkedIn](https://www.linkedin.com/in/varunnagalla007)

[![CI](https://github.com/VarunNagalla/insurance-kpi-powerbi-reporting/actions/workflows/ci.yml/badge.svg)](https://github.com/VarunNagalla/insurance-kpi-powerbi-reporting/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![SQL](https://img.shields.io/badge/SQL-CTEs%20%7C%20window%20functions-336791)
![Python](https://img.shields.io/badge/Python-pandas%20%7C%20openpyxl-3776AB?logo=python&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-DAX-F2C811?logo=powerbi&logoColor=black)
![Data](https://img.shields.io/badge/data-100%25%20synthetic-blueviolet)

A BI analyst project for a personal-lines insurer (Auto, Home, Renters). SQL views calculate the core
insurance KPIs — **earned premium, loss ratio, claim frequency and severity, cycle time and retention** — a
Python job turns them into a formatted **weekly Excel KPI pack** with charts in one command, and a documented
**Power BI** report sits on the same views so every audience sees the same numbers.

> **New here?** Follow [GETTING_STARTED.md](GETTING_STARTED.md): install, clone, generate the data, build the pack.

> **All data is synthetic** (seeded generator, 4,000 fictional customers). No real policyholders, employer or
> client data. The figures below are outputs of that generator, not business results.

## Dashboard (static preview)

![Insurance KPI dashboard](assets/kpi_dashboard.png)

![Incurred losses by cause](assets/claims_by_cause.png)

<sub>Rendered by `reporting/build_kpi_pack.py` from the SQL views and refreshed by the [Chart images](.github/workflows/charts.yml) workflow.</sub>

## Business problem

Every week, managers reviewed policy and claims KPIs from a workbook that someone rebuilt by hand: export,
paste, refresh pivots, fix formulas. It was slow and numbers sometimes differed between versions. This
project moves the logic into **tested SQL views**, adds **data checks that block publishing** if the inputs
look wrong, and produces the workbook and charts automatically.

## Architecture

```mermaid
flowchart LR
    G[generate_data.py<br/>customers, policies,<br/>claims CSV] --> D[(SQLite<br/>01_schema.sql)]
    D --> V[02_kpi_views.sql<br/>KPI views + dq_checks]
    V --> C{data checks<br/>all zero?}
    C -- no --> X[stop, print failing checks]
    C -- yes --> E[insurance_kpi_pack.xlsx<br/>7 formatted sheets]
    C -- yes --> P[assets/*.png charts]
    V --> B[Power BI report<br/>DAX measures]
```

## KPIs and how they are calculated

| KPI | Definition | Where |
|---|---|---|
| Earned premium | Each policy earns 1/12 of its annual premium in every month it is in force | `kpi_monthly_line` |
| Loss ratio | Incurred losses ÷ earned premium | `kpi_monthly_line`, `kpi_monthly_total` |
| Rolling 3-month loss ratio | Window `ROWS BETWEEN 2 PRECEDING AND CURRENT ROW` (sum ÷ sum, not average of ratios) | `kpi_monthly_total` |
| Year-over-year change | `LAG(..., 12)` | `kpi_monthly_total` |
| Claim frequency | Claims per 1,000 policies in force | `kpi_monthly_line` |
| Average severity | Incurred ÷ approved claims | `kpi_monthly_line` |
| Cycle time | Days reported → closed; average and 90th percentile via `NTILE(10)` | `kpi_cycle_time` |
| Retention | Renewed terms ÷ terms ended | `kpi_retention` |
| Loss drivers | Incurred by cause, share of line and `RANK()` | `kpi_claims_by_cause` |

**Data checks** (`dq_checks` view) must all return 0 before the pack is published: claims without a policy,
claims reported before the loss, closed claims without a close date, losses outside the policy term, and denied
claims with an incurred amount.

## Demo output (synthetic, calendar 2025)

| Earned premium | Incurred losses | Loss ratio | Claims | Retention | Avg days to close |
|:---:|:---:|:---:|:---:|:---:|:---:|
| $5.02M | $1.88M | 37.5% | 405 | 86.2% | 32.9 |

## Excel KPI pack

`exports/insurance_kpi_pack.xlsx` has a **Summary** sheet plus Monthly by line, Monthly total, Claims by cause,
Retention, Cycle time and Data checks — with styled headers, frozen panes and sized columns, ready to email.

## Power BI

[`powerbi/`](powerbi/) contains 18 DAX measures (loss ratio, rolling 3M with `DATESINPERIOD`, prior year with
`SAMEPERIODLASTYEAR`, `TOTALYTD`, `RANKX`, a status measure for conditional formatting) and a page-by-page build
guide. The `.pbix` itself is built in Power BI Desktop by following that guide.

## How to run

```bash
git clone https://github.com/VarunNagalla/insurance-kpi-powerbi-reporting.git
cd insurance-kpi-powerbi-reporting
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python data/generate_data.py          # data/raw/*.csv
python reporting/build_kpi_pack.py    # data checks -> exports/insurance_kpi_pack.xlsx + assets/*.png
pytest -q                             # 8 tests
```

## Tests

The generator is deterministic; every data check passes; each line has 24 months; loss ratio equals its parts;
the rolling window matches a hand calculation; total incurred ties out to the claims table; cause shares sum to
100% and ranks start at 1; retention stays between 0 and 1.

## Repository layout

```
data/generate_data.py          synthetic customers, policies (with renewals) and claims
sql/01_schema.sql              tables with keys and CHECK constraints
sql/02_kpi_views.sql           KPI views and data checks
reporting/build_kpi_pack.py    load -> check -> Excel pack -> charts
powerbi/                       DAX measures + report build guide
tests/                         pytest
assets/                        chart images (generated)
```

## Skills demonstrated

**SQL** (CTEs, recursive CTE calendar, window functions: rolling, `LAG`, `NTILE`, `RANK`, share of total) ·
**Insurance KPIs** (earned premium, loss ratio, frequency, severity, retention, cycle time) · **Python
automation** (pandas, openpyxl) · **Power BI / DAX** · **data quality gates** · **pytest** · **GitHub Actions**

## Author

**Varun Nagalla** — Data Analyst | Data Engineer, Greater Chicago Area ·
[LinkedIn](https://www.linkedin.com/in/varunnagalla007) · [GitHub](https://github.com/VarunNagalla)

## License

[MIT](LICENSE)
