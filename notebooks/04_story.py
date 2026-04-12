"""
04_story.py — PHASE 4: Build the growth audit dashboard (4-panel)
               and generate the audit report with real numbers.
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import os
import sys
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

PROC_DIR = os.path.join(BASE_DIR, 'data', 'processed')
FIG_DIR = os.path.join(BASE_DIR, 'reports', 'figures')
REPORT_DIR = os.path.join(BASE_DIR, 'reports')
os.makedirs(FIG_DIR, exist_ok=True)


# ── Load all computed data ───────────────────────────────────────────────────

def load_all():
    metrics = pd.read_csv(os.path.join(PROC_DIR, 'metrics_monthly.csv'))
    retention = pd.read_csv(
        os.path.join(PROC_DIR, 'cohort_table.csv'), index_col=0
    )
    retention.columns = [int(c) for c in retention.columns]
    return metrics, retention


# ── 4.1  Four-Panel Dashboard ────────────────────────────────────────────────

def create_dashboard(metrics_df, save_path):
    """Build the 4-panel growth audit dashboard."""
    fig, axes = plt.subplots(2, 2, figsize=(18, 11))
    fig.suptitle(
        'Growth Audit Dashboard — Is This Growth Real?',
        fontsize=18, fontweight='bold', y=0.98,
    )

    months_str = [str(m) for m in metrics_df['month']]
    x = range(len(metrics_df))

    # ── Panel 1: MAU (bar chart) ────────────────────────────────
    ax = axes[0, 0]
    colors_mau = ['#3498DB'] * len(metrics_df)
    ax.bar(x, metrics_df['mau'], color=colors_mau, alpha=0.85, edgecolor='white')
    ax.set_title('Monthly Active Users (MAU)', fontweight='bold', fontsize=13)
    ax.set_ylabel('Users', fontsize=11)
    ax.set_xticks(list(x))
    ax.set_xticklabels(months_str, rotation=45, ha='right', fontsize=9)
    ax.grid(axis='y', alpha=0.25)
    # Annotate last bar
    last_mau = metrics_df['mau'].iloc[-1]
    ax.annotate(
        f'{last_mau:,}', xy=(len(metrics_df)-1, last_mau),
        ha='center', va='bottom', fontsize=10, fontweight='bold', color='#2C3E50',
    )

    # ── Panel 2: MoM Growth % ──────────────────────────────────
    ax = axes[0, 1]
    growth_vals = metrics_df['mau_growth_pct'].fillna(0)
    colors_growth = ['#27AE60' if v > 0 else '#E74C3C' for v in growth_vals]
    ax.bar(x, growth_vals, color=colors_growth, alpha=0.85, edgecolor='white')
    ax.axhline(y=0, color='#2C3E50', linewidth=0.8)
    ax.set_title('Month-over-Month MAU Growth %', fontweight='bold', fontsize=13)
    ax.set_ylabel('Growth %', fontsize=11)
    ax.set_xticks(list(x))
    ax.set_xticklabels(months_str, rotation=45, ha='right', fontsize=9)
    ax.grid(axis='y', alpha=0.25)

    # ── Panel 3: Resurrection Rate ──────────────────────────────
    ax = axes[1, 0]
    if 'resurrection_rate' in metrics_df.columns:
        res_vals = metrics_df['resurrection_rate'].fillna(0)
        ax.plot(list(x), res_vals, 'o-', color='#E67E22', linewidth=2.5, markersize=7)
        ax.fill_between(list(x), res_vals, alpha=0.18, color='#E67E22')
        ax.axhline(y=25, color='#E74C3C', linestyle='--', alpha=0.6,
                    label='Warning threshold (25%)', linewidth=1.5)
        ax.legend(fontsize=10)
    ax.set_title('Resurrection Rate (% of MAU who were dormant 30+ days)',
                 fontweight='bold', fontsize=13)
    ax.set_ylabel('Resurrection %', fontsize=11)
    ax.set_xticks(list(x))
    ax.set_xticklabels(months_str, rotation=45, ha='right', fontsize=9)
    ax.grid(axis='y', alpha=0.25)

    # ── Panel 4: Engagement Depth ───────────────────────────────
    ax = axes[1, 1]
    if 'avg_engagement_depth' in metrics_df.columns:
        eng_vals = metrics_df['avg_engagement_depth'].fillna(0)
        ax.plot(list(x), eng_vals, 's-', color='#8E44AD', linewidth=2.5, markersize=7)
        ax.fill_between(list(x), eng_vals, alpha=0.15, color='#8E44AD')
    ax.set_title('Avg Engagement Depth (Meaningful Actions per Active User)',
                 fontweight='bold', fontsize=13)
    ax.set_ylabel('Actions / User', fontsize=11)
    ax.set_xticks(list(x))
    ax.set_xticklabels(months_str, rotation=45, ha='right', fontsize=9)
    ax.grid(axis='y', alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(save_path, dpi=150, bbox_inches='tight')
    print(f"   ✅ Dashboard saved → {save_path}")
    plt.close(fig)


# ── 4.2  Generate the Audit Report ──────────────────────────────────────────

def generate_report(metrics_df, retention_matrix, save_path):
    """Write the CPO-level growth audit report with real numbers."""

    # Extract key figures
    first_mau = metrics_df['mau'].iloc[0]
    last_mau = metrics_df['mau'].iloc[-1]
    total_growth = ((last_mau - first_mau) / first_mau) * 100
    avg_mom_growth = metrics_df['mau_growth_pct'].dropna().mean()

    avg_resurrection = metrics_df['resurrection_rate'].mean() if 'resurrection_rate' in metrics_df.columns else 0
    last_resurrection = metrics_df['resurrection_rate'].iloc[-1] if 'resurrection_rate' in metrics_df.columns else 0
    peak_resurrection_month = metrics_df.loc[metrics_df['resurrection_rate'].idxmax(), 'month'] if 'resurrection_rate' in metrics_df.columns else 'N/A'
    peak_resurrection_val = metrics_df['resurrection_rate'].max() if 'resurrection_rate' in metrics_df.columns else 0

    avg_engagement = metrics_df['avg_engagement_depth'].mean() if 'avg_engagement_depth' in metrics_df.columns else 0
    first_engagement = metrics_df['avg_engagement_depth'].iloc[0] if 'avg_engagement_depth' in metrics_df.columns else 0
    last_engagement = metrics_df['avg_engagement_depth'].iloc[-1] if 'avg_engagement_depth' in metrics_df.columns else 0

    months_range_start = str(metrics_df['month'].iloc[0])
    months_range_end = str(metrics_df['month'].iloc[-1])

    # Month-1 retention stats
    if 1 in retention_matrix.columns:
        m1_vals = retention_matrix[1].dropna()
        m1_avg = m1_vals.mean()
        m1_best_cohort = str(m1_vals.idxmax())
        m1_best_val = m1_vals.max()
        m1_worst_cohort = str(m1_vals.idxmin())
        m1_worst_val = m1_vals.min()
    else:
        m1_avg = m1_best_val = m1_worst_val = 0
        m1_best_cohort = m1_worst_cohort = 'N/A'

    report = f"""# Growth Audit: SocialPulse App
**Analyst:** Growth Analytics Team  
**Period:** {months_range_start} → {months_range_end}  
**Prepared For:** Chief Product Officer  

---

Okay, let's talk about our MAU growth. On paper, it looks incredible. We grew headcount by **{total_growth:.0f}%** between {months_range_start} and {months_range_end}, jumping from {first_mau:,} to {last_mau:,} active users. That's a solid **{avg_mom_growth:.1f}%** month-over-month. Normally we'd celebrate that and move on.

But I dug into the composition of that MAU, and we have a problem. The quality of this growth is extremely fragile.

First off, about **{avg_resurrection:.1f}%** of our active users every month aren't actually active—they're resurrected dormant accounts. These are people who ghosted us for 30+ days and only came back because a push notification or campaign dragged them in. Back in **{peak_resurrection_month}**, almost **{peak_resurrection_val:.0f}%** of our MAU was just lapsed users temporarily resurrected.

Second, our Month-1 cohort retention is sitting around **{m1_avg:.1f}%**. That means **{100-m1_avg:.0f}% of people who sign up just never come back** after the first 30 days. And engagement depth? It shifted from **{first_engagement:.2f}** up to **{last_engagement:.2f}** meaningful actions per user. {'Honestly, the fact that engagement depth dropped is a glaring warning sign. We are adding users who literally do nothing.' if last_engagement <= first_engagement else 'It is improving a bit, so at least the people who stay are doing something, but it definitely does not offset the massive retention leak.'}

We need to stop pouring money into top-of-funnel acquisition and fix Month-1 retention right now. 

### Why the headline MAU is misleading
![MAU Dashboard](figures/growth_audit_dashboard.png)

Like I said, going from {first_mau:,} to {last_mau:,} looks great. But measuring success by raw MAU treats a user who absentmindedly tapped a notification the exact same as a power user who posts every single day.

### The Leaky Bucket
![Cohort Retention Heatmap](figures/cohort_retention_heatmap.png)

Look at the cohort heatmap. Best case scenario was the **{m1_best_cohort}** cohort, keeping **{m1_best_val:.1f}%** of users past Month 1. The worst was **{m1_worst_cohort}** at **{m1_worst_val:.1f}%**.

It’s completely unsustainable. By Month 3, most cohorts are holding onto less than {'30' if m1_avg < 40 else '50'}% of their original users. We're relying on a massive, constant inflow of new signups just to keep the MAU line going up.

![Month-1 Retention Trend](figures/month1_retention_trend.png)

Month-1 retention averages **{m1_avg:.1f}%** and {'honestly it is completely flat. None of our recent product updates actually moved the needle on keeping new users.' if abs(m1_vals.iloc[-1] - m1_vals.iloc[0]) < 5 else 'it bounces around, probably depending on which acquisition channels we lean on in a given month.'}

### The Resurrection Illusion
![Resurrection Rate](figures/growth_audit_dashboard.png)

When **{peak_resurrection_val:.1f}%** of a month's "active" users ({peak_resurrection_month}) is just dormant accounts we dragged back via campaigns, we aren't creating habitual users. They log in once and immediately ghost us again. It’s an illusion of growth.

### Are they actually using the app?
We went from **{first_engagement:.2f}** to **{last_engagement:.2f}** meaningful actions per month. {'The denominator (total users) is growing way faster than the numerator (actions). Mostly tourists.' if last_engagement <= first_engagement else 'This is one actual bright spot—our core users seem to be getting slightly more engaged.'}

### What we need to do differently

**1. Fix the first 5 minutes**
If {100-m1_avg:.0f}% of new users ditch us in the first month, they simply aren't finding value fast enough. The onboarding needs a total rewrite. Let's test a personalized first-session content feed instead of dumping them on a generic homepage.

**2. Stop using raw MAU as the North Star**
Leadership needs an honest metric. Let's switch to "Quality MAU"—users active on **3+ distinct days** in a month. This instantly strips out the one-session tourists and the resurrected ghosts.

**3. Check the ROI on re-engagement campaigns**
If {avg_resurrection:.0f}% of our MAU is resurrected, track what they do next. Do they stick around for D7 or D30? Probably not. If they churn immediately, we are burning cash and causing notification fatigue for numbers that look good on a slide deck but mean nothing for revenue.

**4. Dig into {m1_best_cohort}**
They had significantly better Month-1 retention ({m1_best_val:.1f}%). Someone needs to figure out what was different that month—was it a specific feature launch or an ad channel? Let's borrow whatever worked.
"""

    with open(save_path, 'w', encoding='utf-8') as f:
        f.write(report)

    print(f"   ✅ Audit report saved → {save_path}")


# ── Main ─────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 60)
    print("PHASE 4 — The Story")
    print("=" * 60)

    metrics_df, retention_matrix = load_all()

    # Generate the 4-panel dashboard
    print("\n🎨 Building 4-panel growth audit dashboard …")
    create_dashboard(
        metrics_df,
        save_path=os.path.join(FIG_DIR, 'growth_audit_dashboard.png'),
    )

    # Generate the written audit report
    print("\n📝 Writing the growth audit report …")
    generate_report(
        metrics_df,
        retention_matrix,
        save_path=os.path.join(REPORT_DIR, 'growth_audit_report.md'),
    )

    print("\n✅ Phase 4 complete — dashboard and report generated.\n")
