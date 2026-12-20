# Power BI report — Insurance KPI Reporting

**Author:** Varun Nagalla · All data is synthetic.

The Power BI report sits on the same SQL views as the Excel KPI pack, so both always show the same numbers.

## Build it (Power BI Desktop, Windows)

1. Run `python data/generate_data.py` and `python reporting/build_kpi_pack.py`. This writes `exports/*.csv`.
2. **Get data → Text/CSV**: load `data/raw/claims.csv` (as `fact_claims`), `data/raw/policies.csv` (`dim_policy`),
   `data/raw/customers.csv` (`dim_customer`) and `exports/kpi_monthly_line.csv` (`fact_monthly`).
3. **Power Query**: set types (dates as Date, amounts as Fixed decimal), trim text columns, and in `fact_claims`
   replace empty `closed_date` with null.
4. Create `dim_date` with `CALENDAR(DATE(2024,1,1), DATE(2025,12,31))`, add `Month = STARTOFMONTH(dim_date[Date])`,
   and **Mark as date table**.
5. Relationships (single direction): `dim_date[Date]` → `fact_monthly[month_start]`, `dim_policy[policy_id]` →
   `fact_claims[policy_id]`, `dim_customer[customer_id]` → `dim_policy[customer_id]`.
6. Paste the measures from [`dax_measures.dax`](dax_measures.dax) (New measure, one at a time).

## Report pages

| Page | Visuals | Question it answers |
|---|---|---|
| **Executive summary** | Cards: Earned Premium, Incurred Losses, Loss Ratio, Claim Count, Retention Rate, Avg Days to Close; line: Loss Ratio and Loss Ratio 3M Rolling by month | Are we writing profitable business this year? |
| **Lines of business** | Clustered bar: Loss Ratio by line with Loss Ratio Status as conditional colour; line: Earned Premium by month and line | Which line drives losses or growth? |
| **Claims** | Bar: incurred by cause (Cause Rank by Incurred), matrix: Claims per 1,000 Policies and Average Severity by line × quarter, card: Open Claims | What causes our losses, and is frequency or severity moving? |
| **Operations** | Bar: Avg Days to Close by line; table of open claims older than 60 days | Where are claims slow to close? |
| **Customers** | Retention Rate by region, channel and age band (slicers) | Who is renewing and who is leaving? |

The static preview of the executive page is [`assets/kpi_dashboard.png`](../assets/kpi_dashboard.png).
