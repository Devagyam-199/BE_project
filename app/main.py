"""
Invoice Data Ingestion Pipeline — FastAPI Application

Automatic extraction, validation, and export of Indian GST invoices
using vision-based document processing.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import invoices

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown events."""
    # Startup: create database tables
    init_db()
    logging.getLogger(__name__).info("Database initialized")
    yield
    # Shutdown: nothing to clean up for SQLite


app = FastAPI(
    title="Invoice Ingestion Pipeline",
    description=(
        "Automatic invoice data extraction using advanced document engines, "
        "with GSTIN validation, arithmetic checks, confidence scoring, "
        "and export to Tally XML / Excel."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow frontend to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(invoices.router, prefix="/api")


@app.get("/")
async def root():
    return {
        "name": "Invoice Ingestion Pipeline",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "ok"}
