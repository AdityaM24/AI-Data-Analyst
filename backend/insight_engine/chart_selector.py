"""
Chart Selector
==============
Automatically determines the best chart type for a given DataFrame.

Chart selection rules (priority order):
    1. Date/time column + >=1 numeric column -> Line chart
    2. Exactly 2 columns (categorical + numeric) -> Bar chart
    3. Single numeric column -> Histogram
    4. 2 numeric columns -> Scatter plot
    5. >=2 columns with first categorical & rest numeric -> Bar chart
    6. Default fallback -> Table (no chart)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pandas as pd


@dataclass
class ChartConfig:
    """Specification for the visualizer."""
    chart_type:  str             # "line" | "bar" | "histogram" | "scatter" | "none"
    x_col:       Optional[str]
    y_col:       Optional[str]
    color_col:   Optional[str]   # column to use for series grouping
    title:       str
    x_label:     str
    y_label:     str
    description: str             # human-readable explanation of the choice


_DATE_KEYWORDS = ("date", "month", "year", "week", "day", "time", "period", "quarter")


def _looks_like_date(col: str) -> bool:
    """Return True if the column name suggests a temporal dimension."""
    return any(kw in col.lower() for kw in _DATE_KEYWORDS)


def _numeric_cols(df: pd.DataFrame) -> list[str]:
    return df.select_dtypes(include=["number"]).columns.tolist()


def _categorical_cols(df: pd.DataFrame) -> list[str]:
    return df.select_dtypes(exclude=["number"]).columns.tolist()


class ChartSelector:
    """
    Select the best chart type for a query result DataFrame.

    Usage::

        selector = ChartSelector()
        config = selector.select(df, question="Revenue trend over months")
    """

    def select(self, df: pd.DataFrame, question: str = "") -> ChartConfig:
        """
        Analyse *df* and return a ChartConfig.

        Args:
            df:       Query result DataFrame.
            question: Original user question (for additional hinting).

        Returns:
            ChartConfig describing the recommended chart.
        """
        if df.empty or len(df.columns) < 1:
            return self._no_chart("Empty result set.")

        num_cols = _numeric_cols(df)
        cat_cols = _categorical_cols(df)
        all_cols = list(df.columns)
        n_cols   = len(all_cols)

        # Rule 1: Date column + numeric -> Line chart
        date_cols = [c for c in all_cols if _looks_like_date(c)]
        if date_cols and num_cols:
            x = date_cols[0]
            y = num_cols[0]
            return ChartConfig(
                chart_type="line",
                x_col=x,
                y_col=y,
                color_col=None,
                title=f"{y.replace('_', ' ').title()} over Time",
                x_label=x.replace("_", " ").title(),
                y_label=y.replace("_", " ").title(),
                description=f"Line chart: trends of '{y}' over '{x}'.",
            )

        # Rule 2: 2 cols (1 categorical + 1 numeric) -> Bar chart
        if n_cols == 2 and len(cat_cols) == 1 and len(num_cols) == 1:
            x, y = cat_cols[0], num_cols[0]
            return ChartConfig(
                chart_type="bar",
                x_col=x,
                y_col=y,
                color_col=None,
                title=f"{y.replace('_', ' ').title()} by {x.replace('_', ' ').title()}",
                x_label=x.replace("_", " ").title(),
                y_label=y.replace("_", " ").title(),
                description=f"Bar chart: comparing '{y}' across '{x}' categories.",
            )

        # Rule 3: 1 column numeric -> Histogram
        if n_cols == 1 and num_cols:
            col = num_cols[0]
            return ChartConfig(
                chart_type="histogram",
                x_col=col,
                y_col=None,
                color_col=None,
                title=f"Distribution of {col.replace('_', ' ').title()}",
                x_label=col.replace("_", " ").title(),
                y_label="Count",
                description=f"Histogram: distribution of '{col}'.",
            )

        # Rule 4: 2 numeric columns -> Scatter plot
        if len(num_cols) >= 2 and len(cat_cols) == 0:
            x, y = num_cols[0], num_cols[1]
            return ChartConfig(
                chart_type="scatter",
                x_col=x,
                y_col=y,
                color_col=None,
                title=f"{x.replace('_', ' ').title()} vs {y.replace('_', ' ').title()}",
                x_label=x.replace("_", " ").title(),
                y_label=y.replace("_", " ").title(),
                description=f"Scatter plot: relationship between '{x}' and '{y}'.",
            )

        # Rule 5: First col categorical, rest numeric -> Bar chart
        if cat_cols and num_cols:
            x = cat_cols[0]
            y = num_cols[0]
            color = cat_cols[1] if len(cat_cols) > 1 else None
            return ChartConfig(
                chart_type="bar",
                x_col=x,
                y_col=y,
                color_col=color,
                title=f"{y.replace('_', ' ').title()} by {x.replace('_', ' ').title()}",
                x_label=x.replace("_", " ").title(),
                y_label=y.replace("_", " ").title(),
                description=f"Bar chart: '{y}' grouped by '{x}'.",
            )

        return self._no_chart("Could not determine a meaningful chart type.")

    @staticmethod
    def _no_chart(reason: str) -> ChartConfig:
        return ChartConfig(
            chart_type="none",
            x_col=None,
            y_col=None,
            color_col=None,
            title="",
            x_label="",
            y_label="",
            description=reason,
        )


# Module-level singleton
chart_selector = ChartSelector()
