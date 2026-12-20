# Getting started — a beginner's step-by-step guide

**Project:** Insurance KPI Reporting · **Author:** Varun Nagalla

This guide assumes you have never run this project before. Everything uses **synthetic (fake) data**.

---

## 1. What does this project do?

An insurance company sells Auto, Home and Renters policies. Managers want to know every week:
*Are we making money on the policies we sell? What is causing claims? How fast do we close them? Are
customers renewing?*

```
Step 1  generate_data.py     makes fake customers, policies and claims (CSV files)
Step 2  01_schema.sql        creates the tables in a small SQLite database file
Step 3  02_kpi_views.sql     calculates the KPIs with SQL and runs data checks
Step 4  build_kpi_pack.py    if the checks pass, writes an Excel workbook and chart images
Step 5  Power BI             (optional) the same numbers as an interactive report
```

| Word | Plain meaning |
|---|---|
| **Premium** | What the customer pays for the policy |
| **Earned premium** | The part of the premium that belongs to the months already covered |
| **Incurred losses** | What the claims cost |
| **Loss ratio** | Losses ÷ earned premium. 40% means 40 cents of every premium dollar went to claims |
| **Frequency / severity** | How *often* claims happen / how *expensive* each one is |
| **Retention** | Share of customers who renewed |
| **View** | A saved SQL query that behaves like a table |

## 2. Install the tools (one time)

1. **Python 3.10+** — https://www.python.org/downloads/ (Windows: tick "Add Python to PATH").
2. **Git** — https://git-scm.com/downloads
3. Optional: **Power BI Desktop** (Windows, free) and **DB Browser for SQLite** to look inside the database.

## 3. Download (clone) the project

```bash
git clone https://github.com/VarunNagalla/insurance-kpi-powerbi-reporting.git
cd insurance-kpi-powerbi-reporting
```

No Git? **Code → Download ZIP** on the GitHub page, unzip, and open a terminal in the folder.

## 4. Install the Python packages

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 5. Get the data

```bash
python data/generate_data.py
```

This creates `data/raw/customers.csv`, `policies.csv` and `claims.csv`. Open them in Excel to see what they hold.

## 6. Build the KPI pack

```bash
python reporting/build_kpi_pack.py
```

What happens:

1. The CSV files are loaded into `data/insurance.db` (SQLite).
2. The SQL views calculate the KPIs.
3. The **data checks** run. If any check finds a bad row, the script stops and tells you which check failed.
4. Otherwise it writes `exports/insurance_kpi_pack.xlsx` and `assets/kpi_dashboard.png`, `assets/claims_by_cause.png`.

Open the Excel file: the **Summary** sheet has the headline numbers; the other sheets have the detail.

## 7. Look at the SQL yourself

Open `data/insurance.db` in DB Browser for SQLite and run:

```sql
SELECT * FROM kpi_monthly_total;                 -- monthly loss ratio with 3-month rolling average
SELECT * FROM kpi_claims_by_cause ORDER BY line, rank_in_line;
SELECT * FROM dq_checks;                         -- every row should show 0
```

Then read `sql/02_kpi_views.sql` — each view has a comment explaining what it calculates.

## 8. Build the Power BI report (optional, Windows)

Follow [`powerbi/README.md`](powerbi/README.md): load the CSVs, create the date table and relationships, and paste
the measures from `powerbi/dax_measures.dax`.

## 9. Run the tests

```bash
pytest -q
```

## 10. Common problems

| Problem | Fix |
|---|---|
| `python` not found | Try `python3`, or reinstall Python with "Add to PATH" |
| `No module named openpyxl` | Activate the virtual environment, then `pip install -r requirements.txt` |
| `FileNotFoundError: data/raw/...` | Run `python data/generate_data.py` first |
| Excel file is locked | Close it in Excel before running the build again |
