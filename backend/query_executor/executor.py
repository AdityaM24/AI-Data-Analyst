"""
Query Executor
==============
Executes validated SQL queries against the MySQL database and returns
results as a pandas DataFrame with pagination support.
"""

from __future__ import annotations

import os
from typing import Optional

import pandas as pd

from backend.database.db_manager import execute_raw_sql
from backend.sql_generator.validator import sql_validator

MAX_ROWS = int(os.getenv("MAX_ROWS", "1000"))


class QueryResult:
    """Encapsulates the result of a query execution."""

    def __init__(
        self,
        df:          pd.DataFrame,
        sql:         str,
        row_count:   int,
        truncated:   bool = False,
        error:       str  = "",
    ):
        self.df        = df
        self.sql       = sql
        self.row_count = row_count
        self.truncated = truncated
        self.error     = error

    @property
    def success(self) -> bool:
        return self.error == ""

    def to_dict(self) -> dict:
        """Serialise result for JSON response."""
        return {
            "records":    self.df.to_dict(orient="records"),
            "columns":    list(self.df.columns),
            "row_count":  self.row_count,
            "truncated":  self.truncated,
            "sql":        self.sql,
        }


class QueryExecutor:
    """
    Safe, paginated query executor.

    Usage::

        executor = QueryExecutor()
        result = executor.run("SELECT region, SUM(revenue) FROM ...")
        df = result.df
    """

    def run(
        self,
        sql:    str,
        offset: int = 0,
        limit:  Optional[int] = None,
    ) -> QueryResult:
        """
        Validate and execute a SQL query.

        Args:
            sql:    SQL query string.
            offset: Row offset for pagination (default 0).
            limit:  Max rows to return; defaults to MAX_ROWS env setting.

        Returns:
            QueryResult with DataFrame and metadata.
        """
        effective_limit = min(limit or MAX_ROWS, MAX_ROWS)

        # Validate first
        validation = sql_validator.validate(sql)
        if not validation:
            return QueryResult(
                df=pd.DataFrame(),
                sql=sql,
                row_count=0,
                error=validation.error,
            )

        try:
            df = execute_raw_sql(sql, max_rows=effective_limit + offset)

            # Apply pagination
            if offset:
                df = df.iloc[offset:]
            df = df.head(effective_limit)

            total = len(df)
            truncated = total >= effective_limit

            return QueryResult(
                df=df,
                sql=sql,
                row_count=total,
                truncated=truncated,
            )

        except Exception as exc:
            return QueryResult(
                df=pd.DataFrame(),
                sql=sql,
                row_count=0,
                error=str(exc),
            )

    def run_for_df(self, sql: str) -> pd.DataFrame:
        """
        Convenience method: run SQL and return DataFrame directly.
        Raises on error (used by the generator retry loop).
        """
        result = self.run(sql)
        if not result.success:
            raise ValueError(result.error)
        return result.df


# Module-level singleton
query_executor = QueryExecutor()
