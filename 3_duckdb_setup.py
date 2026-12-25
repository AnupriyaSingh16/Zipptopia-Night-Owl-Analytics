
import duckdb
from pathlib import Path

# Project directory
BASE_DIR = Path(__file__).resolve().parent

# Create/connect to DuckDB database
DB_PATH = BASE_DIR / "zippto.duckdb"
con = duckdb.connect(str(DB_PATH))

# Load cleaned datasets as SQL views
delivered_path = (BASE_DIR / "cleaned_delivered_orders.csv").as_posix()
refund_path = (BASE_DIR / "cleaned_refund_orders.csv").as_posix()

con.execute(f"""
    CREATE OR REPLACE VIEW delivered_orders AS
    SELECT * FROM read_csv_auto('{delivered_path}', header=true)
""")

con.execute(f"""
    CREATE OR REPLACE VIEW refund_orders AS
    SELECT * FROM read_csv_auto('{refund_path}', header=true)
""")

# Test the connection
print("DuckDB connected successfully!")

print("\nDelivered orders:")
print(con.execute("""
    SELECT COUNT(*) FROM delivered_orders
""").fetchone()[0])

print("\nRefund orders:")
print(con.execute("""
    SELECT COUNT(*) FROM refund_orders
""").fetchone()[0])

print("\nOrders by city:")
print(con.execute("""
    SELECT city_clean, COUNT(*) AS total_orders
    FROM delivered_orders
    GROUP BY city_clean
    ORDER BY total_orders DESC
""").df())
assignment_path = (BASE_DIR / "experiment_assignment.csv").as_posix()

con.execute(f"""
    CREATE OR REPLACE VIEW experiment_assignment AS
    SELECT * FROM read_csv_auto('{assignment_path}', header=true)
""")

print("Experiment assignment loaded!")

con.close()
