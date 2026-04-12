"""
01_data_setup.py — PHASE 1: Generate synthetic social-app event data,
clean it, and save processed output.

Generates realistic user-session data for a social media app with
4 user archetypes: loyal, casual, churn_risk, and ghost users.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import os
import sys

# ── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, 'data', 'raw')
PROC_DIR = os.path.join(BASE_DIR, 'data', 'processed')

os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(PROC_DIR, exist_ok=True)


# ── 1.1  Synthetic Data Generation ──────────────────────────────────────────

def generate_social_app_data(n_users=5000, seed=42):
    """
    Generate realistic social media app event data.
    
    User archetypes & their behaviour:
      • loyal (20%)      — active 60% of days since signup, 1-5 events/day
      • casual (30%)     — active 15% of days, 1-2 events/day
      • churn_risk (25%) — active first 2 weeks then gone, rare re-activation
      • ghost (25%)      — signup-day only, never return
    """
    np.random.seed(seed)
    random.seed(seed)

    start_date = datetime(2023, 1, 1)
    end_date = datetime(2023, 12, 31)
    total_days = (end_date - start_date).days

    records = []

    for user_id in range(1, n_users + 1):
        # Signup date — more users join later (exponential growth model)
        days_offset = int(np.random.exponential(200))
        signup_date = start_date + timedelta(days=min(days_offset, 350))

        user_type = np.random.choice(
            ['loyal', 'casual', 'churn_risk', 'ghost'],
            p=[0.20, 0.30, 0.25, 0.25],
        )

        available_days = max(1, (end_date - signup_date).days)

        if user_type == 'loyal':
            n_active = min(int(available_days * 0.6), 200)
            if n_active > 1 and available_days > 1:
                # Always include day 0 (signup day), sample the rest
                other_days = sorted(random.sample(
                    range(1, available_days), min(n_active - 1, available_days - 1)
                ))
                active_days = [0] + other_days
            else:
                active_days = [0]

        elif user_type == 'casual':
            n_active = min(int(available_days * 0.15), 50)
            if n_active > 1 and available_days > 1:
                # Always include day 0 (signup day), sample the rest
                other_days = sorted(random.sample(
                    range(1, available_days), min(n_active - 1, available_days - 1)
                ))
                active_days = [0] + other_days
            else:
                active_days = [0]

        elif user_type == 'churn_risk':
            active_days = list(range(0, min(14, available_days)))
            # Occasional reactivation (push notification brought them back)
            if available_days > 60:
                reactivation_day = random.randint(60, available_days - 1)
                active_days += [reactivation_day, reactivation_day + 1]

        else:  # ghost
            active_days = [0]

        for day_offset in active_days:
            event_date = signup_date + timedelta(days=day_offset)
            if event_date > end_date:
                continue

            n_events = np.random.randint(
                1, 6 if user_type == 'loyal' else 3
            )
            for _ in range(n_events):
                records.append({
                    'user_id': f'U{user_id:05d}',
                    'event_date': event_date.strftime('%Y-%m-%d'),
                    'event_type': np.random.choice(
                        ['view', 'like', 'share', 'post', 'login'],
                        p=[0.50, 0.25, 0.10, 0.05, 0.10],
                    ),
                    'signup_date': signup_date.strftime('%Y-%m-%d'),
                    'user_type': user_type,  # kept for validation; removed in analysis
                })

    df = pd.DataFrame(records)
    df['event_date'] = pd.to_datetime(df['event_date'])
    df['signup_date'] = pd.to_datetime(df['signup_date'])
    return df


# ── 1.2  Clean & Standardise ────────────────────────────────────────────────

def clean_events(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean raw event DataFrame:
      - Parse dates
      - Add period columns (event_month, signup_month)
      - Remove events that predate signup (data-quality guard)
    """
    df = df.copy()
    df['event_date'] = pd.to_datetime(df['event_date'])
    df['signup_date'] = pd.to_datetime(df['signup_date'])

    # Derive month-period columns
    df['event_month'] = df['event_date'].dt.to_period('M')
    df['signup_month'] = df['signup_date'].dt.to_period('M')

    # Guard: remove events before signup
    df = df[df['event_date'] >= df['signup_date']]

    return df


# ── Main ─────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 60)
    print("PHASE 1 — Data Setup")
    print("=" * 60)

    # Generate
    print("\n📦 Generating synthetic social-app event data …")
    df_raw = generate_social_app_data(n_users=5000)
    raw_path = os.path.join(RAW_DIR, 'synthetic_app_events.csv')
    df_raw.to_csv(raw_path, index=False)
    print(f"   ✅ Generated {len(df_raw):,} events for {df_raw['user_id'].nunique():,} users")
    print(f"   📂 Saved → {raw_path}")

    # Clean
    print("\n🧹 Cleaning & standardising …")
    df = clean_events(df_raw)
    proc_path = os.path.join(PROC_DIR, 'user_sessions.csv')
    df.to_csv(proc_path, index=False)
    print(f"   ✅ Clean data: {len(df):,} events, {df['user_id'].nunique():,} users")
    print(f"   📂 Saved → {proc_path}")

    # Verification summary
    print("\n── Verification ───────────────────────────────────────")
    print(f"   Date range       : {df['event_date'].min().date()} → {df['event_date'].max().date()}")
    print(f"   Unique users     : {df['user_id'].nunique():,}")
    print(f"   event_month dtype: {df['event_month'].dtype}")
    print(f"   signup_month dtype: {df['signup_month'].dtype}")
    pre_signup_events = (df['event_date'] < df['signup_date']).sum()
    print(f"   Events before signup: {pre_signup_events}")
    print(f"   Null %:\n{df.isnull().mean() * 100}")
    print("\n   User-type distribution (ground truth, removed before analysis):")
    print(df['user_type'].value_counts().to_string())
    print("\n✅ Phase 1 complete — data ready for metric computation.\n")
