
import pandas as pd
import numpy as np

# Load orders dataset
orders = pd.read_csv("orders.csv")

# Display first five records
print("\n--- FIRST 5 ORDERS ---")
print(orders.head())

# Dataset dimensions
print("\n--- DATASET SHAPE ---")
print("Rows and columns:", orders.shape)

# Column information
print("\n--- DATASET INFORMATION ---")
print(orders.info())

# Missing values
print("\n--- MISSING VALUES ---")
print(orders.isnull().sum())

# Order status distribution
print("\n--- ORDER STATUS ---")
print(orders["status"].value_counts())


# DUPLICATE ORDER ANALYSIS

print("\n--- DUPLICATE ANALYSIS ---")

# Count repeated order IDs
duplicate_count = orders.duplicated(
    subset=["order_id"]
).sum()

print("Duplicate order rows:", duplicate_count)

# Display all records belonging to repeated IDs
duplicates = orders[
    orders.duplicated(
        subset=["order_id"],
        keep=False
    )
].sort_values("order_id")

print("\nSample duplicate records:")
print(duplicates.head(20))

# Count unique order IDs
print("\nUnique order IDs:", orders["order_id"].nunique())


# Check exact duplicate rows across all columns

exact_duplicates = orders.duplicated().sum()

print("Exact duplicate rows:", exact_duplicates)

# Check how many order IDs appear more than twice

order_frequency = orders["order_id"].value_counts()

print(
    "Order IDs appearing more than twice:",
    (order_frequency > 2).sum()
)

# Check maximum frequency
print(
    "Maximum occurrence of one order ID:",
    order_frequency.max()
)


# INVESTIGATE NON-EXACT DUPLICATES

# Find all repeated order IDs
repeated_ids = orders[
    orders.duplicated(
        subset=["order_id"],
        keep=False
    )
]

# Remove exact duplicate rows temporarily
# from this investigation only
non_exact = repeated_ids.drop_duplicates()

print("\n--- NON-EXACT DUPLICATE ANALYSIS ---")

print("Rows with repeated IDs:", len(repeated_ids))

print("Distinct records with repeated IDs:", len(non_exact))

print("\nStatus distribution:")
print(non_exact["status"].value_counts())

print("\nRepeated order ID examples:")
print(
    non_exact.sort_values("order_id").head(30).to_string(index=False)
)


# SOURCE SYSTEM ANALYSIS

print("\n--- SOURCE SYSTEM DISTRIBUTION ---")

print(orders["source_system"].value_counts())

print("\n--- DUPLICATES BY SOURCE SYSTEM ---")

print(
    orders.groupby("source_system")
    .agg(
        total_rows=("order_id", "size"),
        unique_orders=("order_id", "nunique")
    )
)

print("\n--- STATUS BY SOURCE SYSTEM ---")

print(
    pd.crosstab(
        orders["source_system"],
        orders["status"]
    )
)


# DUPLICATES WITHIN EACH SOURCE

print("\n--- DUPLICATES WITHIN EACH SOURCE ---")

for source in orders["source_system"].unique():

    source_data = orders[
        orders["source_system"] == source
    ]

    duplicate_ids = source_data.duplicated(
        subset=["order_id"]
    ).sum()

    print(f"\nSource: {source}")
    print("Total rows:", len(source_data))
    print("Unique orders:", source_data["order_id"].nunique())
    print("Repeated IDs:", duplicate_ids)


# Check IDs that exist in both systems

app_ids = set(
    orders.loc[
        orders["source_system"] == "app",
        "order_id"
    ]
)

legacy_ids = set(
    orders.loc[
        orders["source_system"] == "legacy_pos",
        "order_id"
    ]
)

common_ids = app_ids.intersection(legacy_ids)

print("\n--- CROSS-SYSTEM OVERLAP ---")
print("Orders present in both systems:", len(common_ids))


# TIMESTAMP FORMAT INVESTIGATION

print("\n--- SOURCE SYSTEM TIMESTAMP EXAMPLES ---")

for source in orders["source_system"].unique():

    sample = orders.loc[
        orders["source_system"] == source,
        "created_at"
    ].head(5)

    print(f"\n{source}:")
    print(sample.to_string(index=False))


# Count timestamps ending with Z (UTC marker)

utc_count = orders["created_at"].str.endswith(
    "Z",
    na=False
).sum()

print("\nUTC-stamped rows:", utc_count)

print(
    "Non-Z timestamp rows:",
    len(orders) - utc_count
)


# TIMESTAMP STANDARDISATION

# Convert all timestamps into IST
orders["created_at_ist"] = pd.NaT

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at"],
    utc=True,
    errors="coerce"
)

# App timestamps are actually IST, not UTC.
app_mask = orders["source_system"] == "app"

orders.loc[app_mask, "created_at_ist"] = (
    orders.loc[app_mask, "created_at"]
    .pipe(pd.to_datetime, errors="coerce")
    .dt.tz_localize("Asia/Kolkata")
)

# Legacy POS timestamps are UTC.
# Convert the entire column to IST.
orders["created_at_ist"] = (
    orders["created_at_ist"]
    .dt.tz_convert("Asia/Kolkata")
)

print("\n--- TIMESTAMP CONVERSION ---")

print(
    orders[
        ["source_system", "created_at", "created_at_ist"]
    ].head(10)
)

print("\nMissing converted timestamps:")
print(orders["created_at_ist"].isna().sum())


# CITY QUALITY CHECK

print("\n--- UNIQUE CITY NAMES ---")

print("Number of unique city values:",
      orders["city"].nunique())

print("\nCity name frequency:")

print(
    orders["city"]
    .value_counts()
    .to_string()
)


# CITY STANDARDISATION

# Create a mapping dictionary
city_mapping = {
    "mumbai": "Mumbai",
    "bombay": "Mumbai",

    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",

    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",

    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

# Standardise city names
orders["city_clean"] = (
    orders["city"]
    .str.strip()
    .str.lower()
    .map(city_mapping)
)

# Check results
print("\n--- CITY STANDARDISATION ---")

print("Original unique cities:", orders["city"].nunique())

print("Cleaned unique cities:", orders["city_clean"].nunique())

print("\nCleaned city distribution:")
print(orders["city_clean"].value_counts())

print("\nUnmapped city values:")
print(orders.loc[
    orders["city_clean"].isna(),
    "city"
].unique())

print("\n--- TEST ORDER AUDIT ---")

print("Test order distribution:")
print(orders["is_test"].value_counts(dropna=False))

print("\nTest orders:", orders["is_test"].sum())
print("Non-test orders:", (~orders["is_test"]).sum())

print("\n--- REFUND AUDIT ---")

print("Status distribution:")
print(orders["status"].value_counts())

print("\nRefund rows:")
refunds = orders[orders["status"] == "REFUNDED"]

print("Total refund rows:", len(refunds))
print("Negative GMV refund rows:", (refunds["gmv"] < 0).sum())
print("Zero GMV refund rows:", (refunds["gmv"] == 0).sum())
print("Positive GMV refund rows:", (refunds["gmv"] > 0).sum())

print("\nSample refund records:")
print(refunds[["order_id", "status", "gmv", "discount"]].head(10))

print("\n--- REFUND LINKAGE AUDIT ---")

refunds = orders[orders["status"] == "REFUNDED"].copy()

refunds["original_order_id"] = (
    refunds["order_id"].str.replace("-R", "", regex=False)
)

delivered_ids = set(
    orders.loc[orders["status"] == "DELIVERED", "order_id"]
)

refunds["original_exists"] = refunds["original_order_id"].isin(delivered_ids)

print("Total refund rows:", len(refunds))
print("Refunds linked to delivered orders:", refunds["original_exists"].sum())
print("Refunds without matching delivered order:", (~refunds["original_exists"]).sum())

print("\nUnmatched refund samples:")
print(
    refunds.loc[
        ~refunds["original_exists"],
        ["order_id", "original_order_id", "gmv"]
    ].head(10)
)

print("\n--- DUPLICATE CONFLICT AUDIT ---")

duplicate_ids = orders[
    orders.duplicated("order_id", keep=False)
]

check_columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "city_clean",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

conflicts = (
    duplicate_ids.groupby("order_id")[check_columns]
    .nunique(dropna=False)
)

print("Repeated order IDs:", len(conflicts))

print("\nNumber of IDs with conflicts by column:")
print((conflicts > 1).sum())

print("\nSample conflicting records:")
print(
    duplicate_ids[
        duplicate_ids["order_id"].isin(
            conflicts[(conflicts > 1).any(axis=1)].index[:5]
        )
    ][["order_id", "source_system", "created_at"] + check_columns]
)

print("\n--- FINAL DUPLICATE COUNTS ---")

print("Raw rows:", len(orders))
print("Unique order IDs:", orders["order_id"].nunique())
print("Duplicate rows to remove:", orders.duplicated("order_id").sum())

orders_clean = orders.drop_duplicates(
    subset="order_id",
    keep="first"
).copy()

print("Rows after deduplication:", len(orders_clean))
print("Remaining duplicate IDs:", orders_clean["order_id"].duplicated().sum())

print("\n--- MISSING VALUE AUDIT AFTER DEDUPLICATION ---")

print(orders_clean.isnull().sum())

print("\nMissing delivered minutes by status:")
print(
    orders_clean.groupby("status")["delivered_minutes"]
    .apply(lambda x: x.isna().sum())
)

print("\nMissing values in important columns:")
important_columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "city_clean",
    "created_at_ist",
    "gmv",
    "discount",
    "delivery_fee",
    "delivered_minutes"
]

print(orders_clean[important_columns].isnull().sum())

print("\n--- MISSING DELIVERY TIME BY STATUS ---")

print(
    orders_clean.groupby("status")["delivered_minutes"]
    .agg(
        total_rows="size",
        missing_values=lambda x: x.isna().sum()
    )
)

print("\nMissing delivery times by status (%):")

print(
    orders_clean.groupby("status")["delivered_minutes"]
    .apply(lambda x: round(x.isna().mean() * 100, 2))
)

print("\n--- CREATING CLEANED DATASET ---")

# Remove test orders
orders_clean = orders_clean[
    orders_clean["is_test"] == False
].copy()

# Keep delivered orders for operational analysis
delivered_orders = orders_clean[
    orders_clean["status"] == "DELIVERED"
].copy()

# Keep refunds separately for financial analysis
refund_orders = orders_clean[
    orders_clean["status"] == "REFUNDED"
].copy()

print("Non-test records:", len(orders_clean))
print("Delivered orders:", len(delivered_orders))
print("Refund records:", len(refund_orders))
print("Cancelled records:", 
      (orders_clean["status"] == "CANCELLED").sum())

# Save cleaned datasets
orders_clean.to_csv("cleaned_all_orders.csv", index=False)
delivered_orders.to_csv("cleaned_delivered_orders.csv", index=False)
refund_orders.to_csv("cleaned_refund_orders.csv", index=False)

print("\nAll cleaned datasets saved successfully!")