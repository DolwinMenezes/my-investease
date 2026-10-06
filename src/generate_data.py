"""
Step 1 — Generate a realistic (synthetic) dataset for "InvestEase",
a fictional Australian investment app.

Why synthetic? Real customer data is confidential. Generating our own lets us
publish everything on GitHub, and because WE decide how customers behave, we
can check later whether our analysis actually discovers those patterns.

Hidden "truths" baked into the simulation (your analysis should find them):
  * Free-plan users churn more than Premium users.
  * Low-engagement users (few app sessions) churn more.
  * Customers acquired through Social Ads churn more than Referrals.
  * A bad support experience (slow fix / low rating) increases churn.
  * Failed transactions increase churn.

We also inject messy data (duplicates, typos, missing values, bad numbers)
into the RAW files, because cleaning data is a big part of a real analyst job.

Run:  python src/generate_data.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_CUSTOMERS = 5000
START = pd.Timestamp("2024-01-01")
SNAPSHOT = pd.Timestamp("2026-06-30")  # "today" in our dataset

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

STATES = ["NSW", "VIC", "QLD", "WA", "SA", "TAS", "ACT", "NT"]
STATE_WEIGHTS = [0.32, 0.26, 0.20, 0.10, 0.07, 0.02, 0.02, 0.01]
CHANNELS = ["Organic Search", "Social Ads", "Referral", "Partner Bank", "App Store"]
CHANNEL_WEIGHTS = [0.25, 0.30, 0.15, 0.10, 0.20]
CHANNEL_CHURN_EFFECT = {
    "Organic Search": 0.0,
    "Social Ads": 0.45,
    "Referral": -0.5,
    "Partner Bank": -0.2,
    "App Store": 0.15,
}
PRODUCTS = ["ETF", "Shares", "Managed Funds", "Crypto"]
PRODUCT_WEIGHTS = [0.40, 0.30, 0.15, 0.15]
PRODUCT_MEAN_AMOUNT = {"ETF": 900, "Shares": 1200, "Managed Funds": 2500, "Crypto": 400}
FEE_RATE = {"ETF": 0.002, "Shares": 0.005, "Managed Funds": 0.008, "Crypto": 0.01}
TICKET_CATEGORIES = ["Login Issue", "Payment Failed", "KYC Verification", "Withdrawal Delay", "App Bug", "General Query"]


def _random_day_in_month(rng, month_start, n):
    days_in_month = month_start.days_in_month
    return month_start + pd.to_timedelta(rng.integers(0, days_in_month, n), unit="D")


def generate_customers(rng):
    signup = START + pd.to_timedelta(
        rng.integers(0, (pd.Timestamp("2026-03-31") - START).days, N_CUSTOMERS), unit="D"
    )
    customers = pd.DataFrame(
        {
            "customer_id": [f"C{i:05d}" for i in range(1, N_CUSTOMERS + 1)],
            "signup_date": signup.normalize(),
            "age": np.clip(rng.normal(36, 11, N_CUSTOMERS).round(), 18, 80).astype(int),
            "state": rng.choice(STATES, N_CUSTOMERS, p=STATE_WEIGHTS),
            "acquisition_channel": rng.choice(CHANNELS, N_CUSTOMERS, p=CHANNEL_WEIGHTS),
            "plan": rng.choice(["Free", "Premium"], N_CUSTOMERS, p=[0.72, 0.28]),
            "risk_profile": rng.choice(["Conservative", "Balanced", "Growth", "High Growth"], N_CUSTOMERS, p=[0.2, 0.35, 0.3, 0.15]),
        }
    )
    # Hidden trait: how engaged each customer is (never exported, only used to simulate)
    customers["hidden_engagement"] = rng.lognormal(mean=0.0, sigma=0.6, size=N_CUSTOMERS)
    return customers


def simulate_activity(rng, customers):
    """Simulate customers month by month until they churn or the snapshot date."""
    sessions, txns, tickets = [], [], []
    months = pd.date_range(START, SNAPSHOT, freq="MS")

    for c in customers.itertuples(index=False):
        eng = c.hidden_engagement
        bad_experience = 0.0
        failed_recent = 0
        for m in months:
            if m < c.signup_date.replace(day=1):
                continue

            # Monthly probability of churning, built from the hidden truths above
            logit = (
                -3.4
                + (0.7 if c.plan == "Free" else -0.3)
                - 0.9 * np.log(eng)
                + CHANNEL_CHURN_EFFECT[c.acquisition_channel]
                + (0.25 if c.age < 25 else 0.0)
                + bad_experience
                + 0.35 * failed_recent
            )
            if m > c.signup_date and rng.random() < 1 / (1 + np.exp(-logit)):
                break  # customer churned: no more activity from here on

            # App sessions this month
            n_sess = rng.poisson(6 * eng)
            if n_sess:
                dates = _random_day_in_month(rng, m, n_sess)
                dur = np.round(rng.gamma(2.0, 3.0 * min(eng, 3), n_sess), 1)
                sessions.append(pd.DataFrame({"customer_id": c.customer_id, "session_date": dates, "duration_min": dur}))

            # Transactions this month
            n_txn = rng.poisson(1.6 * eng * (1.4 if c.plan == "Premium" else 1.0))
            failed_recent = 0
            if n_txn:
                product = rng.choice(PRODUCTS, n_txn, p=PRODUCT_WEIGHTS)
                txn_type = rng.choice(["BUY", "SELL", "DEPOSIT", "WITHDRAWAL"], n_txn, p=[0.45, 0.15, 0.3, 0.1])
                mean_amt = np.array([PRODUCT_MEAN_AMOUNT[p] for p in product])
                amount = np.round(rng.lognormal(np.log(mean_amt), 0.7), 2)
                status = rng.choice(["SUCCESS", "FAILED"], n_txn, p=[0.95, 0.05])
                failed_recent = int((status == "FAILED").sum())
                fee = np.where(
                    np.isin(txn_type, ["BUY", "SELL"]) & (status == "SUCCESS"),
                    np.round(amount * np.array([FEE_RATE[p] for p in product]), 2),
                    0.0,
                )
                txns.append(
                    pd.DataFrame(
                        {
                            "customer_id": c.customer_id,
                            "txn_date": _random_day_in_month(rng, m, n_txn),
                            "product": product,
                            "txn_type": txn_type,
                            "amount_aud": amount,
                            "fee_aud": fee,
                            "status": status,
                        }
                    )
                )

            # Support tickets this month
            if rng.random() < 0.08 + 0.1 * failed_recent:
                resolved_hours = round(float(rng.gamma(2, 14)), 1)
                satisfaction = int(np.clip(round(5 - resolved_hours / 20 + rng.normal(0, 0.8)), 1, 5))
                tickets.append(
                    {
                        "customer_id": c.customer_id,
                        "created_date": _random_day_in_month(rng, m, 1)[0],
                        "category": rng.choice(TICKET_CATEGORIES),
                        "resolution_hours": resolved_hours,
                        "satisfaction_score": satisfaction,
                    }
                )
                bad_experience = 0.6 if satisfaction <= 2 else bad_experience * 0.5
            else:
                bad_experience *= 0.7

    sessions = pd.concat(sessions, ignore_index=True)
    sessions = sessions[sessions["session_date"] <= SNAPSHOT]
    txns = pd.concat(txns, ignore_index=True)
    txns = txns[txns["txn_date"] <= SNAPSHOT]
    tickets = pd.DataFrame(tickets)
    tickets = tickets[tickets["created_date"] <= SNAPSHOT]

    # Activity can't happen before signup (signup may be mid-month)
    signup = customers.set_index("customer_id")["signup_date"]
    sessions = sessions[sessions["session_date"] >= sessions["customer_id"].map(signup)]
    txns = txns[txns["txn_date"] >= txns["customer_id"].map(signup)]
    tickets = tickets[tickets["created_date"] >= tickets["customer_id"].map(signup)]

    sessions = sessions.sort_values("session_date").reset_index(drop=True)
    sessions.insert(0, "session_id", [f"S{i:07d}" for i in range(1, len(sessions) + 1)])
    txns = txns.sort_values("txn_date").reset_index(drop=True)
    txns.insert(0, "txn_id", [f"T{i:07d}" for i in range(1, len(txns) + 1)])
    tickets = tickets.sort_values("created_date").reset_index(drop=True)
    tickets.insert(0, "ticket_id", [f"K{i:05d}" for i in range(1, len(tickets) + 1)])
    # Some customers never answer the satisfaction survey (realistic missing data)
    tickets.loc[rng.random(len(tickets)) < 0.15, "satisfaction_score"] = np.nan
    return sessions, txns, tickets


def make_messy(rng, customers, txns):
    """Inject the kind of data-quality problems you see in real systems."""
    customers = customers.drop(columns="hidden_engagement").copy()
    customers["age"] = customers["age"].astype("float")

    # 1. Missing ages (customer skipped the field)
    customers.loc[rng.random(len(customers)) < 0.03, "age"] = np.nan
    # 2. Impossible ages (data-entry errors)
    bad = rng.choice(len(customers), 8, replace=False)
    customers.loc[bad, "age"] = rng.choice([0, 150, 999, -5], 8)
    # 3. Inconsistent state labels
    variants = {"NSW": ["nsw", "New South Wales", " NSW"], "VIC": ["vic", "Victoria"], "QLD": ["Qld", "Queensland"]}
    for code, options in variants.items():
        idx = customers.index[(customers["state"] == code) & (rng.random(len(customers)) < 0.05)]
        customers.loc[idx, "state"] = rng.choice(options, len(idx))
    # 4. Duplicate customer rows (e.g. double-submitted forms)
    customers = pd.concat([customers, customers.sample(40, random_state=SEED)], ignore_index=True)

    # 5. Product names with inconsistent case / whitespace
    idx = txns.sample(frac=0.03, random_state=SEED).index
    txns.loc[idx, "product"] = txns.loc[idx, "product"].str.lower().radd(" ")
    # 6. Negative amounts (sign bug from an upstream system)
    idx = txns.sample(frac=0.003, random_state=SEED + 1).index
    txns.loc[idx, "amount_aud"] = -txns.loc[idx, "amount_aud"]
    # 7. Duplicate transactions (same event loaded twice)
    txns = pd.concat([txns, txns.sample(frac=0.005, random_state=SEED + 2)], ignore_index=True)
    return customers, txns


def main():
    rng = np.random.default_rng(SEED)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    customers = generate_customers(rng)
    sessions, txns, tickets = simulate_activity(rng, customers)
    customers, txns = make_messy(rng, customers, txns)

    customers.to_csv(RAW_DIR / "customers.csv", index=False)
    txns.to_csv(RAW_DIR / "transactions.csv", index=False)
    sessions.to_csv(RAW_DIR / "app_sessions.csv", index=False)
    tickets.to_csv(RAW_DIR / "support_tickets.csv", index=False)

    for name, df in [("customers", customers), ("transactions", txns), ("app_sessions", sessions), ("support_tickets", tickets)]:
        print(f"{name:<16} {len(df):>8,} rows")


if __name__ == "__main__":
    main()
