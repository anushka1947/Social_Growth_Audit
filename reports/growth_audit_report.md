# Growth Audit: SocialPulse App
**Analyst:** Growth Analytics Team  
**Period:** 2023-01 → 2023-12  
**Prepared For:** Chief Product Officer  

---

Okay, let's talk about our MAU growth. On paper, it looks incredible. We grew headcount by **360%** between 2023-01 and 2023-12, jumping from 705 to 3,242 active users. That's a solid **15.6%** month-over-month. Normally we'd celebrate that and move on.

But I dug into the composition of that MAU, and we have a problem. The quality of this growth is extremely fragile.

First off, about **5.0%** of our active users every month aren't actually active—they're resurrected dormant accounts. These are people who ghosted us for 30+ days and only came back because a push notification or campaign dragged them in. Back in **2023-11**, almost **9%** of our MAU was just lapsed users temporarily resurrected.

Second, our Month-1 cohort retention is sitting around **60.9%**. That means **39% of people who sign up just never come back** after the first 30 days. And engagement depth? It shifted from **6.30** up to **8.87** meaningful actions per user. It is improving a bit, so at least the people who stay are doing something, but it definitely does not offset the massive retention leak.

We need to stop pouring money into top-of-funnel acquisition and fix Month-1 retention right now. 

### Why the headline MAU is misleading
![MAU Dashboard](figures/growth_audit_dashboard.png)

Like I said, going from 705 to 3,242 looks great. But measuring success by raw MAU treats a user who absentmindedly tapped a notification the exact same as a power user who posts every single day.

### The Leaky Bucket
![Cohort Retention Heatmap](figures/cohort_retention_heatmap.png)

Look at the cohort heatmap. Best case scenario was the **2023-10** cohort, keeping **65.1%** of users past Month 1. The worst was **2023-08** at **57.8%**.

It’s completely unsustainable. By Month 3, most cohorts are holding onto less than 50% of their original users. We're relying on a massive, constant inflow of new signups just to keep the MAU line going up.

![Month-1 Retention Trend](figures/month1_retention_trend.png)

Month-1 retention averages **60.9%** and honestly it is completely flat. None of our recent product updates actually moved the needle on keeping new users.

### The Resurrection Illusion
![Resurrection Rate](figures/growth_audit_dashboard.png)

When **8.8%** of a month's "active" users (2023-11) is just dormant accounts we dragged back via campaigns, we aren't creating habitual users. They log in once and immediately ghost us again. It’s an illusion of growth.

### Are they actually using the app?
We went from **6.30** to **8.87** meaningful actions per month. This is one actual bright spot—our core users seem to be getting slightly more engaged.

### What we need to do differently

**1. Fix the first 5 minutes**
If 39% of new users ditch us in the first month, they simply aren't finding value fast enough. The onboarding needs a total rewrite. Let's test a personalized first-session content feed instead of dumping them on a generic homepage.

**2. Stop using raw MAU as the North Star**
Leadership needs an honest metric. Let's switch to "Quality MAU"—users active on **3+ distinct days** in a month. This instantly strips out the one-session tourists and the resurrected ghosts.

**3. Check the ROI on re-engagement campaigns**
If 5% of our MAU is resurrected, track what they do next. Do they stick around for D7 or D30? Probably not. If they churn immediately, we are burning cash and causing notification fatigue for numbers that look good on a slide deck but mean nothing for revenue.

**4. Dig into 2023-10**
They had significantly better Month-1 retention (65.1%). Someone needs to figure out what was different that month—was it a specific feature launch or an ad channel? Let's borrow whatever worked.
