"""Weekly KPI pack: load the CSVs into SQLite, run the KPI views, and publish an Excel workbook + charts.

Replaces a manual "copy into Excel and rebuild the pivot tables" routine with one command.

    python reporting/build_kpi_pack.py
"""
import sqlite3
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mt  # noqa: E402
import pandas as pd  # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW, DB, EXPORTS, ASSETS = ROOT / "data/raw", ROOT / "data/insurance.db", ROOT / "exports", ROOT / "assets"
VIEWS = ["kpi_monthly_line", "kpi_monthly_total", "kpi_cycle_time", "kpi_retention", "kpi_claims_by_cause",
         "dq_checks"]

INK, INK2, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"
LINE_COLORS = {"Auto": "#257de0", "Home": "#f47230", "Renters": "#1baf7a"}   # fixed order: Auto, Home, Renters
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.edgecolor": GRID,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
})
money = mt.FuncFormatter(lambda v, _: f"${v / 1e6:.1f}M" if abs(v) >= 1e6 else f"${v / 1e3:.0f}K")


def load_database() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.executescript((ROOT / "sql/01_schema.sql").read_text())
    for table in ["customers", "policies", "claims"]:
        pd.read_csv(RAW / f"{table}.csv").to_sql(table, con, if_exists="append", index=False)
    con.executescript((ROOT / "sql/02_kpi_views.sql").read_text())
    return con


def read_views(con: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    EXPORTS.mkdir(exist_ok=True)
    out = {}
    for v in VIEWS:
        out[v] = pd.read_sql(f"SELECT * FROM {v}", con)
        out[v].to_csv(EXPORTS / f"{v}.csv", index=False)
    return out


def headline(k: dict[str, pd.DataFrame], year: str = "2025") -> dict[str, float]:
    t = k["kpi_monthly_total"]
    t = t[t["month_start"].str.startswith(year)]
    ret = k["kpi_retention"]
    ret = ret[ret["term_end_year"] == year]
    cyc = k["kpi_cycle_time"]
    return {
        "Earned premium": t["earned_premium"].sum(),
        "Incurred losses": t["incurred"].sum(),
        "Loss ratio": t["incurred"].sum() / t["earned_premium"].sum(),
        "Claims": int(t["claim_count"].sum()),
        "Retention rate": ret["renewed"].sum() / ret["terms_ended"].sum(),
        "Avg days to close": (cyc["avg_days_to_close"] * cyc["closed_claims"]).sum() / cyc["closed_claims"].sum(),
    }


def fmt(name: str, v: float) -> str:
    if name in ("Loss ratio", "Retention rate"):
        return f"{v:.1%}"
    if name in ("Earned premium", "Incurred losses"):
        return f"${v / 1e6:.2f}M"
    if name == "Avg days to close":
        return f"{v:.1f}"
    return f"{v:,.0f}"


def write_excel(k: dict[str, pd.DataFrame], h: dict[str, float]) -> Path:
    path = EXPORTS / "insurance_kpi_pack.xlsx"
    head_fill, head_font = PatternFill("solid", fgColor="1F3B57"), Font(bold=True, color="FFFFFF")
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        summary = pd.DataFrame({"KPI (calendar 2025)": list(h), "Value": [fmt(n, v) for n, v in h.items()]})
        summary.to_excel(xw, sheet_name="Summary", index=False)
        sheets = {"Monthly by line": "kpi_monthly_line", "Monthly total": "kpi_monthly_total",
                  "Claims by cause": "kpi_claims_by_cause", "Retention": "kpi_retention",
                  "Cycle time": "kpi_cycle_time", "Data checks": "dq_checks"}
        for sheet, view in sheets.items():
            k[view].to_excel(xw, sheet_name=sheet, index=False)
        for ws in xw.book.worksheets:
            for cell in ws[1]:
                cell.fill, cell.font = head_fill, head_font
                cell.alignment = Alignment(horizontal="center")
            for i, col in enumerate(ws.columns, 1):
                width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
                ws.column_dimensions[get_column_letter(i)].width = min(max(12, width + 2), 40)
            ws.freeze_panes = "A2"
    return path


def chart_dashboard(k: dict[str, pd.DataFrame], h: dict[str, float]) -> None:
    ml, mt_ = k["kpi_monthly_line"].copy(), k["kpi_monthly_total"].copy()
    ml["month_start"], mt_["month_start"] = pd.to_datetime(ml["month_start"]), pd.to_datetime(mt_["month_start"])
    fig = plt.figure(figsize=(16, 9.4), dpi=120, facecolor=SURFACE)
    gs = fig.add_gridspec(3, 6, height_ratios=[0.5, 2, 2], hspace=0.55, wspace=0.55,
                          left=0.05, right=0.98, top=0.88, bottom=0.07)
    fig.text(0.05, 0.955, "Insurance KPI Dashboard — Personal Lines", fontsize=19, fontweight="bold")
    fig.text(0.05, 0.925, "Calendar 2025 headline · monthly trends Jan 2024 – Dec 2025 · synthetic policies and claims",
             fontsize=10.5, color=INK2)
    for i, (name, v) in enumerate(h.items()):
        ax = fig.add_subplot(gs[0, i])
        ax.axis("off")
        ax.add_patch(plt.Rectangle((0, 0), 1, 1, transform=ax.transAxes, fc="#f4f7fb", ec=GRID))
        ax.text(0.07, 0.58, fmt(name, v), fontsize=19, fontweight="bold", transform=ax.transAxes)
        ax.text(0.07, 0.2, name, fontsize=9.5, color=INK2, transform=ax.transAxes)

    ax = fig.add_subplot(gs[1, :4])
    ax.plot(mt_["month_start"], mt_["loss_ratio"], color="#9a9a9a", lw=1.3, label="Monthly")
    ax.plot(mt_["month_start"], mt_["loss_ratio_rolling_3m"], color="#257de0", lw=2.2, label="3-month rolling")
    ax.yaxis.set_major_formatter(mt.PercentFormatter(1.0))
    ax.set_title("Loss ratio (incurred ÷ earned premium)")
    ax.legend(frameon=False, loc="upper left")

    ax = fig.add_subplot(gs[1, 4:])
    yr = ml[ml["month_start"].dt.year == 2025].groupby("line")[["incurred", "earned_premium"]].sum()
    lr = (yr["incurred"] / yr["earned_premium"]).reindex(list(LINE_COLORS))
    ax.bar(lr.index, lr.values, color=[LINE_COLORS[x] for x in lr.index], width=0.55)
    for i, v in enumerate(lr.values):
        ax.text(i, v + 0.01, f"{v:.0%}", ha="center", fontsize=10)
    ax.yaxis.set_major_formatter(mt.PercentFormatter(1.0))
    ax.set_title("2025 loss ratio by line")

    ax = fig.add_subplot(gs[2, :3])
    for line, c in LINE_COLORS.items():
        d = ml[ml["line"] == line]
        ax.plot(d["month_start"], d["earned_premium"], color=c, lw=2, label=line)
    ax.yaxis.set_major_formatter(money)
    ax.set_ylim(0, ml["earned_premium"].max() * 1.3)
    ax.set_title("Earned premium by month and line")
    ax.legend(frameon=False, ncol=3, loc="upper left")

    ax = fig.add_subplot(gs[2, 3:5])
    cyc = k["kpi_cycle_time"].set_index("line").reindex(list(LINE_COLORS))
    ax.barh(cyc.index, cyc["avg_days_to_close"], color=[LINE_COLORS[x] for x in cyc.index], height=0.55)
    for i, (a, p) in enumerate(zip(cyc["avg_days_to_close"], cyc["p90_days_to_close"], strict=True)):
        ax.text(a + 0.8, i, f"{a:.0f} avg · {p:.0f} p90", va="center", fontsize=9, color=INK2)
    ax.set_xlim(0, cyc["avg_days_to_close"].max() * 1.7)
    ax.invert_yaxis()
    ax.set_title("Days from report to close")

    ax = fig.add_subplot(gs[2, 5])
    ret = k["kpi_retention"]
    ret = ret[ret["term_end_year"] == "2025"].set_index("line").reindex(list(LINE_COLORS))
    ax.bar(ret.index, ret["retention_rate"], color=[LINE_COLORS[x] for x in ret.index], width=0.6)
    ax.set_ylim(0.7, 0.95)
    ax.yaxis.set_major_formatter(mt.PercentFormatter(1.0, decimals=0))
    ax.set_title("Retention 2025")
    fig.text(0.05, 0.012, "Synthetic data only. Rendered by reporting/build_kpi_pack.py from the SQL KPI views; "
             "the interactive report is built in Power BI (powerbi/).", fontsize=8.5, color=INK2)
    fig.savefig(ASSETS / "kpi_dashboard.png", facecolor=SURFACE)
    plt.close(fig)


def chart_causes(k: dict[str, pd.DataFrame]) -> None:
    c = k["kpi_claims_by_cause"].copy()
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4), dpi=120, facecolor=SURFACE)
    for ax, (line, color) in zip(axes, LINE_COLORS.items(), strict=True):
        d = c[c["line"] == line].sort_values("incurred")
        ax.barh(d["cause"], d["incurred"], color=color, height=0.6)
        for i, (v, s) in enumerate(zip(d["incurred"], d["share_of_line_incurred"], strict=True)):
            ax.text(v, i, f"  {s:.0%}", va="center", fontsize=9, color=INK2)
        ax.xaxis.set_major_formatter(money)
        ax.set_xlim(0, d["incurred"].max() * 1.3)
        ax.set_title(f"{line}: incurred by cause")
    fig.text(0.01, 0.01, "Synthetic data only. Share = cause's share of the line's incurred losses (window function).",
             fontsize=8.5, color=INK2)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(ASSETS / "claims_by_cause.png", facecolor=SURFACE)
    plt.close(fig)


def main() -> int:
    con = load_database()
    k = read_views(con)
    failing = k["dq_checks"][k["dq_checks"]["failing_rows"] > 0]
    if len(failing):
        print("Data checks failed, KPI pack not published:\n", failing.to_string(index=False))
        return 1
    h = headline(k)
    ASSETS.mkdir(exist_ok=True)
    print("wrote", write_excel(k, h).relative_to(ROOT))
    chart_dashboard(k, h)
    chart_causes(k)
    print("wrote assets/kpi_dashboard.png, assets/claims_by_cause.png")
    for n, v in h.items():
        print(f"  {n:18} {fmt(n, v)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
