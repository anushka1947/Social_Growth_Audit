"""
03_cohort_analysis.py — PHASE 3: Cohort retention deep dive & visualisations.

Generates:
  • Cohort retention heatmap
  • MAU vs Truly Retained users gap chart
  • Month-1 retention trend
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')  # non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from src.cohort import plot_retention_heatmap, plot_month1_retention_trend

PROC_DIR = os.path.join(BASE_DIR, 'data', 'processed')
FIG_DIR = os.path.join(BASE_DIR, 'reports', 'figures')
os.makedirs(FIG_DIR, exist_ok=True)

# ── Load data ────────────────────────────────────────────────────────────────

def load_data():
    retention_matrix = pd.read_csv(
        os.path.join(PROC_DIR, 'cohort_table.csv'), index_col=0
    )
    # Convert column names to int (they may be strings after CSV round-trip)
    retention_matrix.columns = [int(c) for c in retention_matrix.columns]

    metrics = pd.read_csv(os.path.join(PROC_DIR, 'metrics_monthly.csv'))

    cohort_sizes = pd.read_csv(
        os.path.join(PROC_DIR, 'cohort_sizes.csv'), index_col=0
    )

    return retention_matrix, metrics, cohort_sizes


if __name__ == '__main__':
    print("=" * 60)
    print("PHASE 3 — Cohort Analysis Deep Dive")
    print("=" * 60)

    retention_matrix, metrics_df, cohort_sizes_df = load_data()

    # ── 3.1  Cohort Retention Heatmap ───────────────────────────
    print("\n🎨 Generating cohort retention heatmap …")
    fig1, _ = plot_retention_heatmap(
        retention_matrix,
        max_cols=7,
        save_path=os.path.join(FIG_DIR, 'cohort_retention_heatmap.png'),
    )
    plt.close(fig1)

    # ── 3.2  MAU vs "Truly Retained" Users — The Smoking Gun ───
    print("\n📈 Generating MAU vs Truly Retained gap chart …")

    # Build "truly retained" series: users still active 3+ months after signup
    truly_retained = []
    for period in retention_matrix.index:
        if 3 in retention_matrix.columns:
            retained_pct = retention_matrix.loc[period, 3]
            cohort_size = cohort_sizes_df.loc[period].values[0] if period in cohort_sizes_df.index else 0
            if pd.notna(retained_pct) and cohort_size > 0:
                truly_retained.append({
                    'month': period,
                    'truly_retained': int(cohort_size * retained_pct / 100),
                })

    truly_retained_df = pd.DataFrame(truly_retained)

    fig2, ax2 = plt.subplots(figsize=(14, 6))

    months_str = [str(m) for m in metrics_df['month']]
    x_mau = range(len(metrics_df))

    # MAU fill + line
    ax2.fill_between(x_mau, metrics_df['mau'], alpha=0.20, color='#3498DB')
    ax2.plot(x_mau, metrics_df['mau'], '-o', color='#2980B9', linewidth=2.5,
             markersize=7, label='MAU (Reported)')

    # Truly retained overlay
    if len(truly_retained_df) > 0:
        min_len = min(len(metrics_df), len(truly_retained_df))
        ax2.fill_between(
            range(min_len),
            truly_retained_df['truly_retained'].values[:min_len],
            alpha=0.30, color='#27AE60',
        )
        ax2.plot(
            range(min_len),
            truly_retained_df['truly_retained'].values[:min_len],
            '-o', color='#1E8449', linewidth=2.5, markersize=7,
            label='Truly Retained Users (3M+ active)',
        )

    ax2.set_xticks(list(x_mau))
    ax2.set_xticklabels(months_str, rotation=45, ha='right')
    ax2.set_xlabel('Month', fontsize=12)
    ax2.set_ylabel('Users', fontsize=12)
    ax2.set_title(
        'MAU vs. Truly Retained Users\n'
        'The gap is your vanity-metric inflation',
        fontsize=14, fontweight='bold',
    )
    ax2.legend(fontsize=11, loc='upper left')
    ax2.grid(axis='y', alpha=0.3)
    plt.tight_layout()
    fig2.savefig(os.path.join(FIG_DIR, 'mau_vs_retained_gap.png'),
                 dpi=150, bbox_inches='tight')
    print(f"   ✅ Saved → {FIG_DIR}/mau_vs_retained_gap.png")
    plt.close(fig2)

    # ── 3.3  Month-1 Retention Trend ───────────────────────────
    print("\n📉 Generating Month-1 retention trend …")
    fig3, _ = plot_month1_retention_trend(
        retention_matrix,
        save_path=os.path.join(FIG_DIR, 'month1_retention_trend.png'),
    )
    if fig3:
        plt.close(fig3)

    # ── Verification ────────────────────────────────────────────
    print("\n── Verification ───────────────────────────────────────")
    print(f"   Month-0 column (should be ~100%):")
    print(f"     mean = {retention_matrix[0].mean():.1f}%")
    if 1 in retention_matrix.columns:
        m1_vals = retention_matrix[1].dropna()
        print(f"   Month-1 retention range: {m1_vals.min():.1f}% – {m1_vals.max():.1f}%")
        print(f"   Month-1 retention avg  : {m1_vals.mean():.1f}%")
    if len(truly_retained_df) > 0:
        gap = metrics_df['mau'].iloc[-1] - truly_retained_df['truly_retained'].iloc[-1]
        print(f"   MAU vs Retained gap (last month): {gap:,} users")
    
    figs_created = [f for f in os.listdir(FIG_DIR) if f.endswith('.png')]
    print(f"\n   Charts saved ({len(figs_created)}):")
    for f in figs_created:
        print(f"     • {f}")

    print("\n✅ Phase 3 complete — cohort analysis charts generated.\n")
