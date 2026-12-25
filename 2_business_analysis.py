import pandas as pd
orders = pd.read_csv("orders.csv")

delivered_orders = pd.read_csv("cleaned_delivered_orders.csv")
print("\n--- QUESTION 1: TOTAL DELIVERED ORDERS ---")

total_orders = len(delivered_orders)

print("Total cleaned delivered orders:", total_orders)
# Load refund dataset
refund_orders = pd.read_csv("cleaned_refund_orders.csv")

# Convert timestamps
delivered_orders["created_at_ist"] = pd.to_datetime(
    delivered_orders["created_at_ist"]
)

refund_orders["created_at_ist"] = pd.to_datetime(
    refund_orders["created_at_ist"]
)

# Launch date
launch_date = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

# Filter delivered orders since launch
post_launch_delivered = delivered_orders[
    delivered_orders["created_at_ist"] >= launch_date
].copy()

# Link refunds to original orders
refund_orders["original_order_id"] = (
    refund_orders["order_id"].str.replace("-R", "", regex=False)
)

post_launch_ids = set(post_launch_delivered["order_id"])

post_launch_refunds = refund_orders[
    refund_orders["original_order_id"].isin(post_launch_ids)
].copy()

# Calculate net GMV by city
delivered_gmv = post_launch_delivered.groupby("city_clean")["gmv"].sum()
refund_gmv = post_launch_refunds.groupby("city_clean")["gmv"].sum()

gmv_by_city = delivered_gmv.add(refund_gmv, fill_value=0)

print("\n--- QUESTION 2: NET GMV BY CITY ---")
print(gmv_by_city.sort_values(ascending=False))
# QUESTION 3: NIGHT ORDER SHARE

post_launch_delivered["hour"] = (
    post_launch_delivered["created_at_ist"].dt.hour
)

total_post_launch_orders = len(post_launch_delivered)

night_orders = post_launch_delivered[
    post_launch_delivered["hour"].between(0, 3)
]

night_order_count = len(night_orders)

night_order_share = (
    night_order_count / total_post_launch_orders
) * 100

print("\n--- QUESTION 3: NIGHT ORDER SHARE ---")
print("Total orders since launch:", total_post_launch_orders)
print("Night orders:", night_order_count)
print("Night order share:", round(night_order_share, 2), "%")
# QUESTION 4: NIGHT VS DAY AOV

post_launch_delivered["hour"] = (
    post_launch_delivered["created_at_ist"].dt.hour
)

post_launch_delivered["time_category"] = post_launch_delivered[
    "hour"
].apply(lambda x: "Night" if 0 <= x < 4 else "Day")

aov_comparison = (
    post_launch_delivered.groupby("time_category")
    .agg(
        total_orders=("order_id", "count"),
        total_gmv=("gmv", "sum"),
        AOV=("gmv", "mean")
    )
)

print("\n--- QUESTION 4: NIGHT VS DAY AOV ---")
print(aov_comparison.round(2))
# QUESTION 5: ON-TIME DELIVERY

post_launch_delivered["on_time"] = (
    post_launch_delivered["delivered_minutes"]
    <= post_launch_delivered["promised_minutes"]
)

on_time_comparison = (
    post_launch_delivered.groupby("time_category")
    .agg(
        total_orders=("order_id", "count"),
        on_time_orders=("on_time", "sum")
    )
)

on_time_comparison["on_time_percentage"] = (
    on_time_comparison["on_time_orders"]
    / on_time_comparison["total_orders"] * 100
)

print("\n--- QUESTION 5: ON-TIME DELIVERY ---")
print(on_time_comparison.round(2))
import json

# Read cost sheet
with open("cost_sheet.json", "r") as file:
    cost_sheet = json.load(file)

print("\n--- COST SHEET ---")
print(cost_sheet)

# Read rider cost by hour
rider_cost = pd.read_csv("cost_rider_by_hour.csv")

print("\n--- RIDER COST DATA ---")
print(rider_cost.head(10))

print("\nRider cost columns:")
print(rider_cost.columns.tolist())
# Inspect store information
stores = pd.read_csv("stores.csv")

print("\n--- STORE DATA ---")
print("Columns:", stores.columns.tolist())
print(stores.head(10).to_string(index=False))

print("\nStore data types:")
print(stores.dtypes)
# QUESTION 6: CONTRIBUTION MARGIN

# Load store and rider cost data
stores = pd.read_csv("stores.csv")
rider_cost = pd.read_csv("cost_rider_by_hour.csv")

# Calculate order hour
post_launch_delivered["hour"] = (
    post_launch_delivered["created_at_ist"].dt.hour
)

# Calculate net revenue
post_launch_delivered["net_revenue"] = (
    0.22 * (
        post_launch_delivered["gmv"]
        - post_launch_delivered["discount"]
    )
    + post_launch_delivered["delivery_fee"]
)

# Add rider cost based on delivery hour
post_launch_delivered = post_launch_delivered.merge(
    rider_cost,
    on="hour",
    how="left"
)

# Calculate contribution before night store cost
post_launch_delivered["base_cm"] = (
    post_launch_delivered["net_revenue"]
    - post_launch_delivered["rider_cost_per_order"]
    - 7.0
)

# Separate night and day orders
night = post_launch_delivered[
    post_launch_delivered["hour"].between(0, 3)
].copy()

day = post_launch_delivered[
    ~post_launch_delivered["hour"].between(0, 3)
].copy()

# Count all calendar nights since launch, including zero-order nights
start_date = pd.Timestamp("2026-09-28").date()
end_date = post_launch_delivered["created_at_ist"].max().date()

number_of_nights = len(
    pd.date_range(start=start_date, end=end_date, freq="D")
)

# Count night-enabled stores
night_enabled_stores = stores[
    stores["night_enabled"] == True
]

store_nights = len(night_enabled_stores) * number_of_nights

# Total night store operating cost
total_night_store_cost = store_nights * 2300

# Calculate contribution margin per order
day_cm_per_order = day["base_cm"].mean()

night_total_cm = (
    night["base_cm"].sum() - total_night_store_cost
)

night_cm_per_order = night_total_cm / len(night)

print("\n--- QUESTION 6: CONTRIBUTION MARGIN ---")

print("Night-enabled stores:", len(night_enabled_stores))
print("Calendar nights:", number_of_nights)
print("Total store-nights:", store_nights)
print("Total night store cost: ₹", round(total_night_store_cost, 2))

print("\nDay CM per order: ₹", round(day_cm_per_order, 2))
print("Night CM per order: ₹", round(night_cm_per_order, 2))
# QUESTION 7: NIGHT CM PER ORDER BY CITY

# Base contribution margin by city
city_night_cm = (
    night.groupby("city_clean")
    .agg(
        night_orders=("order_id", "count"),
        base_cm=("base_cm", "sum")
    )
)

# Number of night-enabled stores in each city
city_store_counts = (
    night_enabled_stores.groupby("city")["store_id"]
    .count()
)

city_night_cm["night_stores"] = (
    city_store_counts.reindex(city_night_cm.index).fillna(0)
)

# Allocate night store cost across all calendar nights
city_night_cm["store_cost"] = (
    city_night_cm["night_stores"]
    * number_of_nights
    * 2300
)

city_night_cm["total_night_cm"] = (
    city_night_cm["base_cm"]
    - city_night_cm["store_cost"]
)

city_night_cm["cm_per_order"] = (
    city_night_cm["total_night_cm"]
    / city_night_cm["night_orders"]
)

print("\n--- QUESTION 7: NIGHT CM BY CITY ---")
print(city_night_cm.sort_values("cm_per_order").round(2))
# QUESTION 8: NIGHT REPEAT RATE

night_customer_orders = (
    night.groupby("customer_id")
    .size()
)

total_night_customers = len(night_customer_orders)

repeat_night_customers = (
    night_customer_orders >= 2
).sum()

night_repeat_rate = (
    repeat_night_customers / total_night_customers
) * 100

print("\n--- QUESTION 8: NIGHT REPEAT RATE ---")
print("Customers with night orders:", total_night_customers)
print("Customers with 2+ night orders:", repeat_night_customers)
print("Night repeat rate:", round(night_repeat_rate, 2), "%")
# QUESTION 9: REFUND RATE - NIGHT VS DAY

# Link refunds to original orders
refund_orders["original_order_id"] = (
    refund_orders["order_id"].str.replace("-R", "", regex=False)
)

# Bring the original order's time category and city
refund_analysis = refund_orders.merge(
    post_launch_delivered[
        ["order_id", "time_category"]
    ],
    left_on="original_order_id",
    right_on="order_id",
    how="inner"
)

# Calculate delivered GMV by time category
delivered_gmv = (
    post_launch_delivered.groupby("time_category")["gmv"].sum()
)

# Refund GMV is negative, so convert to positive for refund rate
refunded_gmv = (
    refund_analysis.groupby("time_category")["gmv"]
    .sum().abs()
)

refund_rate = (
    refunded_gmv / delivered_gmv
) * 100

refund_results = pd.DataFrame({
    "Delivered_GMV": delivered_gmv,
    "Refunded_GMV": refunded_gmv,
    "Refund_Rate_Percentage": refund_rate
})

print("\n--- QUESTION 9: REFUND RATE ---")
print(refund_results.round(2))
# QUESTION 10: DUPLICATE ROWS REMOVED

raw_rows = len(orders)
unique_order_ids = orders["order_id"].nunique()
duplicate_rows_removed = raw_rows - unique_order_ids

print("\n--- QUESTION 10: DUPLICATE ROWS REMOVED ---")
print("Original rows:", raw_rows)
print("Unique order IDs:", unique_order_ids)
print("Duplicate rows removed:", duplicate_rows_removed)
# QUESTION 11: UTC TIMESTAMP ROWS

utc_rows = (
    orders["created_at"]
    .astype(str)
    .str.strip()
    .str.endswith("Z")
    .sum()
)

print("\n--- QUESTION 11: UTC TIMESTAMP ROWS ---")
print("Raw rows with UTC timestamps:", utc_rows)
# QUESTION 12: EXPERIMENT AUDIT

experiment = pd.read_csv("experiment_assignment.csv")

print("\n--- EXPERIMENT DATA ---")
print("Columns:", experiment.columns.tolist())
print("\nFirst 10 rows:")
print(experiment.head(10).to_string(index=False))

print("\nGroup distribution:")
print(experiment.head())
# QUESTION 12: EXPERIMENT ANALYSIS

# Count night orders per customer
night_orders_per_customer = (
    night.groupby("customer_id")
    .size()
    .reset_index(name="night_orders")
)

# Include every assigned customer, including those with zero orders
experiment_results = experiment.merge(
    night_orders_per_customer,
    on="customer_id",
    how="left"
)

experiment_results["night_orders"] = (
    experiment_results["night_orders"].fillna(0)
)

# Calculate results for each experiment group
group_results = (
    experiment_results.groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "nunique"),
        total_night_orders=("night_orders", "sum"),
        night_orders_per_user=("night_orders", "mean")
    )
)

# Calculate percentage lift
treatment_rate = group_results.loc[
    "free_delivery", "night_orders_per_user"
]

control_rate = group_results.loc[
    "control", "night_orders_per_user"
]

lift = ((treatment_rate - control_rate) / control_rate) * 100

print("\n--- QUESTION 12: EXPERIMENT RESULTS ---")
print(group_results.round(4))

print("\nFree delivery lift:", round(lift, 2), "%")
# EXPERIMENT: STATISTICAL SIGNIFICANCE

from scipy import stats
import numpy as np

control = experiment_results[
    experiment_results["experiment_group"] == "control"
]["night_orders"]

treatment = experiment_results[
    experiment_results["experiment_group"] == "free_delivery"
]["night_orders"]

# Welch's two-sample t-test
t_stat, p_value = stats.ttest_ind(
    treatment,
    control,
    equal_var=False
)

# Difference in average night orders per user
difference = treatment.mean() - control.mean()

# 95% confidence interval
se = np.sqrt(
    treatment.var(ddof=1) / len(treatment)
    + control.var(ddof=1) / len(control)
)

df = (
    (treatment.var(ddof=1) / len(treatment)
     + control.var(ddof=1) / len(control)) ** 2
    /
    (
        (treatment.var(ddof=1) / len(treatment)) ** 2
        / (len(treatment) - 1)
        +
        (control.var(ddof=1) / len(control)) ** 2
        / (len(control) - 1)
    )
)

critical_value = stats.t.ppf(0.975, df)

lower = difference - critical_value * se
upper = difference + critical_value * se

print("\n--- EXPERIMENT SIGNIFICANCE TEST ---")
print("Difference:", round(difference, 4))
print("95% Confidence Interval:", round(lower, 4), "to", round(upper, 4))
print("P-value:", round(p_value, 6))
print("Statistically significant:", p_value < 0.05)

# EXPERIMENT: RANDOMISATION CHECK

print("\n--- RANDOMISATION CHECK ---")

print(
    experiment["experiment_group"].value_counts()
)

group_sizes = (
    experiment.groupby("experiment_group")["customer_id"]
    .nunique()
)

print("\nUnique assigned customers:")
print(group_sizes)

print(
    "\nAssignment date distribution:"
)
print(
    experiment.groupby(
        ["assigned_at", "experiment_group"]
    ).size()
)
# EXPERIMENT: NIGHT CONVERSION RATE

experiment_results["converted"] = (
    experiment_results["night_orders"] >= 1
)

conversion_results = (
    experiment_results.groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "nunique"),
        converted_users=("converted", "sum")
    )
)

conversion_results["conversion_rate"] = (
    conversion_results["converted_users"]
    / conversion_results["assigned_users"] * 100
)

print("\n--- NIGHT CONVERSION RATE ---")
print(conversion_results.round(2))
# EXPERIMENT: NIGHT AOV

experiment_night_orders = night.merge(
    experiment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="inner"
)

aov_experiment = (
    experiment_night_orders.groupby("experiment_group")
    .agg(
        night_orders=("order_id", "count"),
        total_gmv=("gmv", "sum"),
        night_aov=("gmv", "mean")
    )
)

print("\n--- EXPERIMENT NIGHT AOV ---")
print(aov_experiment.round(2))
print("\n--- DELIVERY FEE BY EXPERIMENT GROUP ---")

fee_analysis = experiment_night_orders.groupby(
    "experiment_group"
).agg(
    orders=("order_id", "count"),
    average_delivery_fee=("delivery_fee", "mean"),
    total_delivery_fee=("delivery_fee", "sum")
)

print(fee_analysis.round(2))
# EXPERIMENT: CONTRIBUTION MARGIN BY GROUP

# Calculate net revenue
experiment_night_orders["net_revenue"] = (
    0.22 * (
        experiment_night_orders["gmv"]
        - experiment_night_orders["discount"]
    )
    + experiment_night_orders["delivery_fee"]
)

# Calculate contribution margin before fixed night store costs
experiment_night_orders["base_cm"] = (
    experiment_night_orders["net_revenue"]
    - experiment_night_orders["rider_cost_per_order"]
    - 7.0
)

# EXPERIMENT: WEEKLY NIGHT ORDER TREND
# Include ALL assigned users, including zero-order users

experiment_night_orders["week"] = (
    experiment_night_orders["created_at_ist"]
    .dt.tz_convert(None)
    .dt.to_period("W")
)

# Count night orders per customer per week
weekly_customer_orders = (
    experiment_night_orders.groupby(
        ["customer_id", "experiment_group", "week"]
    )
    .size()
    .reset_index(name="night_orders")
)

# Create all customer-week combinations
all_weeks = sorted(weekly_customer_orders["week"].unique())

weekly_base = experiment[
    ["customer_id", "experiment_group"]
].drop_duplicates()

weekly_base = weekly_base.merge(
    pd.DataFrame({"week": all_weeks}),
    how="cross"
)

# Add orders, including zero-order customers
weekly_results = weekly_base.merge(
    weekly_customer_orders,
    on=["customer_id", "experiment_group", "week"],
    how="left"
)

weekly_results["night_orders"] = (
    weekly_results["night_orders"].fillna(0)
)

# Calculate orders per assigned user
weekly_summary = (
    weekly_results.groupby(["week", "experiment_group"])
    .agg(
        assigned_users=("customer_id", "nunique"),
        night_orders=("night_orders", "sum"),
        orders_per_user=("night_orders", "mean")
    )
    .reset_index()
)

# Pivot to calculate weekly lift
weekly_lift = weekly_summary.pivot(
    index="week",
    columns="experiment_group",
    values="orders_per_user"
)

weekly_lift["lift_percentage"] = (
    (weekly_lift["free_delivery"] - weekly_lift["control"])
    / weekly_lift["control"]
) * 100

print("\n--- WEEKLY EXPERIMENT LIFT ---")
print(weekly_lift.round(3).to_string())
# TRUE CONTRIBUTION PER ASSIGNED USER

# Total contribution by experiment group
total_margin = (
    experiment_night_orders.groupby("experiment_group")["base_cm"]
    .sum()
)

# Total assigned users, including customers with zero orders
assigned_users = (
    experiment.groupby("experiment_group")["customer_id"]
    .nunique()
)

# Combine results
true_margin = pd.DataFrame({
    "total_margin": total_margin,
    "assigned_users": assigned_users
})

true_margin["cm_per_assigned_user"] = (
    true_margin["total_margin"] / true_margin["assigned_users"]
)

print("\n--- TRUE CONTRIBUTION PER ASSIGNED USER ---")
print(true_margin.round(2))