
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import duckdb
from pathlib import Path

app = FastAPI(title="Zippto Analytics API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173","https://zipptopia-night-owl-analytics.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Connect to DuckDB
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "zippto.duckdb"

def get_connection():
    return duckdb.connect(str(DB_PATH), read_only=True)

@app.get("/")
def home():
    return {"message": "Zippto Analytics API is running!"}


@app.get("/api/kpis")
def get_kpis():
    con = get_connection()

    try:
        result = con.execute("""
            WITH order_data AS (
                SELECT
                    gmv,
                    EXTRACT(
                        HOUR FROM timezone(
                            'Asia/Kolkata',
                            TRY_CAST(created_at_ist AS TIMESTAMPTZ)
                        )
                    ) AS order_hour
                FROM delivered_orders
            )
            SELECT
                COUNT(*) AS total_orders,
                ROUND(SUM(gmv), 2) AS total_gmv,
                ROUND(AVG(gmv), 2) AS average_order_value,

                COUNT(CASE
                    WHEN order_hour >= 0 AND order_hour < 4
                    THEN 1
                END) AS night_orders,

                COUNT(CASE
                    WHEN order_hour >= 4
                    THEN 1
                END) AS day_orders

            FROM order_data
        """).fetchone()

        return {
            "total_orders": result[0],
            "total_gmv": result[1],
            "average_order_value": result[2],
            "night_orders": result[3],
            "day_orders": result[4]
        }

    finally:
        con.close()


@app.get("/api/city-performance")
def get_city_performance():
    con = get_connection()

    try:
        result = con.execute("""
            SELECT
                city_clean AS city,
                COUNT(*) AS total_orders,
                ROUND(SUM(gmv), 2) AS total_gmv,
                ROUND(AVG(gmv), 2) AS average_order_value
            FROM delivered_orders
            GROUP BY city_clean
            ORDER BY total_gmv DESC
        """).df()

        return result.to_dict(orient="records")

    finally:
        con.close()

@app.get("/api/time-performance")
def get_time_performance():
    con = get_connection()

    try:
        result = con.execute("""
            WITH order_data AS (
                SELECT
                    gmv,
                    promised_minutes,
                    delivered_minutes,
                    EXTRACT(
                        HOUR FROM timezone(
                            'Asia/Kolkata',
                            TRY_CAST(created_at_ist AS TIMESTAMPTZ)
                        )
                    ) AS order_hour
                FROM delivered_orders
            )
            SELECT
                CASE
                    WHEN order_hour < 4 THEN 'Night'
                    ELSE 'Day'
                END AS time_category,

                COUNT(*) AS total_orders,
                ROUND(AVG(gmv), 2) AS average_order_value,

                ROUND(
                    100.0 * COUNT(
                        CASE
                            WHEN delivered_minutes <= promised_minutes
                            THEN 1
                        END
                    ) / COUNT(*), 2
                ) AS on_time_percentage

            FROM order_data
            GROUP BY time_category
            ORDER BY time_category
        """).df()

        return result.to_dict(orient="records")

    finally:
        con.close()



@app.get("/api/contribution-margin")
def get_contribution_margin():
    import json

    con = get_connection()

    try:
        # Load cost assumptions
        with open(BASE_DIR / "cost_sheet.json", "r") as file:
            costs = json.load(file)

        gross_margin = costs["gross_margin_on_goods"]
        packaging_cost = costs["packaging_cost_per_order"]
        night_store_cost = costs[
            "night_store_cost_per_store_per_night_inr"
        ]

        rider_path = (BASE_DIR / "cost_rider_by_hour.csv").as_posix()
        stores_path = (BASE_DIR / "stores.csv").as_posix()

        # Calculate variable contribution margin
        result = con.execute(f"""
            WITH orders AS (
                SELECT
                    gmv,
                    discount,
                    delivery_fee,

                    EXTRACT(
                        HOUR FROM timezone(
                            'Asia/Kolkata',
                            TRY_CAST(created_at_ist AS TIMESTAMPTZ)
                        )
                    ) AS order_hour

                FROM delivered_orders

                WHERE CAST(
                    TRY_CAST(created_at_ist AS TIMESTAMPTZ)
                    AT TIME ZONE 'Asia/Kolkata'
                    AS DATE
                ) >= DATE '2026-09-28'
            ),    

            order_costs AS (
                SELECT
                    CASE
                        WHEN o.order_hour < 4 THEN 'Night'
                        ELSE 'Day'
                    END AS time_category,

                    o.gmv,
                    o.discount,
                    o.delivery_fee,
                    r.rider_cost_per_order

                FROM orders o

                JOIN read_csv_auto('{rider_path}') r
                    ON o.order_hour = r.hour
            )

            SELECT
                time_category,

                COUNT(*) AS total_orders,

                ROUND(SUM(
                    {gross_margin} * (gmv - discount)
                    + delivery_fee
                    - rider_cost_per_order
                    - {packaging_cost}
                ), 2) AS variable_margin,

                ROUND(AVG(
                    {gross_margin} * (gmv - discount)
                    + delivery_fee
                    - rider_cost_per_order
                    - {packaging_cost}
                ), 2) AS variable_margin_per_order

            FROM order_costs

            GROUP BY time_category
            ORDER BY time_category

        """).df()

        # Count night-enabled stores by city
        store_info = con.execute(f"""
            SELECT
                city,
                COUNT(*) AS enabled_stores

            FROM read_csv_auto('{stores_path}')

            WHERE night_enabled = true

            GROUP BY city
        """).df()

        # Calculate number of calendar nights since launch
        date_range = con.execute("""
            SELECT
                DATEDIFF(
                    'day',
                    DATE '2026-09-28',
                    MAX(
                        CAST(
                            TRY_CAST(created_at_ist AS TIMESTAMPTZ)
                            AT TIME ZONE 'Asia/Kolkata'
                            AS DATE
                        )
                    )
                ) + 1

            FROM delivered_orders
        """).fetchone()[0]

        enabled_store_count = int(store_info["enabled_stores"].sum())

        total_store_nights = enabled_store_count * date_range

        total_fixed_cost = (
            total_store_nights * night_store_cost
        )

        # Extract night contribution values
        night_row = result[
            result["time_category"] == "Night"
        ].iloc[0]

        night_orders = int(night_row["total_orders"])

        night_variable_margin = float(
            night_row["variable_margin"]
        )

        # Final night contribution after fixed store costs
        final_night_margin = (
            night_variable_margin - total_fixed_cost
        )

        night_fixed_cost_per_order = (
            total_fixed_cost / night_orders
        )

        final_night_margin_per_order = (
            final_night_margin / night_orders
        )

        return {
            "performance": result.to_dict(orient="records"),

            "fixed_cost_details": {
                "night_enabled_stores": enabled_store_count,
                "calendar_nights": date_range,
                "total_store_nights": total_store_nights,
                "cost_per_store_per_night": night_store_cost,
                "total_fixed_night_store_cost": round(
                    total_fixed_cost, 2
                )
            },

            "night_final_economics": {
                "night_orders": night_orders,
                "variable_margin": round(
                    night_variable_margin, 2
                ),
                "fixed_cost_per_order": round(
                    night_fixed_cost_per_order, 2
                ),
                "final_contribution_margin": round(
                    final_night_margin, 2
                ),
                "final_margin_per_order": round(
                    final_night_margin_per_order, 2
                )
            },

            "night_enabled_stores_by_city":
                store_info.to_dict(orient="records")
        }

    finally:
        con.close()

@app.get("/api/night-repeat-rate")
def get_night_repeat_rate():
    con = get_connection()

    try:
        result = con.execute("""
            WITH night_orders AS (
                SELECT
                    customer_id,
                    COUNT(*) AS night_order_count
                FROM delivered_orders

                WHERE created_at_ist >= '2026-09-28'

                AND EXTRACT(
                    HOUR FROM timezone(
                        'Asia/Kolkata',
                        TRY_CAST(created_at_ist AS TIMESTAMPTZ)
                    )
                ) < 4

                GROUP BY customer_id
            )

            SELECT
                COUNT(*) AS night_customers,

                COUNT(
                    CASE
                        WHEN night_order_count >= 2
                        THEN 1
                    END
                ) AS repeat_customers,

                ROUND(
                    100.0 * COUNT(
                        CASE
                            WHEN night_order_count >= 2
                            THEN 1
                        END
                    ) / COUNT(*), 2
                ) AS repeat_rate

            FROM night_orders

        """).fetchone()

        return {
            "night_customers": result[0],
            "repeat_customers": result[1],
            "repeat_rate_percentage": result[2]
        }

    finally:
        con.close()

@app.get("/api/refund-analysis")
def get_refund_analysis():
    con = get_connection()

    try:
        result = con.execute("""
            WITH delivered AS (
                SELECT
                    order_id,
                    gmv,
                    CASE
                        WHEN EXTRACT(
                            HOUR FROM timezone(
                                'Asia/Kolkata',
                                TRY_CAST(created_at_ist AS TIMESTAMPTZ)
                            )
                        ) < 4 THEN 'Night'
                        ELSE 'Day'
                    END AS time_category

                FROM delivered_orders

                WHERE created_at_ist >= '2026-09-28'
            ),

            refunds AS (
                SELECT
                    REPLACE(order_id, '-R', '') AS original_order_id,
                    SUM(ABS(gmv)) AS refunded_gmv

                FROM refund_orders

                GROUP BY original_order_id
            )

            SELECT
                d.time_category,

                COUNT(*) AS delivered_orders,

                ROUND(SUM(d.gmv), 2) AS delivered_gmv,

                ROUND(
                    SUM(COALESCE(r.refunded_gmv, 0)), 2
                ) AS refunded_gmv,

                ROUND(
                    100.0 * SUM(
                        COALESCE(r.refunded_gmv, 0)
                    ) / NULLIF(SUM(d.gmv), 0), 2
                ) AS refund_rate_percentage

            FROM delivered d

            LEFT JOIN refunds r
                ON d.order_id = r.original_order_id

            GROUP BY d.time_category

            ORDER BY d.time_category

        """).df()

        return result.to_dict(orient="records")

    finally:
        con.close()


@app.get("/api/experiment-analysis")
def get_experiment_analysis():
    import numpy as np
    from scipy import stats

    con = get_connection()

    try:
        assignment_path = (
            BASE_DIR / "experiment_assignment.csv"
        ).as_posix()

        # Get one row per assigned customer, including zero-order users
        customer_data = con.execute(f"""
            WITH assignments AS (
                SELECT
                    customer_id,
                    experiment_group
                FROM read_csv_auto('{assignment_path}')
            ),

            night_orders AS (
                SELECT
                    customer_id,
                    COUNT(*) AS night_order_count
                FROM delivered_orders
                WHERE created_at_ist >= '2026-09-28'
                  AND EXTRACT(
                      HOUR FROM timezone(
                          'Asia/Kolkata',
                          TRY_CAST(created_at_ist AS TIMESTAMPTZ)
                      )
                  ) < 4
                GROUP BY customer_id
            )

            SELECT
                a.customer_id,
                a.experiment_group,
                COALESCE(n.night_order_count, 0)
                    AS night_order_count

            FROM assignments a
            LEFT JOIN night_orders n
                ON a.customer_id = n.customer_id

        """).df()

        control = customer_data.loc[
            customer_data["experiment_group"] == "control",
            "night_order_count"
        ].to_numpy(dtype=float)

        treatment = customer_data.loc[
            customer_data["experiment_group"] == "free_delivery",
            "night_order_count"
        ].to_numpy(dtype=float)

        # Group-level metrics
        control_mean = float(np.mean(control))
        treatment_mean = float(np.mean(treatment))

        difference = treatment_mean - control_mean

        lift = (
            difference / control_mean * 100
            if control_mean > 0 else None
        )

        # Welch's independent samples t-test
        test = stats.ttest_ind(
            treatment,
            control,
            equal_var=False
        )

        # Welch confidence interval for mean difference
        n_t = len(treatment)
        n_c = len(control)

        var_t = np.var(treatment, ddof=1)
        var_c = np.var(control, ddof=1)

        se = np.sqrt(var_t / n_t + var_c / n_c)

        df = (
            (var_t / n_t + var_c / n_c) ** 2
            /
            (
                (var_t / n_t) ** 2 / (n_t - 1)
                +
                (var_c / n_c) ** 2 / (n_c - 1)
            )
        )

        critical_value = stats.t.ppf(0.975, df)

        ci_lower = difference - critical_value * se
        ci_upper = difference + critical_value * se

        # Conversion metrics
        control_conversion = float(np.mean(control > 0) * 100)
        treatment_conversion = float(np.mean(treatment > 0) * 100)

        return {
            "group_results": [
                {
                    "experiment_group": "control",
                    "assigned_users": n_c,
                    "total_night_orders": int(np.sum(control)),
                    "night_orders_per_user": round(control_mean, 4),
                    "night_conversion_percentage": round(
                        control_conversion, 2
                    )
                },
                {
                    "experiment_group": "free_delivery",
                    "assigned_users": n_t,
                    "total_night_orders": int(np.sum(treatment)),
                    "night_orders_per_user": round(treatment_mean, 4),
                    "night_conversion_percentage": round(
                        treatment_conversion, 2
                    )
                }
            ],

            "experiment_statistics": {
                "absolute_difference_orders_per_user": round(
                    difference, 4
                ),
                "relative_lift_percentage": round(lift, 2),
                "confidence_interval_95": {
                    "lower": round(float(ci_lower), 4),
                    "upper": round(float(ci_upper), 4)
                },
                "welch_t_statistic": round(float(test.statistic), 4),
                "p_value": float(test.pvalue),
                "statistically_significant": bool(
                    test.pvalue < 0.05
                ),
                "significance_level": 0.05
            }
        }
    finally:
        con.close()


@app.get("/api/weekly-experiment-trend")
def weekly_experiment_trend():
    con = get_connection()

    query = """
    WITH weeks AS (
        SELECT DISTINCT
            DATE_TRUNC('week', created_at_ist)::DATE AS week_start
        FROM delivered_orders
        WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
          AND created_at_ist < TIMESTAMP '2026-11-23 00:00:00'
    ),

    weekly_orders AS (
        SELECT
            a.experiment_group,
            w.week_start,
            COUNT(d.order_id) AS night_orders
        FROM experiment_assignment a
        CROSS JOIN weeks w
        LEFT JOIN delivered_orders d
            ON a.customer_id = d.customer_id
            AND DATE_TRUNC('week', d.created_at_ist)::DATE = w.week_start
            AND EXTRACT(HOUR FROM d.created_at_ist) BETWEEN 0 AND 3
        GROUP BY 1, 2
    ),

    group_sizes AS (
        SELECT
            experiment_group,
            COUNT(*) AS assigned_users
        FROM experiment_assignment
        GROUP BY experiment_group
    )

    SELECT
        wo.experiment_group,
        wo.week_start,
        gs.assigned_users,
        wo.night_orders,
        wo.night_orders * 1.0 / gs.assigned_users
            AS night_orders_per_user
    FROM weekly_orders wo
    JOIN group_sizes gs
        ON wo.experiment_group = gs.experiment_group
    ORDER BY wo.week_start, wo.experiment_group
    """

    try:
        result = con.execute(query).df()

        pivot = result.pivot(
            index="week_start",
            columns="experiment_group",
            values="night_orders_per_user"
        ).reset_index()

        pivot["weekly_lift_percentage"] = (
            (pivot["free_delivery"] - pivot["control"])
            / pivot["control"]
        ) * 100

        weekly_lift = []

        for _, row in pivot.iterrows():
            weekly_lift.append({
                "week_start": str(row["week_start"]),
                "control_orders_per_user": round(
                    float(row["control"]), 4
                ),
                "free_delivery_orders_per_user": round(
                    float(row["free_delivery"]), 4
                ),
                "weekly_lift_percentage": round(
                    float(row["weekly_lift_percentage"]), 2
                )
            })

        return weekly_lift

    finally:
        con.close()
@app.get("/api/randomisation-check")
def randomisation_check():
    import pandas as pd
    import numpy as np
    from scipy import stats

    con = get_connection()

    customers_path = (
        BASE_DIR / "customers.csv"
    ).as_posix()

    try:
        data = con.execute(f"""
            SELECT
                a.customer_id,
                a.experiment_group,
                c.city,
                DATE_DIFF(
                    'day',
                    CAST(c.signup_date AS DATE),
                    CAST(a.assigned_at AS DATE)
                ) AS signup_tenure_days

            FROM experiment_assignment a

            LEFT JOIN read_csv_auto('{customers_path}') c
                ON a.customer_id = c.customer_id
        """).df()

        # City distribution
        city_counts = pd.crosstab(
            data["experiment_group"],
            data["city"]
        )

        city_percentages = pd.crosstab(
            data["experiment_group"],
            data["city"],
            normalize="index"
        ) * 100

        chi2, city_p_value, _, _ = stats.chi2_contingency(
            city_counts
        )

        # Signup tenure comparison
        control = data.loc[
            data["experiment_group"] == "control",
            "signup_tenure_days"
        ].dropna()

        treatment = data.loc[
            data["experiment_group"] == "free_delivery",
            "signup_tenure_days"
        ].dropna()

        tenure_test = stats.ttest_ind(
            treatment,
            control,
            equal_var=False
        )

        return {
            "assigned_users": len(data),

            "city_distribution": {
                "counts": city_counts.to_dict(),
                "percentages": city_percentages.round(2).to_dict()
            },

            "city_balance_test": {
                "chi_square_statistic": round(float(chi2), 4),
                "p_value": float(city_p_value),
                "significant_difference": bool(city_p_value < 0.05)
            },

            "signup_tenure": {
                "control_average_days": round(float(control.mean()), 2),
                "free_delivery_average_days": round(float(treatment.mean()), 2),
                "welch_p_value": float(tenure_test.pvalue),
                "significant_difference": bool(tenure_test.pvalue < 0.05)
            }
        }

    finally:
        con.close()
@app.get("/api/experiment-economics")
def experiment_economics():
    import json

    con = get_connection()

    assignment_path = (
        BASE_DIR / "experiment_assignment.csv"
    ).as_posix()

    rider_path = (
        BASE_DIR / "cost_rider_by_hour.csv"
    ).as_posix()

    with open(BASE_DIR / "cost_sheet.json", "r") as file:
        costs = json.load(file)

    gross_margin = costs["gross_margin_on_goods"]
    packaging_cost = costs["packaging_cost_per_order"]

    try:
        result = con.execute(f"""
            WITH assignments AS (
                SELECT
                    customer_id,
                    experiment_group
                FROM read_csv_auto('{assignment_path}')
            ),

            group_sizes AS (
                SELECT
                    experiment_group,
                    COUNT(*) AS assigned_users
                FROM assignments
                GROUP BY experiment_group
            ),

            night_orders AS (
                SELECT
                    a.experiment_group,
                    d.order_id,
                    d.customer_id,
                    d.gmv,
                    d.discount,
                    d.delivery_fee,
                    EXTRACT(
                        HOUR FROM TRY_CAST(
                            d.created_at_ist AS TIMESTAMP
                        )
                    ) AS order_hour

                FROM delivered_orders d

                JOIN assignments a
                    ON d.customer_id = a.customer_id

                WHERE d.created_at_ist >= '2026-09-28'
                  AND EXTRACT(
                      HOUR FROM TRY_CAST(
                          d.created_at_ist AS TIMESTAMP
                      )
                  ) BETWEEN 0 AND 3
            ),

            order_economics AS (
                SELECT
                    n.*,
                    r.rider_cost_per_order,

                    (
                        {gross_margin} * (n.gmv - n.discount)
                        + n.delivery_fee
                        - r.rider_cost_per_order
                        - {packaging_cost}
                    ) AS contribution_margin

                FROM night_orders n

                JOIN read_csv_auto('{rider_path}') r
                    ON n.order_hour = r.hour
            )

            SELECT
                e.experiment_group,
                g.assigned_users,

                COUNT(*) AS night_orders,

                ROUND(SUM(e.gmv), 2) AS total_gmv,

                ROUND(AVG(e.gmv), 2) AS night_aov,

                ROUND(SUM(e.delivery_fee), 2)
                    AS total_delivery_fees,

                ROUND(
                    SUM(e.contribution_margin), 2
                ) AS total_variable_contribution,

                ROUND(
                    AVG(e.contribution_margin), 2
                ) AS contribution_per_order,

                ROUND(
                    SUM(e.contribution_margin)
                    / g.assigned_users, 2
                ) AS contribution_per_assigned_user

            FROM order_economics e

            JOIN group_sizes g
                ON e.experiment_group = g.experiment_group

            GROUP BY
                e.experiment_group,
                g.assigned_users

            ORDER BY e.experiment_group

        """).df()

        return result.to_dict(orient="records")

    finally:
        con.close()
@app.get("/api/debug-night-orders")
def debug_night_orders():
    con = get_connection()

    try:
        return con.execute("""
        SELECT
    COUNT(*) AS total_rows,

    MIN(CAST(
        TRY_CAST(created_at_ist AS TIMESTAMPTZ)
        AT TIME ZONE 'Asia/Kolkata' AS DATE
    )) AS earliest_date,

    MAX(CAST(
        TRY_CAST(created_at_ist AS TIMESTAMPTZ)
        AT TIME ZONE 'Asia/Kolkata' AS DATE
    )) AS latest_date

FROM delivered_orders
        """).fetchone()

    finally:
        con.close()

@app.get("/api/debug-missing-hours")
def debug_missing_hours():
    con = get_connection()

    try:
        rider_path = (
            BASE_DIR / "cost_rider_by_hour.csv"
        ).as_posix()

        result = con.execute(f"""
            WITH orders AS (
                SELECT
                    EXTRACT(
                        HOUR FROM timezone(
                            'Asia/Kolkata',
                            TRY_CAST(created_at_ist AS TIMESTAMPTZ)
                        )
                    ) AS order_hour
                FROM delivered_orders
                WHERE created_at_ist >= '2026-09-28'
            )

            SELECT
                order_hour,
                COUNT(*) AS order_count
            FROM orders
            WHERE order_hour NOT IN (
                SELECT hour
                FROM read_csv_auto('{rider_path}')
            )
            GROUP BY order_hour
            ORDER BY order_hour
        """).fetchall()

        return {"missing_hours": result}

    finally:
        con.close()

@app.get("/api/debug-null-hours")
def debug_null_hours():
    con = get_connection()

    try:
        result = con.execute("""
            SELECT
                COUNT(*) AS total_rows,

                COUNT(*) FILTER (
                    WHERE TRY_CAST(
                        created_at_ist AS TIMESTAMPTZ
                    ) IS NULL
                ) AS invalid_timestamps,

                COUNT(*) FILTER (
                    WHERE EXTRACT(
                        HOUR FROM timezone(
                            'Asia/Kolkata',
                            TRY_CAST(
                                created_at_ist AS TIMESTAMPTZ
                            )
                        )
                    ) IS NULL
                ) AS null_hours

            FROM delivered_orders

            WHERE created_at_ist >= '2026-09-28'
        """).fetchone()

        return {
            "total_rows": result[0],
            "invalid_timestamps": result[1],
            "null_hours": result[2]
        }

    finally:
        con.close()
@app.get("/api/debug-database")
def debug_database():
    con = get_connection()

    try:
        return con.execute("""
            SELECT
                COUNT(*) AS total_orders,

                COUNT(*) FILTER (
                    WHERE EXTRACT(
                        HOUR FROM timezone(
                            'Asia/Kolkata',
                            TRY_CAST(created_at_ist AS TIMESTAMPTZ)
                        )
                    ) < 4
                    AND CAST(
                        TRY_CAST(created_at_ist AS TIMESTAMPTZ)
                        AT TIME ZONE 'Asia/Kolkata'
                        AS DATE
                    ) >= DATE '2026-09-28'
                ) AS launch_night_orders,

                MIN(created_at_ist) AS first_order,
                MAX(created_at_ist) AS last_order

            FROM delivered_orders
        """).fetchone()

    finally:
        con.close()