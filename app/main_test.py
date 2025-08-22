"""
Minimal FastAPI application for testing Pump X Layer backend.
Bypasses complex dependencies for basic API testing.
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager."""
    logger.info("Starting Pump X Layer API server (TEST MODE)...")
    yield
    logger.info("Shutting down Pump X Layer API server...")


# Create FastAPI application
app = FastAPI(
    title="Pump X Layer API (Test)",
    version="1.0.0-test",
    description="Backend API for Pump X Layer meme token platform - Test Mode",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Pump X Layer API (Test)",
        "version": "1.0.0-test",
        "mode": "testing"
    }


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Welcome to Pump X Layer API (Test Mode)",
        "version": "1.0.0-test",
        "docs": "/docs"
    }


# Test endpoints
@app.get("/api/v1/health")
async def api_health_check():
    """API health check endpoint."""
    return {
        "status": "healthy",
        "service": "Pump X Layer API",
        "version": "1.0.0-test",
        "timestamp": "2025-08-21T11:30:00Z"
    }


@app.get("/api/v1/tokens")
async def get_tokens():
    """Get tokens endpoint (mock data)."""
    return {
        "success": True,
        "data": [
            {
                "address": "0x123...",
                "name": "Test Token",
                "symbol": "TEST",
                "price": "0.001",
                "marketCap": 1000000,
                "change24h": 5.2
            }
        ],
        "pagination": {
            "page": 1,
            "limit": 20,
            "total": 1
        }
    }


@app.get("/api/v1/stats")
async def get_stats():
    """Get platform statistics (mock data)."""
    return {
        "success": True,
        "data": {
            "totalTokens": 42,
            "totalTransactions": 1337,
            "totalVolume": "123.45",
            "activeUsers": 69
        }
    }


@app.post("/api/v1/tokens")
async def create_token(request: Request):
    """Create token endpoint (mock)."""
    return {
        "success": True,
        "message": "Token creation endpoint (test mode)",
        "data": {
            "address": "0xtest123...",
            "name": "New Test Token",
            "symbol": "NEWTEST"
        }
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main_test:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
