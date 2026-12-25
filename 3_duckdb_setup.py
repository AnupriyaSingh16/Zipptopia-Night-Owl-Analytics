
import duckdb
from pathlib import Path

# Project directory
BASE_DIR = Path(__file__).resolve().parent

# Database path
DB_PATH = BASE_DIR / "zippto.duckdb"

con = duckdb.connect(str(DB_PATH))

# CSV files
delivered_path = (BASE_DIR / "cleaned_delivered_orders.csv").as_posix()
refund_path = (BASE_DIR / "cleaned_refund_orders.csv").as_posix()
assignment_path = (BASE_DIR / "experiment_assignment.csv").as_posix()

# Drop existing views before creating tables
con.execute("DROP VIEW IF EXISTS delivered_orders")
con.execute("DROP VIEW IF EXISTS refund_orders")
con.execute("DROP VIEW IF EXISTS experiment_assignment")

# Load CSV data into permanent DuckDB tables
con.execute(f"""
    CREATE OR REPLACE TABLE delivered_orders AS
    SELECT * FROM read_csv_auto('{delivered_path}', header=true)
""")

con.execute(f"""
    CREATE OR REPLACE TABLE refund_orders AS
    SELECT * FROM read_csv_auto('{refund_path}', header=true)
""")

con.execute(f"""
    CREATE OR REPLACE TABLE experiment_assignment AS
    SELECT * FROM read_csv_auto('{assignment_path}', header=true)
""")

# Verify tables
print("DuckDB connected successfully!")

for table in ["delivered_orders", "refund_orders", "experiment_assignment"]:
    count = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"{table}: {count} rows")

con.close()
print("All tables stored successfully!")
