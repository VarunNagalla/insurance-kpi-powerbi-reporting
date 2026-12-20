import pandas as pd
import pytest


def q(con, sql):
    return pd.read_sql(sql, con)


def test_generator_is_deterministic(tmp_path):
    from generate_data import generate

    a = generate(seed=3, n_customers=100, out=str(tmp_path / "a"))
    b = generate(seed=3, n_customers=100, out=str(tmp_path / "b"))
    for k in a:
        pd.testing.assert_frame_equal(a[k], b[k])


def test_data_checks_all_pass(con):
    assert q(con, "SELECT SUM(failing_rows) AS n FROM dq_checks")["n"][0] == 0


def test_monthly_view_covers_24_months_per_line(con):
    df = q(con, "SELECT line, COUNT(*) AS n FROM kpi_monthly_line GROUP BY line")
    assert set(df["line"]) == {"Auto", "Home", "Renters"}
    assert (df["n"] == 24).all()


def test_loss_ratio_matches_its_parts(con):
    df = q(con, "SELECT * FROM kpi_monthly_total")
    expected = (df["incurred"] / df["earned_premium"]).round(4)
    assert (abs(df["loss_ratio"] - expected) < 1e-4).all()


def test_rolling_loss_ratio_window(con):
    df = q(con, "SELECT * FROM kpi_monthly_total ORDER BY month_start")
    i = 5
    w = df.iloc[i - 2:i + 1]
    assert df["loss_ratio_rolling_3m"][i] == pytest.approx(w["incurred"].sum() / w["earned_premium"].sum(), abs=1e-4)


def test_incurred_ties_out_to_claims_table(con):
    total_view = q(con, "SELECT SUM(incurred) AS s FROM kpi_monthly_line")["s"][0]
    total_raw = q(con, "SELECT SUM(incurred_amount) AS s FROM claims")["s"][0]
    assert total_view == pytest.approx(total_raw, rel=1e-6)


def test_cause_shares_sum_to_one_and_rank_starts_at_one(con):
    df = q(con, "SELECT * FROM kpi_claims_by_cause")
    assert df.groupby("line")["share_of_line_incurred"].sum().round(2).eq(1.0).all()
    assert df.groupby("line")["rank_in_line"].min().eq(1).all()


def test_retention_rate_between_zero_and_one(con):
    df = q(con, "SELECT * FROM kpi_retention")
    assert df["retention_rate"].between(0, 1).all()
    assert (df["renewed"] <= df["terms_ended"]).all()
