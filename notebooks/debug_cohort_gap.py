"""Debug: investigate why cohort_sizes sum (4766) != unique users (5000)."""
import pandas as pd
import os

os.chdir(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

proc = pd.read_csv("data/processed/user_sessions.csv")
proc["event_date"] = pd.to_datetime(proc["event_date"])
proc["signup_date"] = pd.to_datetime(proc["signup_date"])
proc["event_month"] = proc["event_date"].dt.to_period("M")
proc["signup_month"] = proc["signup_date"].dt.to_period("M")

total_users = proc["user_id"].nunique()
print(f"Total unique users: {total_users}")

# The cohort_sizes are computed from users whose months_since_signup == 0
# i.e. users who have at least one event in their signup month.
# Ghost users who signed up on Dec 31 may have event_date == signup_date
# but let's check who's missing.

# Find users active in their signup month
active_in_signup_month = proc[proc["event_month"] == proc["signup_month"]]
users_in_m0 = active_in_signup_month["user_id"].nunique()
print(f"Users active in signup month (Month-0): {users_in_m0}")
print(f"Gap: {total_users - users_in_m0} users have NO event in their signup month")

# Who are these missing users?
all_user_ids = set(proc["user_id"].unique())
m0_user_ids = set(active_in_signup_month["user_id"].unique())
missing_users = all_user_ids - m0_user_ids
print(f"\nMissing users count: {len(missing_users)}")

if missing_users:
    sample = list(missing_users)[:10]
    for uid in sample:
        user_rows = proc[proc["user_id"] == uid]
        sd = user_rows["signup_date"].iloc[0]
        sm = user_rows["signup_month"].iloc[0]
        em_min = user_rows["event_month"].min()
        ed_min = user_rows["event_date"].min()
        n_events = len(user_rows)
        ut = user_rows["user_type"].iloc[0] if "user_type" in user_rows.columns else "?"
        print(f"  {uid}: type={ut}, signup={sd.date()} (M={sm}), "
              f"first_event={ed_min.date()} (M={em_min}), events={n_events}")

    # Root cause: these users signed up in month X but their first event
    # is in month X+1 or later. This happens when signup_date is near end
    # of month but the generated active_days start from day offset > remaining days.
    # Actually wait - ghost users have active_days=[0] meaning event on signup day.
    # So the event_month SHOULD equal signup_month for them.
    # Let's check more carefully.
    
    missing_df = proc[proc["user_id"].isin(missing_users)]
    print(f"\nMissing users event_month vs signup_month:")
    print(missing_df.groupby("user_id").agg(
        signup_month=("signup_month", "first"),
        first_event_month=("event_month", "min"),
        n_events=("event_date", "count"),
    ).head(20))
