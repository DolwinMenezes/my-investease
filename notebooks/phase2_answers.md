# Phase 2: Understanding the data

## Q1. The 4 tables (what one row means)
| Table | One row = | Key columns |
|---|---|---|
| `customers` | one customer who signed up | customer_id, signup_date, age, state, acquisition_channel, plan, risk_profile |
| `transactions` | one money event: a BUY, SELL, DEPOSIT or WITHDRAWAL | txn_id, customer_id, txn_date, product, amount_aud, fee_aud, status |
| `app_sessions` | one time a customer opened the app | session_id, customer_id, session_date, duration_min |
| `support_tickets` | one complaint/question sent to customer support | ticket_id, customer_id, created_date, category, resolution_hours, satisfaction_score |

`customer_id` links all 4 tables together.

## Q2. What makes a customer more likely to churn (leave)?
1. Being on the **Free** plan (Premium users stay longer)
2. **Low engagement**: rarely opening the app
3. Coming from **Social Ads** (Referral customers stay the longest)
4. A **bad support experience**: a slow fix or a 1–2 star rating
5. **Failed transactions**

Bonus: customers **under 25** churn slightly more. Premium plan and Referral **reduce** churn.

## Q3. The 7 data problems added on purpose
| # | Problem | Table | Example |
|---|---|---|---|
| 1 | Missing ages | customers | empty age |
| 2 | Impossible ages | customers | 0, 150, 999, -5 |
| 3 | Inconsistent state names | customers | "nsw", "New South Wales", "Victoria", "Qld" |
| 4 | Duplicate customers | customers | same customer twice |
| 5 | Messy product names | transactions | " etf" instead of "ETF" |
| 6 | Negative amounts | transactions | -860.51 |
| 7 | Duplicate transactions | transactions | same txn_id twice |

In Phase 3 I'll find these with pandas; in Phase 4 I'll fix them.
