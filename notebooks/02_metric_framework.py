"""
02_metric_framework.py — PHASE 2: Compute all 4 core metrics and save outputs.

Computes:
  1. MAU (Monthly Active Users)
  2. Cohort Retention Matrix
  3. Resurrection Rate (dormant users re-appearing in MAU)
  4. Engagement Depth (meaningful actions per user per month)
"""

import pandas as pd
import sys
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from src.metrics import (
    compute_mau,
    compute_cohort_retention,
    compute_resurrection_rate,
    compute_resurrection_rate_vs_mau,
    compute_engagement_depth,
    compute_new_vs_returning,
)

PROC_DIR = os.path.join(BASE_DIR, 'data', 'processed')


def load_processed_data() -> pd.DataFrame:
    """Load and parse the cleaned session data."""
    path = os.path.join(PROC_DIR, 'user_sessions.csv')
    df = pd.read_csv(path)
    df['event_date'] = pd.to_datetime(df['event_date'])
    df['signup_date'] = pd.to_datetime(df['signup_date'])
    df['event_month'] = df['event_date'].dt.to_period('M')
    df['signup_month'] = df['signup_date'].dt.to_period('M')
    return df


if __name__ == '__main__':
    print("=" * 60)
    print("PHASE 2 — Metric Framework")
    print("=" * 60)

    df = load_processed_data()
    print(f"\n📊 Loaded {len(df):,} events for {df['user_id'].nunique():,} users\n")

    # ── Metric 1: MAU ───────────────────────────────────────────
    print("── Metric 1: MAU ──────────────────────────────────────")
    mau_df = compute_mau(df)
    print(mau_df.to_string(index=False))

    # ── Metric 2: Cohort Retention ──────────────────────────────
    print("\n── Metric 2: Cohort Retention ─────────────────────────")
    retention_matrix, cohort_sizes = compute_cohort_retention(df)
    print(f"   Cohort matrix shape: {retention_matrix.shape}")
    print(f"   Cohort sizes (first 5):\n{cohort_sizes.head()}")

    # ── Metric 3: Resurrection Rate ─────────────────────────────
    print("\n── Metric 3: Resurrection Rate ────────────────────────")
    resurrection_df = compute_resurrection_rate(df, dormancy_days=30)
    final_mau = compute_resurrection_rate_vs_mau(mau_df, resurrection_df)
    print(final_mau[['month', 'mau', 'resurrected_users', 'resurrection_rate']].to_string(index=False))

    # ── Metric 4: Engagement Depth ──────────────────────────────
    print("\n── Metric 4: Engagement Depth ─────────────────────────")
    engagement_df = compute_engagement_depth(df)
    print(engagement_df.to_string(index=False))

    # ── Bonus: New vs Returning ──────────────────────────────────
    print("\n── Bonus: New vs Returning MAU ─────────────────────────")
    nvr_df = compute_new_vs_returning(df)
    print(nvr_df.to_string(index=False))

    # ── Save all outputs ────────────────────────────────────────
    # Merge engagement into final MAU df for consolidated output
    final_mau = final_mau.merge(
        engagement_df, left_on='month', right_on='month', how='left',
    )
    final_mau.to_csv(os.path.join(PROC_DIR, 'metrics_monthly.csv'), index=False)
    retention_matrix.to_csv(os.path.join(PROC_DIR, 'cohort_table.csv'))

    # Save cohort sizes for the story phase
    cohort_sizes.to_csv(os.path.join(PROC_DIR, 'cohort_sizes.csv'))

    print("\n── Verification ───────────────────────────────────────")
    print(f"   ✅ MAU df rows          : {len(mau_df)}")
    print(f"   ✅ Retention matrix      : {retention_matrix.shape}")
    print(f"   ✅ Resurrection months   : {len(resurrection_df)}")
    print(f"   ✅ Engagement months     : {len(engagement_df)}")
    print(f"   ✅ Consolidated metrics  → {PROC_DIR}/metrics_monthly.csv")
    print(f"   ✅ Cohort table          → {PROC_DIR}/cohort_table.csv")

    # Sanity checks
    assert mau_df['mau'].iloc[-1] > 0, "Last-month MAU should be > 0"
    assert retention_matrix.iloc[:, 0].mean() == 100.0, "Month-0 retention should be 100%"
    avg_resurrection = final_mau['resurrection_rate'].mean()
    print(f"\n   Average resurrection rate: {avg_resurrection:.1f}%")
    avg_engagement = final_mau['avg_engagement_depth'].mean()
    print(f"   Average engagement depth: {avg_engagement:.2f} actions/user")

    print("\n✅ Phase 2 complete — all metrics computed and saved.\n")
