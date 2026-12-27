
from fastapi import FastAPI, HTTPException
from typing import Optional
from fastapi.middleware.cors import CORSMiddleware
import duckdb
from pathlib import Path
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

groq_client = (
    Groq(api_key=GROQ_API_KEY)
    if GROQ_API_KEY
    else None
)

print("Groq API Key loaded:", bool(GROQ_API_KEY))
print("Groq Client ready:", groq_client is not None)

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


def build_filter_conditions(
    city=None,
    hour_band=None,
    week=None,
    experiment_group=None
):
    conditions = ["1=1"]
    params = []

    if city and city != "All":
        conditions.append("d.city_clean = ?")
        params.append(city)

    if hour_band and hour_band != "All":
        if hour_band == "Night":
            conditions.append("""
                EXTRACT(HOUR FROM d.created_at_ist AT TIME ZONE 'Asia/Kolkata') BETWEEN 0 AND 3
            """)
        elif hour_band == "Early Morning":
            conditions.append("""
                EXTRACT(HOUR FROM d.created_at_ist AT TIME ZONE 'Asia/Kolkata') BETWEEN 4 AND 5
            """)
        elif hour_band == "Day":
            conditions.append("""
                EXTRACT(HOUR FROM d.created_at_ist AT TIME ZONE 'Asia/Kolkata') BETWEEN 6 AND 21
            """)
        elif hour_band == "Late Evening":
            conditions.append("""
                EXTRACT(HOUR FROM d.created_at_ist AT TIME ZONE 'Asia/Kolkata') BETWEEN 22 AND 23
            """)

    if week and week != "All":
        conditions.append("""
            CAST(
                date_trunc(
                    'week',
                    d.created_at_ist AT TIME ZONE 'Asia/Kolkata'
                ) AS DATE
            ) = CAST(? AS DATE)
        """)
        params.append(week)

    if experiment_group and experiment_group != "All":
        conditions.append("""
            EXISTS (
                SELECT 1
                FROM experiment_assignment ea
                WHERE ea.customer_id = d.customer_id
                  AND ea.experiment_group = ?
            )
        """)
        params.append(experiment_group)

    return " AND ".join(conditions), params


def get_connection():
    return duckdb.connect(str(DB_PATH), read_only=True)

@app.get("/")
def home():
    return {"message": "Zippto Analytics API is running!"}



@app.get("/api/kpis")
def get_kpis(
    city: Optional[str] = None,
    hour_band: Optional[str] = None,
    week: Optional[str] = None,
    experiment_group: Optional[str] = None
):
    con = get_connection()

    try:
        where_clause, params = build_filter_conditions(
            city, hour_band, week, experiment_group
        )
    
        query = f"""
            WITH order_data AS (
                SELECT
                    d.gmv,
                    EXTRACT(
                        HOUR FROM d.created_at_ist AT TIME ZONE 'Asia/Kolkata'
                    ) AS order_hour
                FROM delivered_orders d
                WHERE {where_clause}
            )
            SELECT
                COUNT(*) AS total_orders,
                ROUND(SUM(gmv), 2) AS total_gmv,
                ROUND(AVG(gmv), 2) AS average_order_value,
                COUNT(CASE WHEN order_hour BETWEEN 0 AND 3 THEN 1 END)
                    AS night_orders,
                COUNT(CASE WHEN order_hour >= 4 THEN 1 END)
                    AS day_orders
            FROM order_data
        """

        result = con.execute(query, params).fetchone()

        return {
            "total_orders": result[0],
            "total_gmv": result[1] or 0,
            "average_order_value": result[2] or 0,
            "night_orders": result[3],
            "day_orders": result[4]
        }

    finally:
        con.close()



@app.get("/api/city-performance")
def get_city_performance(
    city: Optional[str] = None,
    hour_band: Optional[str] = None,
    week: Optional[str] = None,
    experiment_group: Optional[str] = None
):
    con = get_connection()

    try:
        where_clause, params = build_filter_conditions(
            city, hour_band, week, experiment_group
        )

        query = f"""
            SELECT
                d.city_clean AS city,
                COUNT(*) AS total_orders,
                ROUND(SUM(d.gmv), 2) AS total_gmv,
                ROUND(AVG(d.gmv), 2) AS average_order_value
            FROM delivered_orders d
            WHERE {where_clause}
            GROUP BY d.city_clean
            ORDER BY total_gmv DESC
        """

        result = con.execute(query, params).df()
        return result.to_dict(orient="records")

    finally:
        con.close()



@app.get("/api/time-performance")
def get_time_performance(
    city: Optional[str] = None,
    hour_band: Optional[str] = None,
    week: Optional[str] = None,
    experiment_group: Optional[str] = None
):
    con = get_connection()

    try:
        where_clause, params = build_filter_conditions(
            city, hour_band, week, experiment_group
        )

        query = f"""
            WITH order_data AS (
                SELECT
                    d.gmv,
                    d.promised_minutes,
                    d.delivered_minutes,
                    EXTRACT(
                        HOUR FROM d.created_at_ist AT TIME ZONE 'Asia/Kolkata'
                    ) AS order_hour
                FROM delivered_orders d
                WHERE {where_clause}
            )
            SELECT
                CASE
                    WHEN order_hour BETWEEN 0 AND 3 THEN 'Night'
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
                    ) / NULLIF(COUNT(*), 0), 2
                ) AS on_time_percentage
            FROM order_data
            GROUP BY time_category
            ORDER BY time_category
        """

        result = con.execute(query, params).df()
        return result.to_dict(orient="records")

    finally:
        con.close()


@app.get("/api/contribution-margin")
def get_contribution_margin(
    city: Optional[str] = None,
    hour_band: Optional[str] = None,
    week: Optional[str] = None,
    experiment_group: Optional[str] = None
):
    import json

    con = get_connection()

    try:
        with open(BASE_DIR / "cost_sheet.json", "r") as file:
            costs = json.load(file)

        gross_margin = costs["gross_margin_on_goods"]
        packaging_cost = costs["packaging_cost_per_order"]
        night_store_cost = costs[
            "night_store_cost_per_store_per_night_inr"
        ]

        rider_path = (BASE_DIR / "cost_rider_by_hour.csv").as_posix()
        stores_path = (BASE_DIR / "stores.csv").as_posix()

        # Calculate calendar nights included in the filter.
        if week and week != "All":
            nights_query = """
                SELECT
                    GREATEST(
                        0,
                        DATEDIFF(
                            'day',
                            GREATEST(
                                DATE '2026-09-28',
                                CAST(? AS DATE)
                            ),
                            LEAST(
                                MAX(
                                    CAST(
                                        created_at_ist AT TIME ZONE 'Asia/Kolkata'
                                        AS DATE
                                    )
                                ),
                                CAST(? AS DATE) + INTERVAL 6 DAY
                            )
                        ) + 1
                    )
                FROM delivered_orders
            """
            date_params = [week, week]
        else:
            nights_query = """
                SELECT
                    DATEDIFF(
                        'day',
                        DATE '2026-09-28',
                        MAX(
                            CAST(
                                created_at_ist AT TIME ZONE 'Asia/Kolkata'
                                AS DATE
                            )
                        )
                    ) + 1
                FROM delivered_orders
            """
            date_params = []

        calendar_nights = int(
            con.execute(nights_query, date_params).fetchone()[0] or 0
        )

        # Fixed-cost allocation conditions.
        allocation_conditions, allocation_params = build_filter_conditions(
            city=city,
            week=week
        )

        allocation_conditions += """
            AND CAST(
                d.created_at_ist AT TIME ZONE 'Asia/Kolkata' AS DATE
            ) >= DATE '2026-09-28'
        """

        allocation_query = f"""
            SELECT
                d.city_clean AS city,
                COUNT(*) AS night_orders
            FROM delivered_orders d
            WHERE {allocation_conditions}
              AND EXTRACT(
                  HOUR FROM d.created_at_ist AT TIME ZONE 'Asia/Kolkata'
              ) BETWEEN 0 AND 3
            GROUP BY d.city_clean
        """

        allocation_data = con.execute(
            allocation_query, allocation_params
        ).df()

        # Count night-enabled stores in each city.
        store_info = con.execute(f"""
            SELECT
                city,
                COUNT(*) AS enabled_stores
            FROM read_csv_auto('{stores_path}')
            WHERE night_enabled = true
            GROUP BY city
        """).df()

        stores_by_city = dict(zip(
            store_info["city"],
            store_info["enabled_stores"]
        ))

        allocation_by_city = {}

        for _, row in allocation_data.iterrows():
            city_name = row["city"]
            order_count = int(row["night_orders"])
            enabled_stores = int(stores_by_city.get(city_name, 0))

            fixed_cost = (
                enabled_stores * calendar_nights * night_store_cost
            )

            allocation_by_city[city_name] = {
                "night_orders": order_count,
                "fixed_cost": fixed_cost,
                "cost_per_order": (
                    fixed_cost / order_count if order_count else 0
                )
            }

        # Apply all selected filters to displayed orders.
        where_clause, params = build_filter_conditions(
            city, hour_band, week, experiment_group
        )

        where_clause += """
            AND CAST(
                d.created_at_ist AT TIME ZONE 'Asia/Kolkata' AS DATE
            ) >= DATE '2026-09-28'
        """

        query = f"""
            SELECT
                d.city_clean AS city,
                CASE
                    WHEN EXTRACT(
                        HOUR FROM d.created_at_ist AT TIME ZONE 'Asia/Kolkata'
                    ) BETWEEN 0 AND 3 THEN 'Night'
                    ELSE 'Day'
                END AS time_category,

                COUNT(*) AS total_orders,

                SUM(
                    {gross_margin} * (d.gmv - d.discount)
                    + d.delivery_fee
                    - r.rider_cost_per_order
                    - {packaging_cost}
                ) AS variable_margin

            FROM delivered_orders d

            JOIN read_csv_auto('{rider_path}') r
                ON EXTRACT(
                    HOUR FROM d.created_at_ist AT TIME ZONE 'Asia/Kolkata'
                ) = r.hour

            WHERE {where_clause}

            GROUP BY d.city_clean, time_category
            ORDER BY d.city_clean, time_category
        """

        result = con.execute(query, params).df()

        performance = []
        total_night_orders = 0
        total_night_variable = 0
        total_night_fixed = 0

        for _, row in result.iterrows():
            city_name = row["city"]
            category = row["time_category"]
            order_count = int(row["total_orders"])
            variable = float(row["variable_margin"])

            fixed = 0

            if category == "Night":
                allocation = allocation_by_city.get(city_name, {})
                cost_per_order = allocation.get("cost_per_order", 0)
                fixed = cost_per_order * order_count

                total_night_orders += order_count
                total_night_variable += variable
                total_night_fixed += fixed

            performance.append({
                "city": city_name,
                "time_category": category,
                "total_orders": order_count,
                "variable_margin": round(variable, 2),
                "variable_margin_per_order": round(
                    variable / order_count, 2
                ) if order_count else 0,
                "fixed_cost": round(fixed, 2),
                "fixed_cost_per_order": round(
                    fixed / order_count, 2
                ) if order_count else 0,
                "final_contribution_margin": round(
                    variable - fixed, 2
                ),
                "final_margin_per_order": round(
                    (variable - fixed) / order_count, 2
                ) if order_count else 0
            })

        total_fixed_cost = sum(
            item["fixed_cost"]
            for item in allocation_by_city.values()
        )

        total_enabled_stores = sum(
            stores_by_city.get(name, 0)
            for name in allocation_by_city
        )

        final_night_margin = (
            total_night_variable - total_night_fixed
        )

        return {
            "performance": performance,

            "fixed_cost_details": {
                "night_enabled_stores": total_enabled_stores,
                "calendar_nights": calendar_nights,
                "total_store_nights": total_enabled_stores * calendar_nights,
                "cost_per_store_per_night": night_store_cost,
                "total_fixed_night_store_cost": round(
                    total_fixed_cost, 2
                )
            },

            "night_final_economics": {
                "night_orders": total_night_orders,
                "variable_margin": round(total_night_variable, 2),
                "fixed_cost_per_order": round(
                    total_night_fixed / total_night_orders, 2
                ) if total_night_orders else 0,
                "final_contribution_margin": round(
                    final_night_margin, 2
                ),
                "final_margin_per_order": round(
                    final_night_margin / total_night_orders, 2
                ) if total_night_orders else 0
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

@app.get("/api/night-customer-behaviour")
def night_customer_behaviour():
    con = get_connection()

    try:
        result = con.execute("""
            WITH night_customers AS (
                SELECT DISTINCT customer_id
                FROM delivered_orders
                WHERE EXTRACT(
                    HOUR FROM created_at_ist
                    AT TIME ZONE 'Asia/Kolkata'
                ) BETWEEN 0 AND 3
            ),

            day_customers AS (
                SELECT DISTINCT customer_id
                FROM delivered_orders
                WHERE EXTRACT(
                    HOUR FROM created_at_ist
                    AT TIME ZONE 'Asia/Kolkata'
                ) BETWEEN 4 AND 23
            )

            SELECT
                COUNT(*) AS night_customers,

                COUNT(*) FILTER (
                    WHERE d.customer_id IS NOT NULL
                ) AS also_daytime_customers,

                ROUND(
                    100.0 * COUNT(*) FILTER (
                        WHERE d.customer_id IS NOT NULL
                    ) / NULLIF(COUNT(*), 0),
                    2
                ) AS daytime_overlap_percentage

            FROM night_customers n

            LEFT JOIN day_customers d
                ON n.customer_id = d.customer_id

        """).fetchone()

        return {
            "night_customers": result[0],
            "also_daytime_customers": result[1],
            "daytime_overlap_percentage": result[2]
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

@app.get("/api/filter-options")
def get_filter_options():
    con = get_connection()

    try:
        weeks = con.execute("""
            SELECT DISTINCT
                CAST(
                    date_trunc(
                        'week',
                        created_at_ist AT TIME ZONE 'Asia/Kolkata'
                    ) AS DATE
                ) AS week_start
            FROM delivered_orders
            ORDER BY week_start
        """).fetchall()

        cities = con.execute("""
            SELECT DISTINCT city_clean
            FROM delivered_orders
            ORDER BY city_clean
        """).fetchall()

        groups = con.execute("""
            SELECT DISTINCT experiment_group
            FROM experiment_assignment
            ORDER BY experiment_group
        """).fetchall()

        return {
            "weeks": [str(row[0]) for row in weeks],
            "cities": [row[0] for row in cities],
            "experiment_groups": [row[0] for row in groups]
        }

    finally:
        con.close()


@app.get("/api/repeat-rate")
def get_repeat_rate(
    city: Optional[str] = None,
    hour_band: Optional[str] = None,
    week: Optional[str] = None,
    experiment_group: Optional[str] = None
):
    con = get_connection()

    try:
        where_clause, params = build_filter_conditions(
            city, hour_band, week, experiment_group
        )

        query = f"""
            WITH customer_orders AS (
                SELECT
                    d.customer_id,
                    COUNT(*) AS order_count
                FROM delivered_orders d
                WHERE {where_clause}
                GROUP BY d.customer_id
            )
            SELECT
                COUNT(*) AS total_customers,
                COUNT(
                    CASE WHEN order_count >= 2 THEN 1 END
                ) AS repeat_customers
            FROM customer_orders
        """

        result = con.execute(query, params).fetchone()

        total_customers = result[0] or 0
        repeat_customers = result[1] or 0

        return {
            "total_customers": total_customers,
            "repeat_customers": repeat_customers,
            "repeat_rate": round(
                repeat_customers / total_customers * 100, 2
            ) if total_customers else 0
        }

    finally:
        con.close()


from pydantic import BaseModel


class ChatRequest(BaseModel):
    question: str


@app.post("/api/ai-chat")
def ai_chat(request: ChatRequest):
    if not groq_client:
        raise HTTPException(
            status_code=500,
            detail="Groq API key not configured"
        )

    conn = get_connection()

    try:
        # 1. Overall business performance
        overall = conn.execute("""
            SELECT
                COUNT(*) AS total_orders,
                ROUND(SUM(gmv), 2) AS total_gmv,
                ROUND(AVG(gmv), 2) AS overall_aov,
                COUNT(DISTINCT customer_id) AS customers
            FROM delivered_orders
        """).fetchone()

        # 2. Day vs night performance
        time_performance = conn.execute("""
            SELECT
                CASE
                    WHEN EXTRACT(HOUR FROM created_at_ist
                        AT TIME ZONE 'Asia/Kolkata') < 4
                    THEN 'Night'
                    ELSE 'Day'
                END AS period,
                COUNT(*) AS orders,
                ROUND(AVG(gmv), 2) AS aov,
                ROUND(
                    100.0 * COUNT(*) FILTER (
                        WHERE delivered_minutes <= promised_minutes
                    ) / NULLIF(COUNT(*), 0), 2
                ) AS on_time_percentage
            FROM delivered_orders
            GROUP BY period
        """).fetchall()

        # 3. City-wise performance
        city_performance = conn.execute("""
            SELECT
                city_clean,
                COUNT(*) AS orders,
                ROUND(SUM(gmv), 2) AS gmv,
                ROUND(AVG(gmv), 2) AS aov
            FROM delivered_orders
            GROUP BY city_clean
            ORDER BY gmv DESC
        """).fetchall()

        # 4. Night repeat customers
        repeat_rate = conn.execute("""
            WITH night_customers AS (
                SELECT
                    customer_id,
                    COUNT(*) AS night_orders
                FROM delivered_orders
                WHERE EXTRACT(HOUR FROM created_at_ist
                    AT TIME ZONE 'Asia/Kolkata') < 4
                GROUP BY customer_id
            )
            SELECT
                COUNT(*) AS night_customers,
                COUNT(*) FILTER (
                    WHERE night_orders >= 2
                ) AS repeat_customers,
                ROUND(
                    100.0 * COUNT(*) FILTER (
                        WHERE night_orders >= 2
                    ) / NULLIF(COUNT(*), 0), 2
                ) AS repeat_rate
            FROM night_customers
        """).fetchone()

        # 5. Refund performance
        refund_performance = conn.execute("""
            WITH refunded AS (
                SELECT DISTINCT
                    REPLACE(order_id, '-R', '') AS original_order_id
                FROM refund_orders
            )
            SELECT
                CASE
                    WHEN EXTRACT(HOUR FROM d.created_at_ist
                        AT TIME ZONE 'Asia/Kolkata') < 4
                    THEN 'Night'
                    ELSE 'Day'
                END AS period,
                COUNT(*) AS orders,
                COUNT(*) FILTER (
                    WHERE r.original_order_id IS NOT NULL
                ) AS refunded_orders,
                ROUND(
                    100.0 * COUNT(*) FILTER (
                        WHERE r.original_order_id IS NOT NULL
                    ) / NULLIF(COUNT(*), 0), 2
                ) AS refund_rate
            FROM delivered_orders d
            LEFT JOIN refunded r
                ON d.order_id = r.original_order_id
            GROUP BY period
        """).fetchall()

        # 6. Experiment performance       
        experiment = conn.execute("""
            SELECT
                e.experiment_group,
                COUNT(DISTINCT e.customer_id) AS assigned_users,
                COUNT(d.order_id) AS night_orders,
                ROUND(
                    COUNT(d.order_id) * 1.0 /
                    NULLIF(COUNT(DISTINCT e.customer_id), 0), 4
                ) AS night_orders_per_user,
                ROUND(AVG(d.gmv), 2) AS night_aov
            FROM experiment_assignment e
            LEFT JOIN delivered_orders d
                ON e.customer_id = d.customer_id
                AND EXTRACT(
                    HOUR FROM d.created_at_ist
                    AT TIME ZONE 'Asia/Kolkata'
                ) < 4
            GROUP BY e.experiment_group
            ORDER BY e.experiment_group
        """).fetchall()


        data_context = f"""
VERIFIED ZIPPTO ANALYTICS DATA

OVERALL PERFORMANCE:
{overall}

DAY VS NIGHT:
{time_performance}

CITY PERFORMANCE:
{city_performance}

NIGHT CUSTOMER REPEAT PERFORMANCE:
{repeat_rate}

REFUND PERFORMANCE:
{refund_performance}

FREE DELIVERY EXPERIMENT:
{experiment}

IMPORTANT:
- Night means 00:00 to 03:59 IST.
- Data comes from the cleaned analytics database.
- Contribution margin and fixed store costs are not included.
- Do not invent missing figures.
"""

        print("EXPANDED ZIPPTO DATA CONTEXT:", data_context, flush=True)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        conn.close()

        # 7. Contribution margin and profitability
    try:
        contribution_data = get_contribution_margin()

        data_context += f"""

CONTRIBUTION MARGIN AND NIGHT PROFITABILITY:
{contribution_data}

IMPORTANT:
- Variable margin includes gross margin, delivery fees,
  rider costs and packaging costs.
- Final night contribution deducts fixed night-store costs.
- Use final_margin_per_order for night profitability.
- Do not confuse variable margin with final contribution.
"""

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to retrieve contribution data: {str(e)}"
        )

    try:
        response = groq_client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": f"""
You are Zippto AI, a professional business analytics assistant.

Use ONLY the verified data below.

Rules:
1. Never invent numbers.
2. Explain calculations simply.
3. Compare cities and day/night performance when relevant.
4. Distinguish orders, customers, GMV and AOV.
5. Say clearly when data is unavailable.
6. Do not confuse correlation with causation.
7. Keep answers concise and business-focused.
8. Use ₹ for Indian Rupee values.

VERIFIED DATA:
{data_context}
"""
                },
                {
                    "role": "user",
                    "content": request.question
                }
            ],
            temperature=0.2
        )

        return {
            "answer": response.choices[0].message.content
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/night-demand-forecast")
def night_demand_forecast():
    con = get_connection()

    try:
        weekly_data = con.execute("""
            SELECT
                CAST(
                    DATE_TRUNC(
                        'week',
                        created_at_ist AT TIME ZONE 'Asia/Kolkata'
                    ) AS DATE
                ) AS week_start,

                COUNT(*) AS night_orders

            FROM delivered_orders

            WHERE CAST(
                created_at_ist AT TIME ZONE 'Asia/Kolkata'
                AS DATE
            ) >= DATE '2026-09-28'

            AND EXTRACT(
                HOUR FROM created_at_ist AT TIME ZONE 'Asia/Kolkata'
            ) BETWEEN 0 AND 3

            GROUP BY week_start
            ORDER BY week_start
        """).fetchall()

        if len(weekly_data) < 4:
            raise HTTPException(
                status_code=400,
                detail="At least 4 weeks of data are required."
            )

        weekly_orders = [
            {
                "week_start": str(row[0]),
                "night_orders": int(row[1])
            }
            for row in weekly_data
        ]

        counts = [row["night_orders"] for row in weekly_orders]

        # 1. Four-week moving average forecast
        last_four = counts[-4:]
        moving_average_forecast = sum(last_four) / 4

        # 2. Linear trend forecast
        n = len(counts)
        x_values = list(range(n))
        x_mean = sum(x_values) / n
        y_mean = sum(counts) / n

        numerator = sum(
            (x - x_mean) * (y - y_mean)
            for x, y in zip(x_values, counts)
        )

        denominator = sum(
            (x - x_mean) ** 2 for x in x_values
        )

        slope = numerator / denominator if denominator else 0

        intercept = y_mean - slope * x_mean
        trend_forecast = intercept + slope * n

        return {
            "weekly_orders": weekly_orders,
            "weeks_of_data": n,
            "average_last_four_weeks": round(
                moving_average_forecast
            ),
            "linear_trend_per_week": round(slope, 2),
            "moving_average_forecast": round(
                moving_average_forecast
            ),
            "linear_trend_forecast": round(
                max(0, trend_forecast)
            ),
            "forecast_note": (
                "Directional forecast based on limited historical data. "
                "Actual demand may vary."
            )
        }

    finally:
        con.close()
