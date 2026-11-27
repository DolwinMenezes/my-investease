# Finish-Today Plan (about 6 hours)

To finish in one day, you'll **copy each finished piece from the answer key**, then **run it**, **read what it does**, and **save it**. Tick each box as you go by changing `[ ]` to `[x]`. If you get lost, scroll to the first box that isn't ticked.

> ⚠️ This goes on your CV, so you must be able to **explain** every part. Don't skip the "Understand it" boxes. Interviewers will ask.

**Before every part:** check the VS Code terminal line starts with `(.venv)` and ends with `my-investease %`.

To save typing, run this once in each new terminal. It creates a shortcut called `$KEY` that points to the answer key folder:
```bash
KEY=~/Projects/fintech-customer-analytics
```

---

## PART 1: Clean the data (45 min)
- [ ] Copy the cleaning code:
```bash
cp $KEY/src/clean.py src/
```
- [ ] Run it:
```bash
python src/clean.py
```
You should see "customers raw 5,040 -> clean 5,000" and "Loaded into data/processed/investease.db".
- [ ] Copy the cleaning tests:
```bash
cp $KEY/tests/conftest.py $KEY/tests/test_clean.py tests/
```
- [ ] Run the tests:
```bash
pytest tests/test_clean.py -v
```
You should see 8 **PASSED** in green.
- [ ] **Understand it:** open `src/clean.py`. Find where each of the 7 problems from Phase 2 gets fixed. (Hint: duplicates → `drop_duplicates`, states → `STATE_ALIASES`, ages → `between`, negatives → `.abs()`.)
- [ ] Save:
```bash
git add . && git commit -m "Data cleaning and unit tests"
```

## PART 2: SQL analysis (1.5 hours, the most important part)
- [ ] Copy the 10 queries and the runner:
```bash
cp $KEY/sql/*.sql sql/ && cp $KEY/src/run_sql.py src/
```
- [ ] Run them all:
```bash
python src/run_sql.py
```
- [ ] **Understand it:** open each file in `sql/` and read the comment at the top. Then run one yourself in the database:
```bash
sqlite3 -header -column data/processed/investease.db < sql/05_churn_by_segment.sql
```
- [ ] **Write ONE query yourself.** Open the database:
```bash
sqlite3 -header -column data/processed/investease.db
```
then type this and press Enter:
```sql
SELECT plan, COUNT(*) AS customers, ROUND(AVG(age), 1) AS avg_age FROM customers GROUP BY plan;
```
Type `.quit` to exit.
- [ ] Save:
```bash
git add . && git commit -m "10 SQL business analyses"
```

## PART 3: Charts and story (45 min)
- [ ] Copy the chart style and the first two notebooks:
```bash
cp $KEY/src/viz_style.py src/ && cp $KEY/notebooks/01_data_cleaning_and_eda.ipynb $KEY/notebooks/02_sql_analysis.ipynb notebooks/
```
- [ ] Open `notebooks/01_data_cleaning_and_eda.ipynb` → **Select Kernel → .venv** → click **Run All** at the top. Read the text between the code cells.
- [ ] Do the same for `notebooks/02_sql_analysis.ipynb`.
- [ ] **Understand it:** be able to say the 3 main findings out loud (retention ~46% after 12 months; Social Ads + Free churn most; bad support raises churn).
- [ ] Save:
```bash
git add . && git commit -m "EDA and SQL analysis notebooks"
```

## PART 4: Churn prediction model (1 hour)
- [ ] Copy the model code:
```bash
cp $KEY/src/features.py $KEY/src/churn_model.py src/
```
- [ ] Train it:
```bash
python src/churn_model.py
```
You should see a table with roc_auc ≈ **0.87**.
- [ ] Copy and run the notebook:
```bash
cp $KEY/notebooks/03_churn_model.ipynb notebooks/
```
Open it → **Select Kernel → .venv** → **Run All**.
- [ ] **Understand it:** be able to explain these 3 things:
  1. **Churn** = active Jan–Mar, then no activity Apr–Jun.
  2. **Data leakage** = using future information by mistake. We avoid it by only using data from *before* the cutoff date.
  3. **Result:** contacting the riskiest 20% of customers reaches about 72% of the people who would leave.
- [ ] Save:
```bash
git add . && git commit -m "Churn prediction model"
```

## PART 5: Automated tests (30 min)
- [ ] Copy the other tests:
```bash
cp $KEY/tests/test_data_quality.py $KEY/tests/test_sql_queries.py $KEY/tests/test_features_and_model.py tests/ && cp $KEY/pytest.ini .
```
- [ ] Run everything:
```bash
pytest
```
You should see **52 passed**.
- [ ] **Break it on purpose (10 min, really worth doing):** in `src/clean.py`, put a `#` at the start of the line `df["amount_aud"] = df["amount_aud"].abs()` and save. Then run:
```bash
python src/clean.py && pytest
```
Some tests go red: that's the tests catching the bug! Now remove the `#`, save, and run the same command again. Everything is green again.
- [ ] Save:
```bash
git add . && git commit -m "Data quality, SQL and model tests"
```

## PART 6: One-command pipeline + Power BI files (20 min)
- [ ] Copy:
```bash
cp $KEY/run_pipeline.py . && cp $KEY/src/export_powerbi.py src/ && cp $KEY/powerbi/POWERBI_GUIDE.md powerbi/
```
- [ ] Run the whole project in one go:
```bash
python run_pipeline.py
```
- [ ] Save:
```bash
git add . && git commit -m "Pipeline and Power BI export"
```
(You can build the dashboard itself another day using `powerbi/POWERBI_GUIDE.md`.)

## PART 7: README + publish to GitHub (45 min)
- [ ] Copy the README and the automatic-testing setup:
```bash
cp $KEY/README.md . && mkdir -p .github/workflows && cp $KEY/.github/workflows/tests.yml .github/workflows/
```
- [ ] Open `README.md` and replace `YOUR_GITHUB_USERNAME` (it appears twice) with your real GitHub username. Save.
- [ ] Save:
```bash
git add . && git commit -m "README and CI"
```
- [ ] **Publish:** in VS Code, click the **Source Control** icon in the left bar (the branch-shaped one, 3rd from the top) → **Publish Branch** → **Publish to GitHub public repository**. Sign in to GitHub in the browser when asked.
  Name the repository `fintech-customer-analytics`.
- [ ] Open your repo on github.com. Check the README shows with its charts, and that the **Actions** tab turns green ✅ after a few minutes.

## PART 8: CV + LinkedIn (15 min)
- [ ] Add to your CV under **Projects**:
> **Fintech Customer Churn Analytics** | Python, SQL, scikit-learn, pytest | [GitHub link]
> - Built an end-to-end pipeline over 5K customers and 500K+ events: cleaned messy data in pandas and loaded it into a SQL database.
> - Wrote 10 SQL analyses (cohort retention, window functions); found Social Ads customers churn 3× more than referrals.
> - Built a churn model (ROC-AUC 0.87) that reaches 72% of churners by targeting the top 20% risk band.
> - Wrote 52 automated tests (data quality, data leakage, SQL logic) running in GitHub Actions CI.
- [ ] Pin the repo on your GitHub profile, and add it to LinkedIn → **Projects**.

🎉 **Done!**
