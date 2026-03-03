"""
Visualizer
==========
Generates Plotly figures from a DataFrame and ChartConfig.
All charts use a dark, premium theme consistent with the UI.
"""

from __future__ import annotations

from typing import Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from backend.insight_engine.chart_selector import ChartConfig

# Dark theme tokens
_BG         = "#0a0a1a"
_PAPER_BG   = "#050510"
_GRID       = "#1e3a5f"
_TEXT       = "#c8d8e8"
_ACCENT     = "#1e90ff"
_PALETTE    = [
    "#1e90ff", "#00bfff", "#4169e1", "#00ced1",
    "#6a5acd", "#20b2aa", "#4682b4", "#87cefa",
]

_LAYOUT_BASE = dict(
    paper_bgcolor=_PAPER_BG,
    plot_bgcolor=_BG,
    font=dict(family="Inter, Arial, sans-serif", color=_TEXT, size=13),
    margin=dict(l=60, r=30, t=60, b=60),
    legend=dict(
        bgcolor="rgba(0,0,0,0)",
        bordercolor=_GRID,
        borderwidth=1,
    ),
    xaxis=dict(
        gridcolor=_GRID,
        linecolor=_GRID,
        tickfont=dict(color=_TEXT),
        titlefont=dict(color=_TEXT),
        zerolinecolor=_GRID,
    ),
    yaxis=dict(
        gridcolor=_GRID,
        linecolor=_GRID,
        tickfont=dict(color=_TEXT),
        titlefont=dict(color=_TEXT),
        zerolinecolor=_GRID,
    ),
)


class Visualizer:
    """
    Create Plotly figures from a DataFrame and chart config.

    Usage::

        fig = Visualizer().create(df, config)
        st.plotly_chart(fig, use_container_width=True)
    """

    def create(
        self,
        df:     pd.DataFrame,
        config: ChartConfig,
    ) -> Optional[go.Figure]:
        """
        Build a Plotly figure.

        Args:
            df:     Query result DataFrame.
            config: ChartConfig from ChartSelector.

        Returns:
            go.Figure or None if chart_type is 'none'.
        """
        if config.chart_type == "none" or df.empty:
            return None

        dispatch = {
            "line":      self._line,
            "bar":       self._bar,
            "histogram": self._histogram,
            "scatter":   self._scatter,
        }
        fn = dispatch.get(config.chart_type)
        if fn is None:
            return None

        fig = fn(df, config)
        self._apply_theme(fig, config)
        return fig

    # Chart builders
    def _line(self, df: pd.DataFrame, cfg: ChartConfig) -> go.Figure:
        """Line chart for time-series data."""
        df_sorted = df.sort_values(cfg.x_col) if cfg.x_col else df
        fig = px.line(
            df_sorted,
            x=cfg.x_col,
            y=cfg.y_col,
            color=cfg.color_col,
            markers=True,
            color_discrete_sequence=_PALETTE,
        )
        # Fill area under line
        for trace in fig.data:
            trace.update(
                line=dict(width=3),
                fill="tozeroy",
                fillcolor=f"rgba(30, 144, 255, 0.12)",
            )
        return fig

    def _bar(self, df: pd.DataFrame, cfg: ChartConfig) -> go.Figure:
        """Horizontal or vertical bar chart."""
        # Use horizontal for many categories
        orientation = "h" if len(df) > 8 else "v"

        if orientation == "h":
            fig = px.bar(
                df.sort_values(cfg.y_col, ascending=True),
                x=cfg.y_col,
                y=cfg.x_col,
                color=cfg.color_col,
                orientation="h",
                color_discrete_sequence=_PALETTE,
            )
        else:
            fig = px.bar(
                df,
                x=cfg.x_col,
                y=cfg.y_col,
                color=cfg.color_col,
                color_discrete_sequence=_PALETTE,
            )

        fig.update_traces(marker_line_width=0, opacity=0.9)
        return fig

    def _histogram(self, df: pd.DataFrame, cfg: ChartConfig) -> go.Figure:
        """Histogram for single numeric distribution."""
        fig = px.histogram(
            df,
            x=cfg.x_col,
            nbins=30,
            color_discrete_sequence=[_ACCENT],
        )
        fig.update_traces(marker_line_color=_BG, marker_line_width=1, opacity=0.85)
        return fig

    def _scatter(self, df: pd.DataFrame, cfg: ChartConfig) -> go.Figure:
        """Scatter plot for two numeric variables."""
        fig = px.scatter(
            df,
            x=cfg.x_col,
            y=cfg.y_col,
            color=cfg.color_col,
            trendline="ols" if len(df) > 5 else None,
            color_discrete_sequence=_PALETTE,
        )
        fig.update_traces(marker=dict(size=9, opacity=0.8))
        return fig

    # Theme application
    @staticmethod
    def _apply_theme(fig: go.Figure, cfg: ChartConfig) -> None:
        """Apply the dark UI theme and consistent title/axis labels."""
        layout = dict(
            **_LAYOUT_BASE,
            title=dict(
                text=cfg.title,
                font=dict(size=18, color=_ACCENT),
                x=0.5,
                xanchor="center",
            ),
        )

        if cfg.x_label:
            layout["xaxis"] = {**_LAYOUT_BASE["xaxis"], "title": cfg.x_label}
        if cfg.y_label:
            layout["yaxis"] = {**_LAYOUT_BASE["yaxis"], "title": cfg.y_label}

        fig.update_layout(**layout)


# Module-level singleton
visualizer = Visualizer()
