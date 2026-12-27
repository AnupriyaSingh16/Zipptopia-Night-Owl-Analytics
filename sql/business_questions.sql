-- Q1 Total delivered orders after data cleaning
-- Purpose: Count all valid delivered orders across the 16-week dataset.

SELECT
    COUNT(*) AS total_delivered_orders
FROM delivered_orders
WHERE
    status = 'DELIVERED'
    AND is_test = FALSE;

-- Q2 Net GMV by city since launch
-- Refund GMV is already negative, so add it to delivered GMV

WITH delivered AS (
    SELECT
        city_clean AS city,
        SUM(gmv) AS delivered_gmv
    FROM delivered_orders
    WHERE CAST(
        created_at_ist AT TIME ZONE 'Asia/Kolkata'
        AS DATE
    ) >= DATE '2026-09-28'
    GROUP BY city_clean
),

refunds AS (
    SELECT
        city_clean AS city,
        SUM(gmv) AS refund_gmv
    FROM refund_orders
    WHERE CAST(
        created_at_ist AT TIME ZONE 'Asia/Kolkata'
        AS DATE
    ) >= DATE '2026-09-28'
    GROUP BY city_clean
)

SELECT
    d.city,
    d.delivered_gmv,
    COALESCE(r.refund_gmv, 0) AS refund_gmv,
    d.delivered_gmv + COALESCE(r.refund_gmv, 0) AS net_gmv
FROM delivered d
LEFT JOIN refunds r
    ON d.city = r.city
ORDER BY net_gmv DESC;

-- Q3. Night order share since launch

WITH orders AS (
    SELECT
        EXTRACT(
            HOUR FROM created_at_ist AT TIME ZONE 'Asia/Kolkata'
        ) AS order_hour
    FROM delivered_orders
    WHERE CAST(
        created_at_ist AT TIME ZONE 'Asia/Kolkata'
        AS DATE
    ) >= DATE '2026-09-28'
)

SELECT
    COUNT(*) AS total_orders,
    COUNT(*) FILTER (
        WHERE order_hour < 4
    ) AS night_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE order_hour < 4
        ) / COUNT(*), 2
    ) AS night_order_share_pct
FROM orders;

-- Q4. Average Order Value: Day vs Night since launch

WITH orders AS (
    SELECT
        gmv,
        CASE
            WHEN EXTRACT(
                HOUR FROM created_at_ist AT TIME ZONE 'Asia/Kolkata'
            ) < 4
            THEN 'Night'
            ELSE 'Day'
        END AS time_category
    FROM delivered_orders
    WHERE CAST(
        created_at_ist AT TIME ZONE 'Asia/Kolkata'
        AS DATE
    ) >= DATE '2026-09-28'
)

SELECT
    time_category,
    COUNT(*) AS total_orders,
    ROUND(SUM(gmv), 2) AS total_gmv,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM orders
GROUP BY time_category
ORDER BY time_category;

-- Q5. On-time delivery percentage: Day vs Night since launch

WITH orders AS (
    SELECT
        CASE
            WHEN EXTRACT(
                HOUR FROM created_at_ist AT TIME ZONE 'Asia/Kolkata'
            ) < 4
            THEN 'Night'
            ELSE 'Day'
        END AS time_category,
        promised_minutes,
        delivered_minutes
    FROM delivered_orders
    WHERE CAST(
        created_at_ist AT TIME ZONE 'Asia/Kolkata'
        AS DATE
    ) >= DATE '2026-09-28'
)

SELECT
    time_category,
    COUNT(*) AS total_orders,
    COUNT(*) FILTER (
        WHERE delivered_minutes <= promised_minutes
    ) AS on_time_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE delivered_minutes <= promised_minutes
        ) / COUNT(*), 2
    ) AS on_time_percentage
FROM orders
GROUP BY time_category
ORDER BY time_category;

-- Q6. Contribution margin per order: Day vs Night
-- Includes gross margin, delivery fee, rider cost,
-- packaging cost and allocated fixed night store cost.

WITH orders AS (
    SELECT
        order_id,
        city_clean,
        gmv,
        discount,
        delivery_fee,

        EXTRACT(
            HOUR FROM created_at_ist AT TIME ZONE 'Asia/Kolkata'
        ) AS order_hour

    FROM delivered_orders

    WHERE CAST(
        created_at_ist AT TIME ZONE 'Asia/Kolkata'
        AS DATE
    ) >= DATE '2026-09-28'
),

order_costs AS (
    SELECT
        *,
        CASE
            WHEN order_hour BETWEEN 0 AND 3 THEN 58
            WHEN order_hour BETWEEN 4 AND 5 THEN 42
            WHEN order_hour BETWEEN 6 AND 21 THEN 34
            WHEN order_hour BETWEEN 22 AND 23 THEN 42
        END AS rider_cost,

        CASE
            WHEN order_hour < 4 THEN 'Night'
            ELSE 'Day'
        END AS time_category

    FROM orders
),

contribution AS (
    SELECT
        *,
        (gmv - discount) * 0.22
        + delivery_fee
        - rider_cost
        - 7 AS variable_contribution

    FROM order_costs
)

SELECT
    time_category,
    COUNT(*) AS total_orders,

    ROUND(SUM(variable_contribution), 2)
        AS total_variable_contribution,

    ROUND(AVG(variable_contribution), 2)
        AS variable_contribution_per_order,

    CASE
        WHEN time_category = 'Night'
        THEN 16 * 56 * 2300
        ELSE 0
    END AS allocated_fixed_store_cost,

    ROUND(
        (
            SUM(variable_contribution)
            - CASE
                WHEN time_category = 'Night'
                THEN 16 * 56 * 2300
                ELSE 0
              END
        ) / COUNT(*),
        2
    ) AS final_contribution_per_order

FROM contribution
GROUP BY time_category
ORDER BY time_category;

-- Q7. City with the most negative night contribution per order

WITH night_orders AS (
    SELECT
        city_clean AS city,
        gmv,
        discount,
        delivery_fee
    FROM delivered_orders
    WHERE EXTRACT(
        HOUR FROM created_at_ist AT TIME ZONE 'Asia/Kolkata'
    ) < 4
    AND CAST(
        created_at_ist AT TIME ZONE 'Asia/Kolkata'
        AS DATE
    ) >= DATE '2026-09-28'
),

city_contribution AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(
            (gmv - discount) * 0.22
            + delivery_fee - 58 - 7
        ) AS variable_contribution
    FROM night_orders
    GROUP BY city
)

SELECT
    city,
    night_orders,
    ROUND(variable_contribution, 2) AS variable_contribution,
    4 * 56 * 2300 AS fixed_store_cost,
    ROUND(
        variable_contribution - (4 * 56 * 2300), 2
    ) AS final_contribution,
    ROUND(
        (variable_contribution - (4 * 56 * 2300))
        / night_orders, 2
    ) AS contribution_per_order
FROM city_contribution
ORDER BY contribution_per_order ASC;

-- Q8. Night repeat customer rate since launch

WITH night_customers AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM delivered_orders
    WHERE EXTRACT(
        HOUR FROM created_at_ist AT TIME ZONE 'Asia/Kolkata'
    ) < 4
    AND CAST(
        created_at_ist AT TIME ZONE 'Asia/Kolkata'
        AS DATE
    ) >= DATE '2026-09-28'
    GROUP BY customer_id
)

SELECT
    COUNT(*) AS unique_night_customers,
    COUNT(*) FILTER (
        WHERE night_orders >= 2
    ) AS repeat_night_customers,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE night_orders >= 2
        ) / COUNT(*), 2
    ) AS night_repeat_rate_pct
FROM night_customers;

-- Q9: Refund rate by day and night (since launch)
WITH orders AS (
    SELECT
        order_id,
        CASE
            WHEN EXTRACT(HOUR FROM created_at_ist AT TIME ZONE 'Asia/Kolkata') < 4
            THEN 'Night'
            ELSE 'Day'
        END AS time_category
    FROM delivered_orders
    WHERE CAST(created_at_ist AT TIME ZONE 'Asia/Kolkata' AS DATE)
          >= DATE '2026-09-28'
),
refunded AS (
    SELECT DISTINCT REPLACE(order_id, '-R', '') AS order_id
    FROM refund_orders
    WHERE status = 'REFUNDED'
      AND CAST(
          created_at_ist AT TIME ZONE 'Asia/Kolkata'
          AS DATE
      ) >= DATE '2026-09-28'
)
SELECT
    o.time_category,
    COUNT(*) AS delivered_orders,
    COUNT(*) FILTER (WHERE r.order_id IS NOT NULL) AS refunded_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE r.order_id IS NOT NULL)
        / COUNT(*), 2
    ) AS refund_rate_pct
FROM orders o
LEFT JOIN refunded r ON o.order_id = r.order_id
GROUP BY o.time_category
ORDER BY o.time_category;

-- Q10: Duplicate order rows removed during cleaning
-- Verified directly from raw orders.csv using pandas.
-- Raw rows: 340249
-- Duplicate order ID occurrences: 3702
-- Exact duplicate rows: 1133 (subset of duplicate IDs)
-- Cleaned duplicate order IDs: 0
-- Cleaned exact duplicate rows: 0

-- Q11: Raw rows with UTC timestamps
-- Verified from orders.csv using pandas.
-- Total raw rows: 340249
-- UTC-marked rows: 102224
-- UTC percentage: 30.04%

-- Q12: Night orders per assigned user by experiment group
WITH night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM delivered_orders
    WHERE status = 'DELIVERED'
      AND is_test = FALSE
      AND CAST(
          created_at_ist AT TIME ZONE 'Asia/Kolkata'
          AS DATE
      ) >= DATE '2026-09-28'
      AND EXTRACT(
          HOUR FROM created_at_ist AT TIME ZONE 'Asia/Kolkata'
      ) < 4
    GROUP BY customer_id
)

SELECT
    a.experiment_group,
    COUNT(*) AS assigned_users,
    SUM(COALESCE(n.night_orders, 0)) AS total_night_orders,
    ROUND(
        SUM(COALESCE(n.night_orders, 0)) * 1.0 / COUNT(*),
        4
    ) AS orders_per_user
FROM experiment_assignment a
LEFT JOIN night_orders n
    ON a.customer_id = n.customer_id
GROUP BY a.experiment_group
ORDER BY a.experiment_group;


-- M2: Contribution margin by city and hour band
-- Fixed night store costs allocated to each city's night orders.

WITH base_orders AS (
    SELECT
        order_id,
        store_id,
        city_clean AS city,
        gmv,
        discount,
        delivery_fee,
        EXTRACT(
            HOUR FROM created_at_ist AT TIME ZONE 'Asia/Kolkata'
        ) AS order_hour
    FROM delivered_orders
    WHERE CAST(
        created_at_ist AT TIME ZONE 'Asia/Kolkata'
        AS DATE
    ) >= DATE '2026-09-28'
      AND status = 'DELIVERED'
      AND is_test = FALSE
),

order_costs AS (
    SELECT *,
        CASE
            WHEN order_hour BETWEEN 0 AND 3 THEN 'Night (00-03)'
            WHEN order_hour BETWEEN 4 AND 5 THEN 'Early Morning (04-05)'
            WHEN order_hour BETWEEN 6 AND 21 THEN 'Day (06-21)'
            ELSE 'Late Evening (22-23)'
        END AS hour_band,

        CASE
            WHEN order_hour BETWEEN 0 AND 3 THEN 58
            WHEN order_hour BETWEEN 4 AND 5 THEN 42
            WHEN order_hour BETWEEN 6 AND 21 THEN 34
            WHEN order_hour BETWEEN 22 AND 23 THEN 42
        END AS rider_cost

    FROM base_orders
),

city_night_orders AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        4 * 56 * 2300 AS city_fixed_night_cost
    FROM order_costs
    WHERE order_hour BETWEEN 0 AND 3
    GROUP BY city
),

contribution AS (
    SELECT
        o.*,
        (o.gmv - o.discount) AS net_revenue,
        (o.gmv - o.discount) * 0.22 AS gross_margin,
        7 AS packaging_cost,
        CASE
            WHEN o.order_hour BETWEEN 0 AND 3
            THEN c.city_fixed_night_cost * 1.0 / c.night_orders
            ELSE 0
        END AS fixed_store_cost_per_order
    FROM order_costs o
    LEFT JOIN city_night_orders c
        ON o.city = c.city
)

SELECT
    city,
    hour_band,
    COUNT(*) AS total_orders,
    ROUND(SUM(gmv), 2) AS total_gmv,
    ROUND(SUM(discount), 2) AS total_discounts,
    ROUND(SUM(net_revenue), 2) AS net_revenue,
    ROUND(SUM(delivery_fee), 2) AS delivery_fees,
    ROUND(SUM(gross_margin + delivery_fee), 2)
        AS gross_margin_and_delivery_fee,
    ROUND(SUM(rider_cost), 2) AS total_rider_cost,
    ROUND(SUM(packaging_cost), 2) AS total_packaging_cost,
    ROUND(SUM(fixed_store_cost_per_order), 2)
        AS allocated_fixed_store_cost,

    ROUND(
        SUM(
            gross_margin + delivery_fee
            - rider_cost
            - packaging_cost
            - fixed_store_cost_per_order
        ), 2
    ) AS total_contribution,

    ROUND(
        AVG(
            gross_margin + delivery_fee
            - rider_cost
            - packaging_cost
            - fixed_store_cost_per_order
        ), 2
    ) AS contribution_per_order

FROM contribution
GROUP BY city, hour_band
ORDER BY city, hour_band;
