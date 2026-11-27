# Power BI Dashboard: Build Guide

`python run_pipeline.py` writes 5 CSV files to `powerbi/data/`. This guide turns them into a 3-page dashboard.

## Step 0: Getting Power BI on a Mac
Power BI **Desktop** is Windows-only. Pick one of these options:

| Option | Cost | Notes |
|---|---|---|
| **Power BI Service (web)**: app.powerbi.com | Free with a work/uni account | Sign in with your **Macquarie student email**. You can upload CSVs and build reports in the browser. Data modelling is more limited than Desktop, but it covers this guide. |
| **Parallels Desktop + Windows 11** | Parallels ~A$150/yr (student discount), Windows ARM free to evaluate | Gives you full Power BI Desktop. This is the best experience, and you can save a `.pbix` file to GitHub. |
| **Cloud Windows PC** (e.g. Windows 365, uni virtual lab) | Varies | Check whether Macquarie's virtual desktop includes Power BI. Many unis do. |
| **Tableau Public** (fallback) | Free, runs natively on Mac | Same CSVs and concepts, and dashboards publish to a public link. Listing both tools on your CV is fine. |

---

## Step 1: Load the data
Load all five files from `powerbi/data/`:

| Table | Type | Grain (1 row = ...) |
|---|---|---|
| `dim_customer` | Dimension | a customer (includes `churn_risk`, `risk_band`, `status`) |
| `dim_date` | Dimension | a calendar day |
| `fact_transactions` | Fact | a transaction |
| `fact_monthly_engagement` | Fact | a customer × month of app usage |
| `fact_support_tickets` | Fact | a support ticket |

In Power Query, check the column types: dates as **Date**, amounts as **Decimal**, `churn_risk` as **Decimal**.

## Step 2: Build the model (star schema)
Create these relationships (Model view, then drag column onto column). All are **many-to-one, single direction**:

```
fact_transactions[customer_id]        → dim_customer[customer_id]
fact_monthly_engagement[customer_id]  → dim_customer[customer_id]
fact_support_tickets[customer_id]     → dim_customer[customer_id]
fact_transactions[txn_date]           → dim_date[date]
```
Mark `dim_date` as the **date table** (Table tools → Mark as date table).

## Step 3: DAX measures
Create a blank table called `_Measures` and add these:

```dax
Total Customers = DISTINCTCOUNT ( dim_customer[customer_id] )

Active Customers = CALCULATE ( [Total Customers], dim_customer[status] = "Active" )

Churn Rate % = DIVIDE ( CALCULATE ( [Total Customers], dim_customer[status] = "Churned" ), [Total Customers] )

Fee Revenue = SUM ( fact_transactions[fee_aud] )

Net Deposits = SUM ( fact_transactions[net_flow_aud] )

Failed Txn % =
DIVIDE (
    CALCULATE ( COUNTROWS ( fact_transactions ), fact_transactions[status] = "FAILED" ),
    COUNTROWS ( fact_transactions )
)

Avg CSAT = AVERAGE ( fact_support_tickets[satisfaction_score] )

High Risk Customers = CALCULATE ( [Total Customers], dim_customer[risk_band] = "High" )

Fee Revenue MoM % =
VAR Curr = [Fee Revenue]
VAR Prev = CALCULATE ( [Fee Revenue], DATEADD ( dim_date[date], -1, MONTH ) )
RETURN DIVIDE ( Curr - Prev, Prev )

Net Deposits YTD = TOTALYTD ( [Net Deposits], dim_date[date] )
```
Format `%` measures as Percentage and money measures as Currency (A$).

## Step 4: Dashboard pages

### Page 1: Executive Overview
- **KPI cards** (top row): Total Customers · Active Customers · Churn Rate % · Fee Revenue · Net Deposits
- **Line chart:** Net Deposits by `dim_date[year_month]`
- **Clustered bar:** Fee Revenue by `fact_transactions[product]`
- **Slicers** (one row at the top): Year, State, Plan

### Page 2: Churn Analysis
- **Clustered bar:** Churn Rate % by `acquisition_channel`, legend = `plan`
- **Bar:** Churn Rate % by `age_group`
- **Map / filled map:** Churn Rate % by `state` (set Data category = State or Province)
- **Bar:** Churn Rate % by worst ticket rating (or Avg CSAT by `status`)

### Page 3: Retention Action List
- **Donut:** High Risk Customers by `risk_band`
- **Table:** customer_id, plan, acquisition_channel, last_active_date, churn_risk, filtered to `risk_band = High` and sorted by churn_risk descending
- **Conditional formatting** on `churn_risk` (background colour scale)

### Design tips
- Use one accent colour for "good" and one for "bad", and keep everything else grey.
- Put a title and a one-sentence takeaway on every page, e.g. *"Social Ads users churn 3× more than referrals"*.
- Align visuals to a grid and keep the same position for slicers on every page.

## Step 5: Show it off
- Take a screenshot of each page and save it as `powerbi/screenshots/page1.png` etc., then add them to the README.
- In Desktop, save `powerbi/InvestEase_Dashboard.pbix` and commit it.
- **Publish to web** (if your tenant allows it) or record a 60-second walkthrough GIF/video and link it from your CV/LinkedIn.
