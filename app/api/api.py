"""
Main API router that aggregates all endpoint routers.
Provides the main API structure for the application.
"""

from fastapi import APIRouter
from .endpoints import tokens, transactions, trading, stats, websocket

# Create main API router
api_router = APIRouter()

# Include individual endpoint routers
api_router.include_router(
    tokens.router,
    prefix="/tokens",
    tags=["Tokens"]
)

api_router.include_router(
    transactions.router,
    prefix="/transactions", 
    tags=["Transactions"]
)

api_router.include_router(
    trading.router,
    prefix="/trading",
    tags=["Trading"]
)

api_router.include_router(
    stats.router,
    prefix="/stats",
    tags=["Statistics"]
)

api_router.include_router(
    websocket.router,
    prefix="/ws",
    tags=["WebSocket"]
)
