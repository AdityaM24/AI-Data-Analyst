"""
API Pydantic Models
===================
Request and response schemas for all FastAPI endpoints.
"""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


# Request Models
class AnalyseRequest(BaseModel):
    """Request body for the /api/analyse endpoint."""
    question:      str  = Field(..., description="Natural language question about the data.")
    analyst_mode:  bool = Field(False, description="If True, generate a full analyst report.")
    use_cache:     bool = Field(True,  description="Use cached results if available.")


class ExecuteSQLRequest(BaseModel):
    """Request body for direct SQL execution (debug/advanced use)."""
    sql: str = Field(..., description="Raw SQL SELECT query to execute.")


class PaginationParams(BaseModel):
    """Pagination parameters."""
    offset: int = Field(0,   ge=0, description="Row offset.")
    limit:  int = Field(50, ge=1, le=1000, description="Max rows to return.")


# Response Models
class InsightResponse(BaseModel):
    """Structured analyst insights."""
    summary:             str
    key_findings:        list[str]
    trends:              list[str]
    business_insights:   list[str]
    recommended_actions: list[str]


class ChartConfigResponse(BaseModel):
    """Chart specification sent to the frontend."""
    chart_type:  str
    x_col:       Optional[str]
    y_col:       Optional[str]
    color_col:   Optional[str]
    title:       str
    x_label:     str
    y_label:     str
    description: str


class AnalyseResponse(BaseModel):
    """Full response from the /api/analyse endpoint."""
    question:    str
    sql:         str
    reasoning:   str
    records:     list[dict[str, Any]]
    columns:     list[str]
    row_count:   int
    truncated:   bool
    chart:       ChartConfigResponse
    insights:    InsightResponse
    cached:      bool = False
    warnings:    list[str] = []


class SchemaColumnInfo(BaseModel):
    """Single column info in the schema response."""
    name:          str
    type:          str
    nullable:      bool
    primary_key:   bool
    min:           Optional[float] = None
    max:           Optional[float] = None
    avg:           Optional[float] = None
    distinct:      Optional[int]   = None
    sample_values: list[Any]       = []


class SchemaTableInfo(BaseModel):
    """Schema info for a single table."""
    row_count:     int
    columns:       list[str]
    relationships: list[dict]


class SchemaResponse(BaseModel):
    """Response from /api/schema."""
    tables: dict[str, SchemaTableInfo]


class HistoryEntry(BaseModel):
    """One conversation turn in history."""
    turn:           int
    question:       str
    sql:            str
    result_summary: str
    chart_type:     str
    timestamp:      str


class HistoryResponse(BaseModel):
    """Response from /api/history."""
    history: list[HistoryEntry]
    count:   int


class HealthResponse(BaseModel):
    """Response from /api/health."""
    status:   str
    database: str
    model:    str
    version:  str
