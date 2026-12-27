import duckdb
import pandas as pd
import numpy as np
import statsmodels.api as sm
import statsmodels.formula.api as smf

conn = duckdb.connect("zippto.duckdb", read_only=True)

df = conn.execute("""
    SELECT
        a.customer_id,
        a.experiment_group,
        COUNT(d.order_id) AS night_orders
    FROM experiment_assignment a
    LEFT JOIN delivered_orders d
        ON a.customer_id = d.customer_id
        AND EXTRACT(HOUR FROM d.created_at_ist) BETWEEN 0 AND 3
        AND CAST(d.created_at_ist AS DATE)
            BETWEEN DATE '2026-09-28' AND DATE '2026-11-22'
    GROUP BY 1, 2
""").fetchdf()

conn.close()

df["treatment"] = (
    df["experiment_group"] == "free_delivery"
).astype(int)

# Negative Binomial regression
model = smf.glm(
    formula="night_orders ~ treatment",
    data=df,
    family=sm.families.NegativeBinomial(alpha=1.0)
).fit(cov_type="HC3")

coef = model.params["treatment"]
p_value = model.pvalues["treatment"]
ci = model.conf_int().loc["treatment"]

rate_ratio = np.exp(coef)
lift = (rate_ratio - 1) * 100

lower_rr = np.exp(ci.iloc[0])
upper_rr = np.exp(ci.iloc[1])

print("\n--- NEGATIVE BINOMIAL RESULTS ---")
print("Treatment coefficient:", round(coef, 5))
print("Rate ratio:", round(rate_ratio, 5))
print("Relative lift:", round(lift, 2), "%")
print("95% CI for rate ratio:", round(lower_rr, 5), "-", round(upper_rr, 5))
print("95% CI for lift:", round((lower_rr - 1) * 100, 2), "% to", round((upper_rr - 1) * 100, 2), "%")
print("P-value:", p_value)
print("Observations:", int(model.nobs))