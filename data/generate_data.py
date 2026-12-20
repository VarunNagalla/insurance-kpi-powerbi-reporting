"""Generate synthetic personal-lines insurance data: customers, policies, monthly premiums and claims.

Seeded, so every run produces the same CSV files in data/raw/.

    python data/generate_data.py --seed 11
"""
import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

LINES = {"Auto": (1350, 0.21, 4200), "Home": (1650, 0.07, 9800), "Renters": (210, 0.04, 2100)}
#        line: (base annual premium, yearly claim probability, mean claim severity)
REGIONS = ["North", "South", "East", "West"]
CHANNELS = ["Agent", "Online", "Phone"]
CAUSES = {"Auto": ["Collision", "Comprehensive", "Liability", "Glass"],
          "Home": ["Water damage", "Wind/Hail", "Fire", "Theft"],
          "Renters": ["Theft", "Water damage", "Liability"]}
START, END = date(2024, 1, 1), date(2025, 12, 31)


def generate(seed: int = 11, n_customers: int = 4000, out: str = "data/raw") -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)

    customers = pd.DataFrame({
        "customer_id": [f"CU{10000 + i}" for i in range(n_customers)],
        "region": rng.choice(REGIONS, n_customers, p=[0.3, 0.25, 0.25, 0.2]),
        "channel": rng.choice(CHANNELS, n_customers, p=[0.55, 0.3, 0.15]),
        "age_band": rng.choice(["18-29", "30-44", "45-59", "60+"], n_customers, p=[0.2, 0.32, 0.28, 0.2]),
    })

    rows, pid = [], 0
    for c in customers.itertuples():
        for line in rng.choice(list(LINES), size=rng.choice([1, 2], p=[0.65, 0.35]), replace=False):
            base = LINES[line][0] * rng.uniform(0.7, 1.4)
            eff = START - timedelta(days=365) + timedelta(days=int(rng.integers(0, 3 * 365)))  # new business 2023-2025
            term = 0
            while True:  # yearly renewals until the customer lapses or the window ends
                term_start = eff + timedelta(days=365 * term)
                if term_start > END:
                    break
                renewed = rng.random() < 0.86
                rows.append((f"PO{200000 + pid}", c.customer_id, line, term_start.isoformat(),
                             (term_start + timedelta(days=364)).isoformat(),
                             round(base * (1.05 ** term), 2), "Renewed" if renewed else "Lapsed"))
                pid += 1
                term += 1
                if not renewed:
                    break
    policies = pd.DataFrame(rows, columns=["policy_id", "customer_id", "line", "term_start", "term_end",
                                           "annual_premium", "renewal_status"])

    claims, cid = [], 0
    for p in policies.itertuples():
        _, prob, sev = LINES[p.line]
        for _ in range(rng.poisson(prob)):
            loss = date.fromisoformat(p.term_start) + timedelta(days=int(rng.integers(0, 365)))
            if loss > END or loss < START:
                continue
            reported = loss + timedelta(days=int(rng.integers(0, 12)))
            closed_days = int(rng.gamma(2.2, 14 if p.line != "Home" else 22))
            closed = reported + timedelta(days=closed_days)
            status = "Closed" if closed <= END else "Open"
            denied = rng.random() < 0.08
            incurred = 0.0 if denied else round(float(rng.lognormal(np.log(sev) - 0.5, 1.0)), 2)
            claims.append((f"CL{500000 + cid}", p.policy_id, p.line, rng.choice(CAUSES[p.line]),
                           loss.isoformat(), reported.isoformat(), closed.isoformat() if status == "Closed" else None,
                           status, "Denied" if denied else "Approved", incurred))
            cid += 1
    claims = pd.DataFrame(claims, columns=["claim_id", "policy_id", "line", "cause", "loss_date", "reported_date",
                                           "closed_date", "status", "decision", "incurred_amount"])

    data = {"customers": customers, "policies": policies, "claims": claims}
    for name, df in data.items():
        df.to_csv(out_dir / f"{name}.csv", index=False)
    return data


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--out", default="data/raw")
    a = ap.parse_args()
    for k, v in generate(a.seed, out=a.out).items():
        print(f"{k}: {len(v):,} rows")
