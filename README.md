# Social Media Growth Audit 

We built a data framework to answer the only question that actually matters when a consumer app claims "20% MoM MAU growth": 
*Is the product naturally retaining users, or are we just buying growth by resurrecting dead accounts?*

Most apps celebrate raw Monthly Active Users (MAU). But treating a user who accidentally taps a push notification the same as a daily active poster is how start-ups trick themselves into running out of money. 

This repository decomposes MAU into four specific metrics to separate signal from noise.

## The Findings 

We ran this analysis on 463k synthetic events across 5,000 users over 12 months. 

- **The headline number looked great:** MAU grew 360% (705 to 3,242).
- **The underlying reality didn't:** Month-1 retention sits at 60.9%. That means ~39% of users who sign up just never come back after the first 30 days.
- **The growth engine is breaking:** Roughly 5.0% of the active users every month are resurrected dormant accounts (peaking at 8.8% in November). We're relying on campaigns to drag people back for a single session, and they almost immediately churn again.
- **The truly retained gap:** Out of the 3,242 users counted as MAU in December, the vast majority were either new signups or one-off reactivations. We're filling a leaky bucket.

The verdict? The MAU numbers are technically real, but the quality of that growth is extremely fragile. We need to stop optimizing for top-of-funnel acquisition and fix Month-1 retention.

## The Framework

Instead of looking at a single line chart, we pull four metrics:

1. **MAU:** Baseline headcount.
2. **Cohort Retention:** Pure matrix retention analysis to see if the product forms habits.
3. **Resurrection Rate:** How much of the MAU is just lapsed users brought back by a notification? 
4. **Engagement Depth:** Meaningful actions per user (likes, posts, shares—we ignore passive views). Are they actually doing anything?

## What I Built Here

- **Cohort analysis from scratch.** We handled the retention matrix in pure Pandas. 
- **Resurrection calculation.** It's a non-obvious metric that usually catches product managers off guard. We specifically measure users jumping from 30+ days dormant back to active.
- **Automated CPO-level reporting.** A pipeline that actually figures out whether the numbers are good or bad instead of just dumping charts and expecting the stakeholder to translate it.
- **A Streamlit implementation.** To let anyone adjust the dormancy threshold and visualize the gap between raw MAU and truly retained cohorts.

## Project Layout

```text
social-growth-audit/
├── data/raw/                    * Synthetic event data
├── data/processed/              * Cleaned session-level data and metrics
├── notebooks/
│   ├── 01_data_setup.py         * Generates and cleans 5000 users / 463k events
│   ├── 02_metric_framework.py   * Computes the 4 core metrics
│   ├── 03_cohort_analysis.py    * Renders retention heatmaps and gap charts
│   └── 04_story.py              * Generates the markdown report and dashboard grids
├── src/
│   ├── metrics.py               * The actual Pandas logic for the metrics
│   └── cohort.py                * Heatmap plotting utilities
├── reports/
│   ├── figures/                 * Output charts
│   └── growth_audit_report.md   * The final written summary 
└── app.py                       * The Streamlit dashboard
```

## Running the Code

You need Python 3.10+. 

```bash
git clone <repo-url>
cd social-growth-audit
pip install -r requirements.txt
```

Run the pipeline sequentially to generate the data, compute the metrics, and output the reports:

```bash
python notebooks/01_data_setup.py
python notebooks/02_metric_framework.py
python notebooks/03_cohort_analysis.py
python notebooks/04_story.py
```

Then boot up the dashboard:

```bash
streamlit run app.py
```

## To Note

The data used here is synthetic, but modeled with four distinct behavioral archetypes (loyal, casual, churn-risk, and ghosts) to mimic the actual skew you see in real social products. The logic in `01_data_setup.py` ensures the generated data doesn't look completely flat and actually triggers the metric warnings naturally.
