"""
Schema Intelligence Service
============================
Builds a rich, structured schema context string for passing to the LLM.
Includes table relationships, column types, row counts, and sample values
so the model can generate accurate multi-table SQL.
"""

from __future__ import annotations

from backend.database.db_manager import (
    get_schema,
    get_foreign_keys,
    get_row_counts,
    get_table_profile,
)


def build_schema_context() -> str:
    """
    Construct a human-readable schema description for the LLM prompt.

    Returns:
        A formatted multi-line string describing all tables, their columns,
        relationships, and basic statistics.
    """
    schema   = get_schema()        # {table: ["col (TYPE)", ...]}
    fks      = get_foreign_keys()  # {table: [{from, to_table, to}]}
    counts   = get_row_counts()    # {table: int}

    lines = ["=== DATABASE SCHEMA ===\n"]

    for table, columns in schema.items():
        row_count = counts.get(table, 0)
        lines.append(f"TABLE: {table}  ({row_count:,} rows)")
        lines.append("COLUMNS:")

        for col_str in columns:
            lines.append(f"  - {col_str}")

        # Foreign key relationships for this table
        if table in fks:
            lines.append("RELATIONSHIPS:")
            for fk in fks[table]:
                lines.append(
                    f"  - {table}.{fk['from']} -> {fk['to_table']}.{fk['to']}"
                )

        lines.append("")  # blank line between tables

    # Explicit JOIN guidance
    lines.append("=== JOIN GUIDE ===")
    lines.append("To connect tables use these JOINs:")
    lines.append("  orders      JOIN customers  ON orders.customer_id = customers.customer_id")
    lines.append("  order_items JOIN orders     ON order_items.order_id = orders.order_id")
    lines.append("  order_items JOIN products   ON order_items.product_id = products.product_id")
    lines.append("")
    lines.append("=== KEY COLUMNS FOR ANALYSIS ===")
    lines.append("  Revenue / sales : order_items.revenue")
    lines.append("  Time dimension  : orders.order_date  (format: YYYY-MM-DD)")
    lines.append("  Geography       : orders.region  OR  customers.region")
    lines.append("  Product name    : products.name")
    lines.append("  Category        : products.category")
    lines.append("  Customer name   : customers.name")
    lines.append("  Order status    : orders.status  ('Completed', 'Returned', 'Pending')")
    lines.append("")
    lines.append("=== IMPORTANT QUERY RULES ===")
    lines.append("  1. Use strftime('%Y-%m', orders.order_date) for monthly grouping.")
    lines.append("  2. Use strftime('%Y', orders.order_date) for yearly grouping.")
    lines.append("  3. Filter completed orders with: WHERE orders.status = 'Completed'")
    lines.append("  4. Always alias aggregations, e.g. SUM(revenue) AS total_revenue.")
    lines.append("  5. Use LIMIT to cap large results (default: 50).")

    return "\n".join(lines)


def get_schema_summary() -> dict:
    """
    Return a structured dict of schema info for the frontend schema explorer.

    Returns:
        {
          table_name: {
            "row_count": int,
            "columns": [...],
            "relationships": [...]
          }
        }
    """
    schema  = get_schema()
    fks     = get_foreign_keys()
    counts  = get_row_counts()

    result = {}
    for table, columns in schema.items():
        result[table] = {
            "row_count":     counts.get(table, 0),
            "columns":       columns,
            "relationships": fks.get(table, []),
        }
    return result


def get_full_profile() -> dict:
    """
    Return detailed per-table profiling (column stats, sample values).
    Used by the data profiling panel in the UI.
    """
    schema = get_schema()
    profiles = {}
    for table in schema:
        profiles[table] = get_table_profile(table)
    return profiles
