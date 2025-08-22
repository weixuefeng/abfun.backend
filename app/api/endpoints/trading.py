"""
Trading API endpoints.
Handles trade quotes and market operations.
"""

import logging
from decimal import Decimal
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from slowapi import Limiter
from slowapi.util import get_remote_address

from ...db.database import get_db
from ...schemas.schemas import BuyRequest, SellRequest, TradeQuote
from ...utils.web3_utils import get_web3_client

logger = logging.getLogger(__name__)
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.post(
    "/quote/buy",
    response_model=TradeQuote,
    summary="Get buy quote",
    description="Get a quote for buying tokens"
)
@limiter.limit("60/minute")
async def get_buy_quote(
    request: Request,
    buy_request: BuyRequest,
    db: AsyncSession = Depends(get_db)
):
    """Get buy trade quote."""
    try:
        w3_client = get_web3_client()
        eth_amount = Decimal(buy_request.eth_amount)
        
        # Calculate tokens to receive
        tokens_out = await w3_client.calculate_buy_return(
            buy_request.token_address, 
            eth_amount
        )
        
        # Get current price
        current_price = await w3_client.get_current_price(buy_request.token_address)
        
        # Calculate price impact (simplified)
        price_impact = Decimal("0.02")  # 2% for demo
        
        # Calculate platform fee (1%)
        platform_fee = eth_amount * Decimal("0.01")
        
        return TradeQuote(
            token_address=buy_request.token_address,
            trade_type="buy",
            input_amount=buy_request.eth_amount,
            output_amount=str(tokens_out),
            price_per_token=str(current_price),
            price_impact=str(price_impact),
            platform_fee=str(platform_fee),
            estimated_gas="200000",  # Estimated gas
            expires_at=datetime.utcnow() + timedelta(minutes=5)
        )
    
    except Exception as e:
        logger.error(f"Error getting buy quote: {e}")
        raise HTTPException(status_code=500, detail="Failed to get quote")


@router.post(
    "/quote/sell", 
    response_model=TradeQuote,
    summary="Get sell quote",
    description="Get a quote for selling tokens"
)
@limiter.limit("60/minute")
async def get_sell_quote(
    request: Request,
    sell_request: SellRequest,
    db: AsyncSession = Depends(get_db)
):
    """Get sell trade quote."""
    try:
        w3_client = get_web3_client()
        token_amount = int(sell_request.token_amount)
        
        # Calculate ETH to receive
        eth_out = await w3_client.calculate_sell_return(
            sell_request.token_address,
            token_amount
        )
        
        # Get current price
        current_price = await w3_client.get_current_price(sell_request.token_address)
        
        # Calculate price impact and fee
        price_impact = Decimal("0.02")
        platform_fee = eth_out * Decimal("0.01")
        
        return TradeQuote(
            token_address=sell_request.token_address,
            trade_type="sell",
            input_amount=sell_request.token_amount,
            output_amount=str(eth_out),
            price_per_token=str(current_price),
            price_impact=str(price_impact),
            platform_fee=str(platform_fee),
            estimated_gas="200000",
            expires_at=datetime.utcnow() + timedelta(minutes=5)
        )
    
    except Exception as e:
        logger.error(f"Error getting sell quote: {e}")
        raise HTTPException(status_code=500, detail="Failed to get quote")
