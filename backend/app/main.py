"""FastAPI application entrypoint: lifespan, CORS, routers, global error handling."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.database import dispose_engine, init_models
from app.neo4j_client import neo4j_client
from app.routers import audits, auth, findings, graph, refactor, repos, trends

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger("auditor")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise Neo4j + database on startup, dispose on shutdown."""
    logger.info("Starting AI Codebase Auditor backend...")
    await neo4j_client.connect()
    try:
        await init_models()
    except Exception as exc:  # pragma: no cover - DB might be managed by Alembic only
        logger.warning("init_models skipped/failed (use Alembic migrations): %s", exc)
    yield
    logger.info("Shutting down...")
    await neo4j_client.close()
    await dispose_engine()


app = FastAPI(
    title="AI Codebase Auditor",
    description="AST-based dependency analysis and multi-pass GPT-4o code auditing.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(repos.router, prefix=API_PREFIX)
app.include_router(audits.router, prefix=API_PREFIX)
app.include_router(findings.router, prefix=API_PREFIX)
app.include_router(graph.router, prefix=API_PREFIX)
app.include_router(refactor.router, prefix=API_PREFIX)
app.include_router(trends.router, prefix=API_PREFIX)


@app.get("/")
async def root() -> dict:
    return {"service": "ai-codebase-auditor", "status": "ok", "docs": "/docs"}


@app.get("/health")
async def health() -> dict:
    return {"status": "healthy", "openai_enabled": settings.has_openai}


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.status_code, "message": exc.detail}},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": 422,
                "message": "Validation error",
                "details": jsonable_encoder(exc.errors()),
            }
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"error": {"code": 500, "message": "Internal server error"}},
    )
