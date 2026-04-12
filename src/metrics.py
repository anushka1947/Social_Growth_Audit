"""
metrics.py — Core metric computation functions for the Social Media Growth Audit.

Implements the 4-metric framework:
  1. MAU (Monthly Active Users)
  2. Cohort Retention Rate
  3. Resurrection Rate
  4. Engagement Depth

Each function accepts a cleaned DataFrame with columns:
  user_id, event_date, event_type, signup_date, event_month, signup_month
"""

import pandas as pd
import numpy as np


# ── Metric 1: Monthly Active Users ──────────────────────────────────────────

def compute_mau(df: pd.DataFrame) -> pd.DataFrame:
    """
    MAU = unique users with at least 1 event in a calendar month.
    This is the 'headline' metric — we will later show it's misleading.
    
    Returns DataFrame with columns: month, mau, mau_growth_pct
    """
    mau = df.groupby('event_month')['user_id'].nunique().reset_index()
    mau.columns = ['month', 'mau']
    mau = mau.sort_values('month').reset_index(drop=True)
    mau['mau_growth_pct'] = mau['mau'].pct_change() * 100
    return mau


# ── Metric 2: Cohort Retention Rate ─────────────────────────────────────────

def compute_cohort_retention(df: pd.DataFrame):
    """
    Cohort retention: for users who signed up in month M,
    what % were active in months M+1, M+2, M+3... ?
    
    Returns:
        retention_matrix: DataFrame where rows=signup cohort, columns=months since signup
                          values are retention percentages (0-100)
        cohort_sizes:     Series of cohort sizes indexed by signup_month
    """
    # Get each user's signup month
    user_signup = df.groupby('user_id')['signup_month'].first()

    # All months each user was active (deduplicated)
    user_active_months = (
        df.groupby(['user_id', 'event_month'])
        .size()
        .reset_index(name='event_count')
    )
    user_active_months = user_active_months.merge(
        user_signup.reset_index(), on='user_id'
    )

    # Compute months since signup
    user_active_months['months_since_signup'] = (
        user_active_months['event_month'] - user_active_months['signup_month']
    ).apply(lambda x: x.n)  # .n extracts the integer period offset

    # Only keep non-negative offsets
    user_active_months = user_active_months[
        user_active_months['months_since_signup'] >= 0
    ]

    # Cohort sizes = total users who signed up in each month
    # (use user_signup, not just Month-0 actives, so no users are missed)
    cohort_sizes = user_signup.groupby(user_signup).size()
    cohort_sizes.index.name = 'signup_month'
    cohort_sizes.name = 'user_id'

    # Active users per cohort per period
    cohort_counts = (
        user_active_months
        .groupby(['signup_month', 'months_since_signup'])['user_id']
        .nunique()
        .reset_index(name='active_users')
    )

    # Pivot to matrix form
    cohort_matrix = cohort_counts.pivot(
        index='signup_month',
        columns='months_since_signup',
        values='active_users',
    )

    # Normalize by cohort size → retention percentages
    retention_matrix = cohort_matrix.divide(cohort_sizes, axis=0) * 100

    return retention_matrix, cohort_sizes


# ── Metric 3: Resurrection Rate ─────────────────────────────────────────────

def compute_resurrection_rate(df: pd.DataFrame, dormancy_days: int = 30) -> pd.DataFrame:
    """
    Resurrection Rate = users who were inactive for >dormancy_days days
    but appeared in the current month's MAU.

    These users inflate MAU but represent weak product engagement.

    Returns DataFrame with columns: month, resurrected_users
    """
    df_sorted = df.sort_values(['user_id', 'event_date']).copy()

    # Previous event date per user (shift within each user)
    df_sorted['prev_event_date'] = df_sorted.groupby('user_id')['event_date'].shift(1)
    df_sorted['days_gap'] = (
        df_sorted['event_date'] - df_sorted['prev_event_date']
    ).dt.days

    # A resurrection event = first event after a gap > dormancy_days
    resurrections = df_sorted[
        (df_sorted['days_gap'] > dormancy_days)
        & (df_sorted['prev_event_date'].notna())
    ].copy()

    resurrections['event_month'] = resurrections['event_date'].dt.to_period('M')

    monthly_resurrections = (
        resurrections
        .groupby('event_month')['user_id']
        .nunique()
        .reset_index()
    )
    monthly_resurrections.columns = ['month', 'resurrected_users']

    return monthly_resurrections


def compute_resurrection_rate_vs_mau(
    mau_df: pd.DataFrame,
    resurrection_df: pd.DataFrame,
) -> pd.DataFrame:
    """Combine MAU and resurrections to get resurrection share of MAU."""
    merged = mau_df.merge(
        resurrection_df,
        left_on='month',
        right_on='month',
        how='left',
    )
    merged['resurrected_users'] = merged['resurrected_users'].fillna(0).astype(int)
    merged['resurrection_rate'] = (
        merged['resurrected_users'] / merged['mau'] * 100
    )
    return merged


# ── Metric 4: Engagement Depth ──────────────────────────────────────────────

def compute_engagement_depth(df: pd.DataFrame) -> pd.DataFrame:
    """
    Engagement Depth = average number of meaningful actions per active user
    per month.

    'Meaningful' = everything except passive views/logins.
    Filters out pure-consumption behaviour.

    Returns DataFrame with columns: month, avg_engagement_depth
    """
    MEANINGFUL_ACTIONS = ['like', 'share', 'post', 'comment', 'save', 'follow']

    meaningful = df[df['event_type'].isin(MEANINGFUL_ACTIONS)]

    # Count meaningful actions per user per month
    user_month_actions = (
        meaningful
        .groupby(['user_id', 'event_month'])
        .size()
        .reset_index(name='action_count')
    )

    # Average across all active users per month
    engagement_depth = (
        user_month_actions
        .groupby('event_month')['action_count']
        .mean()
        .reset_index()
    )
    engagement_depth.columns = ['month', 'avg_engagement_depth']

    return engagement_depth


# ── Metric 5 (Bonus): New vs Returning MAU decomposition ────────────────────

def compute_new_vs_returning(df: pd.DataFrame) -> pd.DataFrame:
    """
    Decompose MAU into New users (signup_month == event_month)
    and Returning users (signup_month < event_month).
    """
    monthly = (
        df.groupby(['event_month', 'user_id'])['signup_month']
        .first()
        .reset_index()
    )
    monthly['is_new'] = monthly['signup_month'] == monthly['event_month']

    agg = (
        monthly
        .groupby('event_month')['is_new']
        .agg(new_users='sum', total='count')
        .reset_index()
    )
    agg['returning_users'] = agg['total'] - agg['new_users']
    agg.columns = ['month', 'new_users', 'mau', 'returning_users']
    agg['new_user_share'] = agg['new_users'] / agg['mau'] * 100

    return agg
