-- Insurance KPI reporting: tables (SQLite; standard SQL that also runs on PostgreSQL with minor type changes)
DROP TABLE IF EXISTS claims;
DROP TABLE IF EXISTS policies;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    region      TEXT NOT NULL,
    channel     TEXT NOT NULL,
    age_band    TEXT NOT NULL
);

CREATE TABLE policies (
    policy_id      TEXT PRIMARY KEY,
    customer_id    TEXT NOT NULL REFERENCES customers (customer_id),
    line           TEXT NOT NULL CHECK (line IN ('Auto', 'Home', 'Renters')),
    term_start     DATE NOT NULL,
    term_end       DATE NOT NULL,
    annual_premium NUMERIC(12, 2) NOT NULL CHECK (annual_premium > 0),
    renewal_status TEXT NOT NULL CHECK (renewal_status IN ('Renewed', 'Lapsed'))
);

CREATE TABLE claims (
    claim_id        TEXT PRIMARY KEY,
    policy_id       TEXT NOT NULL REFERENCES policies (policy_id),
    line            TEXT NOT NULL,
    cause           TEXT NOT NULL,
    loss_date       DATE NOT NULL,
    reported_date   DATE NOT NULL,
    closed_date     DATE,
    status          TEXT NOT NULL CHECK (status IN ('Open', 'Closed')),
    decision        TEXT NOT NULL CHECK (decision IN ('Approved', 'Denied')),
    incurred_amount NUMERIC(14, 2) NOT NULL CHECK (incurred_amount >= 0)
);

CREATE INDEX ix_policies_dates ON policies (term_start, term_end);
CREATE INDEX ix_claims_loss ON claims (loss_date);
