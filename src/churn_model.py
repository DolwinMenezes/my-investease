"""
Step 5 — Train and evaluate a churn-prediction model.

Approach (time-based, the way real companies do it):
  * TRAIN on history:  features at 2026-01-01, label = churned in Jan–Mar 2026
  * TEST on the future: features at 2026-04-01, label = churned in Apr–Jun 2026
  * SCORE today:       features at 2026-07-01 -> risk score for every active
                       customer (no label yet — that's the point of predicting!)

Two models are compared:
  * Logistic Regression — simple, explainable baseline
  * Random Forest       — more flexible, usually more accurate

Run:  python src/churn_model.py
"""

import json
import sqlite3
from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from features import CATEGORICAL, NUMERIC, build_features, load_tables

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "processed" / "investease.db"
REPORTS = ROOT / "reports"

TRAIN_CUTOFF = "2026-01-01"
TEST_CUTOFF = "2026-04-01"
SCORE_CUTOFF = "2026-07-01"


def make_pipeline(model) -> Pipeline:
    pre = ColumnTransformer(
        [
            ("num", StandardScaler(), NUMERIC),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ]
    )
    return Pipeline([("prep", pre), ("model", model)])


MODELS = {
    "logistic_regression": lambda: LogisticRegression(max_iter=2000, class_weight="balanced"),
    "random_forest": lambda: RandomForestClassifier(
        n_estimators=300, min_samples_leaf=20, class_weight="balanced", random_state=42, n_jobs=-1
    ),
}


def evaluate(pipe: Pipeline, X: pd.DataFrame, y: pd.Series, threshold: float = 0.5) -> dict:
    proba = pipe.predict_proba(X)[:, 1]
    pred = (proba >= threshold).astype(int)
    # Business metric: if the retention team calls the top 20% riskiest,
    # what share of all churners do they reach?
    top20 = proba >= pd.Series(proba).quantile(0.8)
    return {
        "roc_auc": round(roc_auc_score(y, proba), 3),
        "pr_auc": round(average_precision_score(y, proba), 3),
        "precision": round(precision_score(y, pred), 3),
        "recall": round(recall_score(y, pred), 3),
        "churners_caught_in_top20pct": round(y[top20].sum() / y.sum(), 3),
        "baseline_churn_rate": round(y.mean(), 3),
    }


def feature_importance(pipe: Pipeline) -> pd.DataFrame:
    names = pipe.named_steps["prep"].get_feature_names_out()
    model = pipe.named_steps["model"]
    values = model.feature_importances_ if hasattr(model, "feature_importances_") else model.coef_[0]
    return (
        pd.DataFrame({"feature": names, "importance": values})
        .assign(abs_importance=lambda d: d["importance"].abs())
        .sort_values("abs_importance", ascending=False)
        .drop(columns="abs_importance")
        .reset_index(drop=True)
    )


def run(tables: dict[str, pd.DataFrame]):
    train = build_features(tables, TRAIN_CUTOFF)
    test = build_features(tables, TEST_CUTOFF)
    X_cols = NUMERIC + CATEGORICAL

    results, fitted = {}, {}
    for name, factory in MODELS.items():
        pipe = make_pipeline(factory()).fit(train[X_cols], train["churned"])
        results[name] = evaluate(pipe, test[X_cols], test["churned"])
        fitted[name] = pipe

    best = max(results, key=lambda n: results[n]["pr_auc"])

    # Score today's customers with the best model
    current = build_features(tables, SCORE_CUTOFF, with_label=False)
    current["churn_risk"] = fitted[best].predict_proba(current[X_cols])[:, 1].round(4)
    current["risk_band"] = pd.cut(current["churn_risk"], [0, 0.3, 0.6, 1.0], labels=["Low", "Medium", "High"], include_lowest=True)
    return results, best, fitted, current, train, test


def main():
    with sqlite3.connect(DB_PATH) as conn:
        tables = load_tables(conn)
    results, best, fitted, current, train, test = run(tables)

    print(f"Train rows: {len(train):,} (churn {train['churned'].mean():.1%})   Test rows: {len(test):,} (churn {test['churned'].mean():.1%})\n")
    print(pd.DataFrame(results).T.to_string())
    print(f"\nBest model (by PR-AUC): {best}")
    print("\nTop drivers (logistic regression coefficients, + = more churn):")
    print(feature_importance(fitted["logistic_regression"]).head(10).to_string(index=False))

    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "model_metrics.json").write_text(json.dumps({"best_model": best, "results": results}, indent=2))
    current[["customer_id", "churn_risk", "risk_band"]].to_csv(REPORTS / "churn_risk_scores.csv", index=False)
    print(f"\nRisk bands for {len(current):,} active customers:\n{current['risk_band'].value_counts().to_string()}")


if __name__ == "__main__":
    main()
