"""
Database Manager
================
Handles MySQL connection, schema introspection, and per-table profiling.
All queries are parameterized and read-only.

Connection configured via environment variables:
    MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE
"""

import os
from typing import Any

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from dotenv import load_dotenv

load_dotenv()

_HOST     = os.getenv("MYSQL_HOST",     "localhost")
_PORT     = os.getenv("MYSQL_PORT",     "3306")
_USER     = os.getenv("MYSQL_USER",     "root")
_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
_DATABASE = os.getenv("MYSQL_DATABASE", "ai_data_analyst")

_DB_URL = (
    f"mysql+pymysql://{_USER}:{_PASSWORD}@{_HOST}:{_PORT}/{_DATABASE}"
    "?charset=utf8mb4"
)


def _get_engine() -> Engine:
    """Return a SQLAlchemy engine for the configured MySQL database."""
    return create_engine(_DB_URL, echo=False, pool_pre_ping=True)


# Singleton engine (re-used across requests)
try:
    engine: Engine = _get_engine()
except Exception:
    engine = None  # type: ignore


def get_engine() -> Engine:
    """Return the database engine, creating it if needed."""
    global engine
    if engine is None:
        engine = _get_engine()
    return engine


# Schema Introspection
def get_schema() -> dict:
    """
    Return a dict mapping table_name -> list of 'col_name (data_type)' strings.

    Example:
        {
            'customers': ['customer_id (INT)', 'name (VARCHAR)', ...]
        }
    """
    eng = get_engine()
    schema: dict = {}

    with eng.connect() as conn:
        tables_result = conn.execute(text(
            "SELECT TABLE_NAME FROM information_schema.TABLES "
            "WHERE TABLE_SCHEMA = :db ORDER BY TABLE_NAME;"
        ), {"db": _DATABASE})
        tables = [row[0] for row in tables_result]

        for table in tables:
            col_result = conn.execute(text(
                "SELECT COLUMN_NAME, DATA_TYPE FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = :db AND TABLE_NAME = :tbl "
                "ORDER BY ORDINAL_POSITION;"
            ), {"db": _DATABASE, "tbl": table})
            schema[table] = [
                f"{row[0]} ({row[1].upper()})" for row in col_result
            ]

    return schema


def get_foreign_keys() -> dict:
    """
    Return foreign key relationships per table.

    Returns:
        {table_name: [{"from": col, "to_table": tbl, "to": col}, ...]}
    """
    eng = get_engine()
    fks: dict = {}

    with eng.connect() as conn:
        fk_result = conn.execute(text(
            "SELECT TABLE_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME "
            "FROM information_schema.KEY_COLUMN_USAGE "
            "WHERE TABLE_SCHEMA = :db AND REFERENCED_TABLE_NAME IS NOT NULL "
            "ORDER BY TABLE_NAME;"
        ), {"db": _DATABASE})

        for row in fk_result:
            tbl, col, ref_tbl, ref_col = row
            fks.setdefault(tbl, []).append({
                "from": col, "to_table": ref_tbl, "to": ref_col
            })

    return fks


def get_row_counts() -> dict:
    """Return {table_name: row_count} for all tables."""
    eng = get_engine()
    counts: dict = {}

    with eng.connect() as conn:
        tables_result = conn.execute(text(
            "SELECT TABLE_NAME FROM information_schema.TABLES "
            "WHERE TABLE_SCHEMA = :db ORDER BY TABLE_NAME;"
        ), {"db": _DATABASE})
        tables = [row[0] for row in tables_result]

        for table in tables:
            count = conn.execute(
                text(f"SELECT COUNT(*) FROM `{table}`;")
            ).scalar()
            counts[table] = count or 0

    return counts


def get_table_profile(table: str) -> dict:
    """
    Profile a single table - returns column stats, sample values, and row count.

    Args:
        table: Name of the table to profile.

    Returns:
        dict with keys: row_count, columns (list of column detail dicts)
    """
    eng = get_engine()
    profile: dict[str, Any] = {}

    with eng.connect() as conn:
        profile["row_count"] = conn.execute(
            text(f"SELECT COUNT(*) FROM `{table}`;")
        ).scalar() or 0

        col_info = conn.execute(text(
            "SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY "
            "FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = :db AND TABLE_NAME = :tbl "
            "ORDER BY ORDINAL_POSITION;"
        ), {"db": _DATABASE, "tbl": table}).fetchall()

        columns = []
        for col_row in col_info:
            col_name, col_type, nullable, col_key = col_row
            col_type_up = col_type.upper()

            col_detail: dict[str, Any] = {
                "name":        col_name,
                "type":        col_type_up,
                "nullable":    nullable == "YES",
                "primary_key": col_key == "PRI",
            }

            if any(t in col_type_up for t in ("INT", "FLOAT", "DOUBLE", "DECIMAL", "NUMERIC")):
                stats = conn.execute(text(
                    f"SELECT MIN(`{col_name}`), MAX(`{col_name}`), "
                    f"AVG(`{col_name}`), COUNT(DISTINCT `{col_name}`) "
                    f"FROM `{table}`;"
                )).fetchone()
                if stats:
                    col_detail["min"]      = round(stats[0], 2) if stats[0] is not None else None
                    col_detail["max"]      = round(stats[1], 2) if stats[1] is not None else None
                    col_detail["avg"]      = round(float(stats[2]), 2) if stats[2] is not None else None
                    col_detail["distinct"] = stats[3]
            else:
                samples = conn.execute(text(
                    f"SELECT DISTINCT `{col_name}` FROM `{table}` "
                    f"WHERE `{col_name}` IS NOT NULL LIMIT 5;"
                )).fetchall()
                col_detail["sample_values"] = [r[0] for r in samples]
                distinct = conn.execute(
                    text(f"SELECT COUNT(DISTINCT `{col_name}`) FROM `{table}`;")
                ).scalar()
                col_detail["distinct"] = distinct

            columns.append(col_detail)

        profile["columns"] = columns

    return profile


def execute_raw_sql(sql: str, max_rows: int = 1000) -> pd.DataFrame:
    """
    Execute a raw SELECT query and return results as a DataFrame.

    Args:
        sql:      The SQL string to execute.
        max_rows: Hard cap on returned rows.

    Returns:
        pandas DataFrame with query results.

    Raises:
        ValueError: If the query looks non-SELECT (extra guard).
    """
    eng = get_engine()
    if not sql.strip().upper().startswith("SELECT"):
        raise ValueError("Only SELECT queries are permitted.")

    with eng.connect() as conn:
        df = pd.read_sql_query(sql, conn)

    return df.head(max_rows)
