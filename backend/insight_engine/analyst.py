"""
Insight Analyst
===============
Uses the Groq API to generate structured analyst-style insights from
query results. Returns findings, trends, business insights, and actions.

Output JSON schema:
    {
        "summary":             str,
        "key_findings":        list[str],
        "trends":              list[str],
        "business_insights":   list[str],
        "recommended_actions": list[str]
    }
"""

from __future__ import annotations

import json
import os
import re

from groq import Groq
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

_API_KEY    = os.getenv("GROQ_API_KEY", "")
_MODEL_NAME = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


def _get_client() -> Groq:
    if not _API_KEY:
        raise RuntimeError("GROQ_API_KEY is not set.")
    return Groq(api_key=_API_KEY)


def _dataframe_summary(df: pd.DataFrame, max_rows: int = 10) -> str:
    """Convert the top rows of a DataFrame to a compact text table."""
    if df.empty:
        return "(empty result)"

    lines = [" | ".join(df.columns.tolist()), "-" * 60]
    for _, row in df.head(max_rows).iterrows():
        lines.append(" | ".join(str(v) for v in row.values))

    total = len(df)
    if total > max_rows:
        lines.append(f"... ({total - max_rows} more rows)")

    return "\n".join(lines)


_ANALYST_SYSTEM = """\
You are a senior data analyst presenting findings to a business audience.
Always respond with a valid JSON object only - no markdown, no code fences, no extra text.
"""

_ANALYST_USER_TEMPLATE = """\
The user asked: "{question}"

The SQL query returned the following data:
{data_table}

The chart type chosen: {chart_type}

Respond ONLY with a valid JSON object in exactly this format:
{{
  "summary": "One-sentence executive summary of the key takeaway.",
  "key_findings": [
    "Finding 1 with specific numbers from the data.",
    "Finding 2 ...",
    "Finding 3 ..."
  ],
  "trends": [
    "Trend or pattern observed in the data.",
    "..."
  ],
  "business_insights": [
    "Business implication 1.",
    "Business implication 2."
  ],
  "recommended_actions": [
    "Action 1 based on the data.",
    "Action 2 ..."
  ]
}}

Rules:
- Include SPECIFIC numbers/percentages from the actual data.
- Use plain business English, avoid technical jargon.
- Keep each bullet to one sentence.
- If data is limited, focus on what IS available.
"""


class InsightAnalyst:
    """
    Generates structured analyst insights from a query result using Groq.

    Usage::

        analyst = InsightAnalyst()
        insights = analyst.analyse(df, question="Top regions by revenue", chart_type="bar")
    """

    def __init__(self):
        self._client = _get_client()

    def analyse(
        self,
        df:         pd.DataFrame,
        question:   str,
        chart_type: str = "bar",
    ) -> dict:
        """
        Generate structured insights from query results.

        Returns:
            dict with keys: summary, key_findings, trends,
                            business_insights, recommended_actions.
        """
        if df.empty:
            return self._empty_insights(question)

        data_table = _dataframe_summary(df)
        user_msg   = _ANALYST_USER_TEMPLATE.format(
            question=question,
            data_table=data_table,
            chart_type=chart_type,
        )

        try:
            completion = self._client.chat.completions.create(
                model=_MODEL_NAME,
                messages=[
                    {"role": "system", "content": _ANALYST_SYSTEM},
                    {"role": "user",   "content": user_msg},
                ],
                temperature=0.3,
                max_tokens=1024,
            )
            raw = completion.choices[0].message.content.strip()
            return self._parse_insights(raw)
        except Exception as exc:
            return self._error_insights(str(exc))

    # Private helpers
    @staticmethod
    def _parse_insights(raw: str) -> dict:
        raw = re.sub(r"```json\s*", "", raw, flags=re.IGNORECASE)
        raw = re.sub(r"```\s*", "", raw)

        match = re.search(r"\{[\s\S]+\}", raw)
        if not match:
            return InsightAnalyst._error_insights("Could not parse JSON from model response.")

        try:
            data = json.loads(match.group(0))
            return {
                "summary":             data.get("summary", ""),
                "key_findings":        data.get("key_findings", []),
                "trends":              data.get("trends", []),
                "business_insights":   data.get("business_insights", []),
                "recommended_actions": data.get("recommended_actions", []),
            }
        except json.JSONDecodeError as e:
            return InsightAnalyst._error_insights(f"JSON decode error: {e}")

    @staticmethod
    def _empty_insights(question: str) -> dict:
        return {
            "summary":             "The query returned no results.",
            "key_findings":        ["No data was found for this query."],
            "trends":              [],
            "business_insights":   ["Consider relaxing the filter criteria or checking if data exists for this period."],
            "recommended_actions": ["Verify the data exists in the database for the selected time range."],
        }

    @staticmethod
    def _error_insights(error: str) -> dict:
        return {
            "summary":             "Insight generation encountered an issue.",
            "key_findings":        [],
            "trends":              [],
            "business_insights":   [],
            "recommended_actions": [],
            "_error":              error,
        }


# Module-level singleton
insight_analyst = InsightAnalyst()
