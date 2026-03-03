"""
FastAPI Main Application
========================
AI Data Analyst API - all routes, middleware, and startup logic.

Endpoints:
    POST /api/analyse        - Full NL -> SQL -> data -> chart -> insights pipeline
    GET  /api/schema         - Database schema and profiling
    GET  /api/history        - Conversation query history
    POST /api/clear_history  - Reset conversation memory
    GET  /api/health         - Health check
"""

from __future__ import annotations

import os
from dataclasses import asdict

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.api.models import (
    AnalyseRequest,
    AnalyseResponse,
    ChartConfigResponse,
    HealthResponse,
    HistoryResponse,
    InsightResponse,
    SchemaResponse,
    SchemaTableInfo,
)
from backend.insight_engine.analyst import insight_analyst
from backend.insight_engine.chart_selector import chart_selector
from backend.query_executor.executor import query_executor
from backend.services.cache_manager import query_cache
from backend.services.query_memory import conversation_memory
from backend.services.schema_intelligence import get_schema_summary
from backend.sql_generator.generator import sql_generator

load_dotenv()

# App setup
app = FastAPI(
    title="AI Data Analyst API",
    description=(
        "Production-grade natural language to SQL to insights pipeline. "
        "Ask questions in plain English, get data, charts, and analyst-level explanations."
    ),
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Startup
@app.on_event("startup")
async def startup_event():
    """Warm up connections and verify database on startup."""
    try:
        from backend.database.db_manager import get_schema
        schema = get_schema()
        print(f"Database connected. {len(schema)} tables found. Model: {os.getenv('GROQ_MODEL','llama-3.3-70b-versatile')}")
    except FileNotFoundError:
        print("Database not found. Run 'python database/load_amazon.py' first.")
    except Exception as exc:
        print(f"Startup warning: {exc}")


# Core Pipeline Route
@app.post("/api/analyse", response_model=AnalyseResponse)
async def analyse(request: AnalyseRequest):
    """
    Full analysis pipeline:
    1. Check cache for repeated questions.
    2. Generate SQL (with auto-correction on error).
    3. Execute query.
    4. Select best chart type.
    5. Generate analyst insights.
    6. Store in conversation memory.
    7. Return everything in one response.
    """
    question    = request.question.strip()
    analyst_mode = request.analyst_mode

    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    # 1. Cache check
    cache_key = query_cache.make_key(question)
    if request.use_cache:
        cached = query_cache.get(cache_key)
        if cached is not None:
            cached["cached"] = True
            return AnalyseResponse(**cached)

    # 2. Generate SQL (with retry / self-correction)
    try:
        sql, reasoning, df = sql_generator.generate_with_retry(
            question=question,
            executor_fn=query_executor.run_for_df,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    warnings: list[str] = []

    # 3. Execute (already done in retry loop, but we need full QueryResult)
    result = query_executor.run(sql)
    if not result.success:
        raise HTTPException(status_code=500, detail=result.error)

    # 4. Chart selection
    chart_cfg = chart_selector.select(result.df, question)
    chart_resp = ChartConfigResponse(
        chart_type=chart_cfg.chart_type,
        x_col=chart_cfg.x_col,
        y_col=chart_cfg.y_col,
        color_col=chart_cfg.color_col,
        title=chart_cfg.title,
        x_label=chart_cfg.x_label,
        y_label=chart_cfg.y_label,
        description=chart_cfg.description,
    )

    # 5. Insight generation
    raw_insights = insight_analyst.analyse(
        df=result.df,
        question=question,
        chart_type=chart_cfg.chart_type,
    )

    # In non-analyst mode, trim recommended_actions to top 2
    if not analyst_mode:
        raw_insights["recommended_actions"] = raw_insights["recommended_actions"][:2]

    insight_resp = InsightResponse(
        summary=raw_insights.get("summary", ""),
        key_findings=raw_insights.get("key_findings", []),
        trends=raw_insights.get("trends", []),
        business_insights=raw_insights.get("business_insights", []),
        recommended_actions=raw_insights.get("recommended_actions", []),
    )

    # 6. Conversation memory
    result_summary = (
        f"{result.row_count} rows, "
        f"columns: {', '.join(result.df.columns.tolist())}"
    )
    conversation_memory.add(
        question=question,
        sql=sql,
        result_summary=result_summary,
        chart_type=chart_cfg.chart_type,
    )

    # 7. Build and cache response
    response_dict = {
        "question":  question,
        "sql":       sql,
        "reasoning": reasoning,
        "records":   result.df.to_dict(orient="records"),
        "columns":   list(result.df.columns),
        "row_count": result.row_count,
        "truncated": result.truncated,
        "chart":     chart_resp.model_dump(),
        "insights":  insight_resp.model_dump(),
        "cached":    False,
        "warnings":  warnings,
    }

    if request.use_cache:
        query_cache.set(cache_key, response_dict)

    return AnalyseResponse(**response_dict)


# Schema Route
@app.get("/api/schema", response_model=SchemaResponse)
async def get_schema():
    """Return schema summary for all database tables."""
    try:
        summary = get_schema_summary()
        tables = {
            name: SchemaTableInfo(
                row_count=info["row_count"],
                columns=info["columns"],
                relationships=info["relationships"],
            )
            for name, info in summary.items()
        }
        return SchemaResponse(tables=tables)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# History Routes
@app.get("/api/history", response_model=HistoryResponse)
async def get_history():
    """Return current conversation history."""
    history = conversation_memory.get_history()
    return HistoryResponse(history=history, count=len(history))


@app.post("/api/clear_history")
async def clear_history():
    """Reset conversation memory and query cache."""
    conversation_memory.clear()
    query_cache.clear()
    return {"status": "cleared", "message": "Conversation history and cache reset."}


# Health Check
@app.get("/api/health", response_model=HealthResponse)
async def health():
    """Health check endpoint."""
    db_status = "ok"
    try:
        from backend.database.db_manager import get_row_counts
        get_row_counts()
    except Exception as exc:
        db_status = f"error: {exc}"

    return HealthResponse(
        status="ok",
        database=db_status,
        model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        version="2.0.0",
    )


# Cache Stats (debug)
@app.get("/api/cache/stats")
async def cache_stats():
    """Return cache statistics."""
    return query_cache.stats()


# Entry Point
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
