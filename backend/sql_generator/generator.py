"""
SQL Generator
=============
Converts natural language questions into validated MySQL SQL using the
Groq API (llama-3.3-70b-versatile) with chain-of-thought prompting.

Features:
    - Rich schema context injection
    - Conversation history for follow-up questions
    - Automatic self-correction loop (up to 3 retries on execution error)
    - Strict SELECT-only enforcement
"""

from __future__ import annotations

import os
import re
import time

from groq import Groq
from dotenv import load_dotenv

from backend.services.schema_intelligence import build_schema_context
from backend.services.query_memory import conversation_memory

load_dotenv()

# Configure Groq
_API_KEY    = os.getenv("GROQ_API_KEY", "")
_MODEL_NAME = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

MAX_RETRIES = 3

import sqlparse


def _get_client() -> Groq:
    """Return an authenticated Groq client."""
    if not _API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY is not set. "
            "Get a free key at https://console.groq.com and add it to .env"
        )
    return Groq(api_key=_API_KEY)


# Prompt Construction
_SYSTEM_PROMPT = """\
You are an expert MySQL data analyst. Your job is to convert a user's natural
language question into a single, correct, optimized MySQL SELECT query.

CRITICAL RULES:
1. Output ONLY the raw SQL query - no markdown, no explanation, no code fences.
2. Use only SELECT statements. Never use INSERT, UPDATE, DELETE, DROP, ALTER, or TRUNCATE.
3. Only reference table and column names that exist in the schema below.
4. Always use proper JOIN syntax (not subqueries) when combining tables.
5. Alias all aggregations, e.g.: SUM(revenue) AS total_revenue
6. Use DATE_FORMAT(orders.order_date, '%Y-%m') for monthly grouping.
7. Default LIMIT is 20 rows unless the user asks for more or fewer.
8. For "top N" queries always ORDER BY the metric DESC LIMIT N.
9. For trend queries (over time), ORDER BY the date column ASC.
10. Filter to status = 'Completed' for revenue queries unless specified otherwise.
11. Use backticks for table and column names if they might conflict with MySQL keywords.
"""


def _build_messages(question: str, error_feedback: str = "") -> list[dict]:
    """
    Build the Groq messages list (system + user) with schema and history context.
    """
    schema_context  = build_schema_context()
    history_context = conversation_memory.build_context()

    user_content_parts = [schema_context]

    if history_context:
        user_content_parts.append(history_context)

    user_content_parts.append(f"\nUSER QUESTION: {question}")

    if error_feedback:
        user_content_parts += [
            f"\n\nPREVIOUS ATTEMPT FAILED with error:\n{error_feedback}",
            "\nFix the SQL query to avoid this error and try again.",
        ]

    user_content_parts.append("\n\nRespond with ONLY the SQL query. Start with SELECT.")

    return [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user",   "content": "\n".join(user_content_parts)},
    ]


# SQL Cleaning
def _clean_sql(raw: str) -> str:
    """
    Strip markdown fences and extract the raw SQL from LLM output.

    Args:
        raw: Raw text returned by the LLM.

    Returns:
        Cleaned SQL string.
    """
    # Remove ```sql ... ``` fences
    raw = re.sub(r"```sql\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"```\s*", "", raw)

    stripped = raw.strip()
    if not stripped.upper().startswith("SELECT"):
        stripped = "SELECT " + stripped

    # Remove trailing commentary after the semicolon
    match = re.search(r"(SELECT[\s\S]+?;)", stripped, re.IGNORECASE)
    if match:
        return match.group(1).strip()

    return stripped.rstrip(";") + ";"


# Main Generator
class SQLGenerator:
    """
    Generates SQL from natural language with auto-correction using Groq.

    Usage::

        gen = SQLGenerator()
        sql, reasoning = gen.generate("Top 5 products by revenue")
    """

    def __init__(self):
        self._client = _get_client()

    def generate(
        self,
        question:       str,
        error_feedback: str = "",
        attempt:        int = 1,
    ) -> tuple[str, str]:
        """
        Generate SQL for *question*.

        Returns:
            (sql_string, reasoning_note)

        Raises:
            RuntimeError: If the model returns an empty response.
        """
        messages = _build_messages(question, error_feedback)

        try:
            completion = self._client.chat.completions.create(
                model=_MODEL_NAME,
                messages=messages,
                temperature=0.1,    # low temp = more deterministic SQL
                max_tokens=1024,
            )
            raw_text = completion.choices[0].message.content.strip()
        except Exception as exc:
            raise RuntimeError(f"Groq API error: {exc}") from exc

        if not raw_text:
            raise RuntimeError("Groq returned an empty response.")

        sql = _clean_sql(raw_text)

        reasoning = (
            f"Generated on attempt {attempt}/{MAX_RETRIES} "
            f"using {_MODEL_NAME}."
        )
        if error_feedback:
            reasoning += " Auto-corrected from previous error."

        return sql, reasoning

    def generate_with_retry(
        self,
        question:    str,
        executor_fn,
    ) -> tuple[str, str, object]:
        """
        Generate SQL and auto-retry with error feedback if execution fails.

        Returns:
            (final_sql, reasoning, dataframe)

        Raises:
            RuntimeError: If all retry attempts are exhausted.
        """
        error_feedback = ""

        for attempt in range(1, MAX_RETRIES + 1):
            sql, reasoning = self.generate(question, error_feedback, attempt)

            try:
                df = executor_fn(sql)
                return sql, reasoning, df
            except Exception as exc:
                error_feedback = str(exc)
                if attempt == MAX_RETRIES:
                    raise RuntimeError(
                        f"Failed to generate valid SQL after {MAX_RETRIES} attempts. "
                        f"Last error: {error_feedback}"
                    )
                time.sleep(0.5)

        raise RuntimeError("Unexpected exit from retry loop.")


# Module-level singleton
sql_generator = SQLGenerator()
