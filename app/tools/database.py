"""Database query tool for accessing business data."""

from agents import function_tool
from typing import Annotated, List, Dict, Any
import aiosqlite
from app.config import get_settings


@function_tool
async def query_sales_data(
    query_type: Annotated[str, "Type of query: 'revenue', 'top_products', 'customer_stats'"],
    time_period: Annotated[str, "Time period: 'today', 'week', 'month', 'year'"] = "month"
) -> List[Dict[str, Any]]:
    """
    Query sales and business data from the database.

    This tool provides access to sales, product, and customer metrics.

    Args:
        query_type: The type of data to query
        time_period: The time period for the data

    Returns:
        List of dictionaries containing the query results
    """
    settings = get_settings()
    db_path = settings.database_url.replace("sqlite+aiosqlite:///", "")

    try:
        async with aiosqlite.connect(db_path) as db:
            db.row_factory = aiosqlite.Row

            if query_type == "revenue":
                query = "SELECT date, total_revenue FROM sales WHERE period = ? ORDER BY date DESC LIMIT 10"
                cursor = await db.execute(query, (time_period,))

            elif query_type == "top_products":
                query = "SELECT product_name, units_sold, revenue FROM products ORDER BY revenue DESC LIMIT 5"
                cursor = await db.execute(query)

            elif query_type == "customer_stats":
                query = "SELECT metric, value FROM customer_metrics WHERE period = ?"
                cursor = await db.execute(query, (time_period,))

            else:
                return [{"error": f"Invalid query type: {query_type}"}]

            rows = await cursor.fetchall()

            # Convert rows to dictionaries
            results = [dict(row) for row in rows]

            return results if results else [{"message": "No data found for the specified query"}]

    except Exception as e:
        return [{"error": f"Database error: {str(e)}"}]
