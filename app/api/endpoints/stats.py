"""
Statistics API endpoints.
Handles platform-wide and token-specific statistics.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from slowapi import Limiter
from slowapi.util import get_remote_address

from ...db.database import get_db
from ...schemas.schemas import PlatformStats, TokenStats
from ...utils.database_utils import calculate_platform_stats, calculate_token_stats
from ...models.models import Token
from sqlalchemy import select

logger = logging.getLogger(__name__)
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get(
    "/platform",
    response_model=PlatformStats,
    summary="Get platform statistics",
    description="Get overall platform statistics and metrics"
)
@limiter.limit("10/minute")
async def get_platform_stats(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Get platform-wide statistics."""
    try:
        stats = await calculate_platform_stats(db)
        
        return PlatformStats(
            total_tokens=stats["total_tokens"],
            total_volume=stats["total_volume"],
            total_transactions=stats["total_transactions"],
            total_users=0,  # Placeholder
            graduated_tokens=stats["graduated_tokens"],
            total_fees_collected=stats["total_fees_collected"],
            volume_24h=stats["volume_24h"],
            new_tokens_24h=stats["new_tokens_24h"],
            active_traders_24h=stats["active_traders_24h"]
        )
    
    except Exception as e:
        logger.error(f"Error getting platform stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get platform statistics")


@router.get(
    "/token/{token_address}",
    response_model=TokenStats,
    summary="Get token statistics",
    description="Get detailed statistics for a specific token"
)
@limiter.limit("30/minute") 
async def get_token_stats(
    request: Request,
    token_address: str,
    db: AsyncSession = Depends(get_db)
):
    """Get token-specific statistics."""
    try:
        # Validate address
        if not token_address.startswith("0x") or len(token_address) != 42:
            raise HTTPException(status_code=400, detail="Invalid token address format")
        
        # Get token
        result = await db.execute(
            select(Token).where(Token.address == token_address.lower())
        )
        token = result.scalar()
        
        if not token:
            raise HTTPException(status_code=404, detail="Token not found")
        
        # Calculate stats
        stats = await calculate_token_stats(db, token)
        
        return TokenStats(
            token_address=token.address,
            current_price=str(token.current_price),
            market_cap=str(token.market_cap),
            volume_24h=str(stats["volume_24h"]),
            volume_total=str(token.volume_total),
            price_change_24h=str(stats["price_change_24h"]),
            price_change_percentage_24h=str(stats["price_change_percentage_24h"]),
            holders_count=stats["holders_count"],
            transactions_count=token.transactions_count,
            graduation_progress=str(stats["graduation_progress"]),
            eth_reserve=str(token.eth_reserve)
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting token stats {token_address}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get token statistics")
