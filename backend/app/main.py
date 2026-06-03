"""FastAPI application entry point — lifespan manages startup tasks."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db, SessionLocal
from app.ingestion.policy_loader import ingest_policies
from app.ingestion.seed_data import seed_employees
from app.routers import employees, submissions, receipts, review, policy_qa

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: init DB, seed employees, ingest policies."""
    logger.info("=" * 60)
    logger.info("🚀  Sentinel Expense Compliance Engine — Starting up")
    logger.info("=" * 60)

    # 1. Initialize database tables
    logger.info("📦  Initializing database...")
    init_db()

    # 2. Seed sample employees
    logger.info("👥  Seeding employees...")
    db = SessionLocal()
    try:
        seed_employees(db)
    finally:
        db.close()

    # 3. Ingest policies into vector store
    if settings.openai_api_key:
        logger.info("📄  Ingesting policies into vector store...")
        try:
            count = ingest_policies()
            logger.info(f"✅  Policy ingestion complete: {count} chunks")
        except Exception as e:
            logger.error(f"⚠️  Policy ingestion failed: {e}")
            logger.info("   System will work but policy retrieval may be limited")
    else:
        logger.warning("⚠️  No OPENAI_API_KEY set — skipping policy ingestion")
        logger.info("   Set OPENAI_API_KEY in .env to enable full functionality")

    logger.info("=" * 60)
    logger.info("✅  Startup complete — system ready")
    logger.info("=" * 60)

    yield  # App runs

    logger.info("👋  Shutting down...")


# ── App ───────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Sentinel Expense Compliance API",
    description="Sentinel: RAG-driven multimodal expense compliance engine for Northwind Logistics",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins + ["*"],  # permissive for dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────
app.include_router(employees.router)
app.include_router(submissions.router)
app.include_router(receipts.router)
app.include_router(review.router)
app.include_router(policy_qa.router)


@app.get("/")
def root():
    return {
        "name": "Sentinel Expense Compliance API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "ok"}
