"""
SQL Validator
=============
Safety-first SQL validation layer.

Checks:
    1. Blocklist - rejects any destructive or DDL keywords.
    2. Syntax    - uses sqlparse for basic structural validation.
    3. Schema    - warns if column/table names look invalid.

All validation is read-only (no DB round-trip needed for safety checks).
"""

from __future__ import annotations

import re
import sqlparse

from backend.database.db_manager import get_schema


# Keywords that must never appear in permitted queries
_BLOCKED_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|TRUNCATE|ALTER|CREATE|REPLACE"
    r"|EXEC|EXECUTE|GRANT|REVOKE|ATTACH|DETACH|PRAGMA\s+\w+\s*=)\b",
    re.IGNORECASE,
)

# Minimum valid SQL must start with SELECT
_SELECT_PATTERN = re.compile(r"^\s*SELECT\b", re.IGNORECASE)


class ValidationResult:
    """Holds the outcome of a validation check."""

    def __init__(self, valid: bool, error: str = "", warnings: "list[str] | None" = None):
        self.valid    = valid
        self.error    = error
        self.warnings = warnings or []

    def __bool__(self):
        return self.valid

    def __repr__(self):
        return f"ValidationResult(valid={self.valid}, error={self.error!r})"


class SQLValidator:
    """
    Validates SQL strings before execution.

    Usage::

        validator = SQLValidator()
        result = validator.validate("SELECT * FROM orders LIMIT 10")
        if not result:
            raise ValueError(result.error)
    """

    def validate(self, sql: str) -> ValidationResult:
        """
        Run all validation checks in order.

        Args:
            sql: SQL string to validate.

        Returns:
            ValidationResult with valid flag, error message, and warnings.
        """
        sql = sql.strip()

        # 1. Must start with SELECT
        if not _SELECT_PATTERN.match(sql):
            return ValidationResult(
                valid=False,
                error="Only SELECT queries are permitted. The query must start with SELECT.",
            )

        # 2. Blocklist check
        blocked_match = _BLOCKED_KEYWORDS.search(sql)
        if blocked_match:
            keyword = blocked_match.group(0)
            return ValidationResult(
                valid=False,
                error=f"Forbidden keyword detected: '{keyword}'. Only read-only SELECT queries are allowed.",
            )

        # 3. Syntax check via sqlparse
        try:
            parsed = sqlparse.parse(sql)
            if not parsed or not parsed[0].tokens:
                return ValidationResult(valid=False, error="Could not parse the SQL query.")
        except Exception as exc:
            return ValidationResult(valid=False, error=f"SQL parse error: {exc}")

        # 4. Soft schema validation (warnings only - not hard failures)
        warnings = self._check_schema(sql)

        return ValidationResult(valid=True, warnings=warnings)

    # Private Helpers
    @staticmethod
    def _check_schema(sql: str) -> list[str]:
        """
        Cross-reference table names in SQL against the known schema.
        Returns a list of advisory warning strings.
        """
        try:
            known_tables = set(get_schema().keys())
        except Exception:
            return []  # If schema unavailable, skip check

        warnings: list[str] = []

        # Extract identifiers that look like table references (after FROM or JOIN)
        table_refs = re.findall(
            r"\b(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)", sql, re.IGNORECASE
        )
        for ref in table_refs:
            if ref.lower() not in {t.lower() for t in known_tables}:
                warnings.append(f"Table '{ref}' not found in schema.")

        return warnings


# Module-level singleton
sql_validator = SQLValidator()
