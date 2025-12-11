"""Initialize SQLite database with sample data."""

import sqlite3
import random
from datetime import datetime, timedelta
import os


def setup_database():
    """Create and populate sample database with sales, products, and customer metrics."""

    # Ensure data directory exists
    data_dir = "data"
    os.makedirs(data_dir, exist_ok=True)

    db_path = os.path.join(data_dir, "sample_data.db")

    # Remove existing database if it exists
    if os.path.exists(db_path):
        os.remove(db_path)
        print(f"Removed existing database at {db_path}")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create sales table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            total_revenue REAL NOT NULL,
            period TEXT NOT NULL
        )
    """)

    # Create products table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            units_sold INTEGER NOT NULL,
            revenue REAL NOT NULL
        )
    """)

    # Create customer metrics table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customer_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            period TEXT NOT NULL
        )
    """)

    print("Created database tables")

    # Populate sales data (last 30 days)
    print("Populating sales data...")
    for i in range(30):
        date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        revenue = round(random.uniform(10000, 50000), 2)
        cursor.execute(
            "INSERT INTO sales (date, total_revenue, period) VALUES (?, ?, ?)",
            (date, revenue, "month")
        )

    # Populate products data
    print("Populating products data...")
    products = [
        ("Product A - Premium Widget", 450, 22500.00),
        ("Product B - Standard Widget", 380, 19000.00),
        ("Product C - Basic Widget", 290, 14500.00),
        ("Product D - Deluxe Gadget", 220, 11000.00),
        ("Product E - Budget Gadget", 180, 9000.00)
    ]
    for name, units, revenue in products:
        cursor.execute(
            "INSERT INTO products (product_name, units_sold, revenue) VALUES (?, ?, ?)",
            (name, units, revenue)
        )

    # Populate customer metrics
    print("Populating customer metrics...")
    metrics = [
        ("total_customers", 1250, "month"),
        ("new_customers", 87, "month"),
        ("retention_rate", 94.5, "month"),
        ("avg_order_value", 145.50, "month"),
        ("customer_lifetime_value", 2340.75, "month"),
        ("churn_rate", 5.5, "month")
    ]
    for metric, value, period in metrics:
        cursor.execute(
            "INSERT INTO customer_metrics (metric, value, period) VALUES (?, ?, ?)",
            (metric, value, period)
        )

    conn.commit()
    conn.close()

    print(f"\n✓ Database created and populated successfully at {db_path}")
    print(f"  - Sales records: 30 entries")
    print(f"  - Products: 5 entries")
    print(f"  - Customer metrics: 6 entries")


if __name__ == "__main__":
    setup_database()
