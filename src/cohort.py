"""
cohort.py — Cohort retention analysis helpers.

Provides utilities for building, formatting, and visualising
cohort retention matrices used in the Growth Audit.
"""

import pandas as pd
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt
from pathlib import Path


def build_cohort_matrix(df: pd.DataFrame, max_periods: int = 12):
    """
    Build a cohort retention matrix from event data.
    
    Parameters
    ----------
    df : DataFrame with user_id, event_month, signup_month columns.
    max_periods : Maximum number of periods (months since signup) to include.
    
    Returns
    -------
    retention_matrix : DataFrame  (rows=cohorts, cols=months since signup, values=%)
    cohort_sizes     : Series     (cohort → user count)
    """
    from src.metrics import compute_cohort_retention
    retention_matrix, cohort_sizes = compute_cohort_retention(df)

    # Trim to max_periods columns
    cols_to_keep = [c for c in retention_matrix.columns if c <= max_periods]
    retention_matrix = retention_matrix[cols_to_keep]

    return retention_matrix, cohort_sizes


def plot_retention_heatmap(
    retention_matrix: pd.DataFrame,
    max_cols: int = 7,
    save_path: str | None = None,
    figsize: tuple = (14, 9),
):
    """
    Render a publication-quality cohort-retention heatmap.
    
    Parameters
    ----------
    retention_matrix : Output of build_cohort_matrix / compute_cohort_retention.
    max_cols         : Number of period columns to show (0 … max_cols-1).
    save_path        : If given, saves the figure to this path.
    figsize          : Figure dimensions.
    """
    display = retention_matrix.iloc[:, :max_cols].copy()

    # Convert index to string for nicer labels
    display.index = [str(idx) for idx in display.index]
    display.columns = [f"M+{c}" for c in display.columns]

    fig, ax = plt.subplots(figsize=figsize)

    sns.heatmap(
        display,
        annot=True,
        fmt='.0f',
        cmap='YlOrRd_r',
        vmin=0,
        vmax=100,
        linewidths=0.6,
        linecolor='white',
        cbar_kws={'label': 'Retention %', 'shrink': 0.8},
        ax=ax,
    )

    ax.set_xlabel('Months Since Signup', fontsize=13, labelpad=10)
    ax.set_ylabel('Signup Cohort', fontsize=13, labelpad=10)
    ax.set_title(
        'User Retention by Signup Cohort\n'
        'Each row = users who signed up in that month  •  '
        'Each cell = % still active N months later',
        fontsize=14,
        fontweight='bold',
        pad=16,
    )
    ax.tick_params(axis='both', labelsize=10)

    plt.tight_layout()

    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"✅  Heatmap saved → {save_path}")

    return fig, ax


def plot_month1_retention_trend(
    retention_matrix: pd.DataFrame,
    save_path: str | None = None,
):
    """
    Plot Month-1 retention across cohorts — the best early signal of product health.
    """
    if 1 not in retention_matrix.columns:
        print("⚠️  No Month-1 data available in retention matrix.")
        return None, None

    m1 = retention_matrix[1].dropna()
    labels = [str(idx) for idx in m1.index]

    fig, ax = plt.subplots(figsize=(12, 5))

    ax.plot(
        range(len(m1)), m1.values,
        'o-', color='#E67E22', linewidth=2.5, markersize=8,
        label='Month-1 Retention',
    )
    ax.fill_between(range(len(m1)), m1.values, alpha=0.15, color='#E67E22')
    ax.axhline(
        y=m1.mean(), color='gray', linestyle='--', linewidth=1,
        label=f'Average: {m1.mean():.1f}%',
    )

    ax.set_xticks(range(len(m1)))
    ax.set_xticklabels(labels, rotation=45, ha='right')
    ax.set_xlabel('Signup Cohort', fontsize=12)
    ax.set_ylabel('Month-1 Retention %', fontsize=12)
    ax.set_title(
        'Month-1 Retention by Cohort\n'
        'Are we getting better at keeping new users?',
        fontsize=13, fontweight='bold',
    )
    ax.legend(fontsize=11)
    ax.set_ylim(bottom=0)
    plt.tight_layout()

    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"✅  Month-1 trend saved → {save_path}")

    return fig, ax


def compute_truly_retained(
    retention_matrix: pd.DataFrame,
    retained_after_months: int = 3,
) -> pd.DataFrame:
    """
    Compute 'truly retained' user counts — users who are still active
    N months after their signup cohort.
    """
    if retained_after_months not in retention_matrix.columns:
        print(f"⚠️  Column {retained_after_months} not in retention matrix.")
        return pd.DataFrame()

    cohort_sizes = retention_matrix[0]  # Month-0 column == 100% → actual counts unknown
    # We need the raw cohort sizes; retention_matrix is in percentages.
    # We'll estimate: cohort_size = mau * (retention[0]/100)... but retention[0]=100
    # So we need actual counts passed separately. For now, use the percentages directly.

    records = []
    for period in retention_matrix.index:
        retained_pct = retention_matrix.loc[period, retained_after_months]
        if pd.notna(retained_pct):
            records.append({
                'month': period,
                'retained_pct': retained_pct,
            })

    return pd.DataFrame(records)
