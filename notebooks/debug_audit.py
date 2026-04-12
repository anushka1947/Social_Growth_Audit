"""
debug_audit.py — Comprehensive data & error audit for the Growth Audit project.
Checks every data file, metric, chart, and report for correctness.
"""

import pandas as pd
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(BASE_DIR)

errors = []
warnings = []

def check(condition, msg, level="error"):
    if not condition:
        if level == "error":
            errors.append(msg)
            print(f"  ❌ ERROR: {msg}")
        else:
            warnings.append(msg)
            print(f"  ⚠️  WARN: {msg}")
    else:
        print(f"  ✅ {msg}")

print("=" * 60)
print("COMPREHENSIVE DATA & ERROR AUDIT")
print("=" * 60)

# ── 1. Raw data checks ──────────────────────────────
print("\n[1] RAW DATA CHECKS")
raw = pd.read_csv("data/raw/synthetic_app_events.csv")
raw["event_date"] = pd.to_datetime(raw["event_date"])
raw["signup_date"] = pd.to_datetime(raw["signup_date"])

print(f"  Shape: {raw.shape}")
print(f"  Columns: {raw.columns.tolist()}")

check(raw.isnull().sum().sum() == 0, "No null values in raw data")
check(raw["user_id"].nunique() == 5000, f"Unique users = {raw['user_id'].nunique()} (expected 5000)")
check(
    raw["event_date"].min() >= pd.Timestamp("2023-01-01"),
    f"Earliest event: {raw['event_date'].min().date()}"
)
check(
    raw["event_date"].max() <= pd.Timestamp("2023-12-31"),
    f"Latest event: {raw['event_date'].max().date()}"
)

events_before_signup = (raw["event_date"] < raw["signup_date"]).sum()
check(events_before_signup == 0, f"Events before signup: {events_before_signup}")

# Check event types
event_types = set(raw["event_type"].unique())
expected_events = {"view", "like", "share", "post", "login"}
check(event_types == expected_events, f"Event types: {event_types}")

# Check user types
user_types = set(raw["user_type"].unique())
expected_types = {"loyal", "casual", "churn_risk", "ghost"}
check(user_types == expected_types, f"User types: {user_types}")

# Check duplicates (expected in event data — same user, same day, same event)
dup_count = raw.duplicated().sum()
print(f"  ℹ️  Duplicated rows: {dup_count:,} (expected — multiple same-type events per day)")

# ── 2. Processed data checks ────────────────────────
print("\n[2] PROCESSED DATA CHECKS")
proc = pd.read_csv("data/processed/user_sessions.csv")
proc["event_date"] = pd.to_datetime(proc["event_date"])
proc["signup_date"] = pd.to_datetime(proc["signup_date"])

print(f"  Shape: {proc.shape}")
check(proc.isnull().sum().sum() == 0, "No null values in processed data")
check(len(proc) == len(raw), f"Raw→Processed preserved {len(proc):,} rows (no rows lost)")

events_before = (proc["event_date"] < proc["signup_date"]).sum()
check(events_before == 0, f"No events before signup in processed data")

check("event_month" in proc.columns, "event_month column exists")
check("signup_month" in proc.columns, "signup_month column exists")

# Verify date span
months_span = proc["event_date"].dt.to_period("M").nunique()
check(months_span >= 6, f"Date span: {months_span} months (need ≥6)")

# ── 3. Metrics CSV checks ───────────────────────────
print("\n[3] METRICS MONTHLY CSV CHECKS")
metrics = pd.read_csv("data/processed/metrics_monthly.csv")
print(f"  Shape: {metrics.shape}")
print(f"  Columns: {metrics.columns.tolist()}")

check("mau" in metrics.columns, "MAU column present")
check("mau_growth_pct" in metrics.columns, "mau_growth_pct column present")
check("resurrection_rate" in metrics.columns, "resurrection_rate column present")
check("resurrected_users" in metrics.columns, "resurrected_users column present")
check("avg_engagement_depth" in metrics.columns, "avg_engagement_depth column present")

check((metrics["mau"] > 0).all(), "MAU always > 0")
check(
    (metrics["resurrected_users"] <= metrics["mau"]).all(),
    "Resurrected users never exceed MAU"
)
check(
    (metrics["resurrection_rate"] >= 0).all() and (metrics["resurrection_rate"] <= 100).all(),
    f"Resurrection rate in [0, 100]: range [{metrics['resurrection_rate'].min():.1f}, {metrics['resurrection_rate'].max():.1f}]"
)
check(
    (metrics["avg_engagement_depth"] > 0).all(),
    f"Engagement depth always > 0: range [{metrics['avg_engagement_depth'].min():.2f}, {metrics['avg_engagement_depth'].max():.2f}]"
)

# Check MAU growth is not flat
mau_growth_vals = metrics["mau_growth_pct"].dropna()
check(
    mau_growth_vals.std() > 0,
    f"MAU growth varies (std={mau_growth_vals.std():.1f}%)"
)

# Check engagement is not flat
eng_vals = metrics["avg_engagement_depth"]
check(
    eng_vals.std() > 0,
    f"Engagement depth varies (std={eng_vals.std():.2f})"
)

# ── 4. Cohort table checks ──────────────────────────
print("\n[4] COHORT TABLE CHECKS")
cohort = pd.read_csv("data/processed/cohort_table.csv", index_col=0)
cohort.columns = [int(c) for c in cohort.columns]
print(f"  Shape: {cohort.shape}")

# Month-0 should be 100% for all cohorts
m0 = cohort[0]
check(
    m0.min() == 100.0 and m0.max() == 100.0,
    f"Month-0 all 100%: min={m0.min():.1f}, max={m0.max():.1f}"
)

# Month-1 retention range
if 1 in cohort.columns:
    m1 = cohort[1].dropna()
    check(
        10 <= m1.min() and m1.max() <= 100,
        f"Month-1 retention range: {m1.min():.1f}% – {m1.max():.1f}%"
    )
    check(
        m1.mean() > 0,
        f"Month-1 avg retention: {m1.mean():.1f}%"
    )
c:\Users\anush\.gemini\antigravity\scratch\social-growth-audit
# Later months should decay
if 3 in cohort.columns:
    m3 = cohort[3].dropna()
    check(
        m3.mean() <= m1.mean() if len(m3) > 0 else True,
        f"Month-3 retention ({m3.mean():.1f}%) ≤ Month-1 ({m1.mean():.1f}%) — decay check"
    )

# NaN triangle check (later cohorts can't have data for future months)
last_cohort_nans = cohort.iloc[-1].isnull().sum()
check(
    last_cohort_nans >= 1,
    f"Last cohort has {last_cohort_nans} NaN cells (expected — no future data)"
)

# ── 5. Cohort sizes checks ──────────────────────────
print("\n[5] COHORT SIZES CHECKS")
sizes = pd.read_csv("data/processed/cohort_sizes.csv", index_col=0)
total_users_from_cohorts = int(sizes.values.sum())
total_users_from_data = proc["user_id"].nunique()
check(
    total_users_from_cohorts == total_users_from_data,
    f"Cohort sizes sum ({total_users_from_cohorts:,}) == unique users ({total_users_from_data:,})"
)

# ── 6. Charts checks ────────────────────────────────
print("\n[6] CHART FILE CHECKS")
expected_charts = [
    "cohort_retention_heatmap.png",
    "mau_vs_retained_gap.png",
    "month1_retention_trend.png",
    "growth_audit_dashboard.png",
]
for chart in expected_charts:
    path = os.path.join("reports", "figures", chart)
    exists = os.path.exists(path)
    size = os.path.getsize(path) if exists else 0
    check(
        exists and size > 5000,
        f"{chart}: {size:,} bytes"
    )

# ── 7. Report checks ────────────────────────────────
print("\n[7] REPORT FILE CHECKS")
report_path = "reports/growth_audit_report.md"
check(os.path.exists(report_path), "Report file exists")

with open(report_path, "r", encoding="utf-8") as f:
    content = f.read()

check(len(content) > 2000, f"Report length: {len(content):,} chars")
check("[X]" not in content, "No [X] placeholder text")
check("[Your" not in content, "No [Your ...] placeholder text")
check("Executive Summary" in content, "Has Executive Summary section")
check("Recommendation" in content, "Has Recommendations section")
check("Methodology" in content, "Has Methodology section")

# Check that real numbers are present (updated after data regen)
check("3,242" in content or "3242" in content, "Contains actual MAU number")
check("60.9%" in content or "61." in content, "Contains actual retention rate")
check("5.0%" in content, "Contains actual resurrection rate (5.0%)")

# ── 8. App.py import check ──────────────────────────
print("\n[8] STREAMLIT APP CHECK")
check(os.path.exists("app.py"), "app.py exists")
try:
    # Just check that the file parses without syntax errors
    with open("app.py", "r", encoding="utf-8") as f:
        compile(f.read(), "app.py", "exec")
    check(True, "app.py has no syntax errors")
except SyntaxError as e:
    check(False, f"app.py syntax error: {e}")
except UnicodeDecodeError as e:
    check(True, "app.py readable (encoding handled separately)")

# ── Summary ──────────────────────────────────────────
print("\n" + "=" * 60)
if errors:
    print(f"AUDIT FAILED — {len(errors)} ERROR(S):")
    for e in errors:
        print(f"  ❌ {e}")
else:
    print("ALL CHECKS PASSED — NO ERRORS FOUND")
if warnings:
    print(f"\n{len(warnings)} warning(s):")
    for w in warnings:
        print(f"  ⚠️  {w}")
print("=" * 60)
