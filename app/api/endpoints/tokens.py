"""
Tokens API endpoints.
Handles token listing, details, holders, and price history.
"""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from slowapi import Limiter
from slowapi.util import get_remote_address

from ...db.database import get_db
from ...schemas.schemas import (
    TokenResponse, TokenListResponse, TokenHolderResponse, HoldersListResponse,
    PriceResponse, ChartDataResponse, PaginationParams, TokenFilter,
    APIResponse, ErrorResponse
)
from ...utils.database_utils import (
    get_tokens_with_pagination, get_token_holders, get_price_history,
    calculate_token_stats
)
from ...utils.web3_utils import get_web3_client
from ...models.models import Token
from sqlalchemy import select

logger = logging.getLogger(__name__)
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get(
    "/",
    response_model=TokenListResponse,
    summary="Get tokens list",
    description="Get paginated list of tokens with optional filtering"
)
@limiter.limit("30/minute")
async def get_tokens(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(50, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("created_at", description="Sort field"),
    sort_order: str = Query("desc", regex="^(asc|desc)$", description="Sort order"),
    creator_address: Optional[str] = Query(None, description="Filter by creator address"),
    is_graduated: Optional[bool] = Query(None, description="Filter by graduation status"),
    min_market_cap: Optional[str] = Query(None, description="Minimum market cap in ETH"),
    max_market_cap: Optional[str] = Query(None, description="Maximum market cap in ETH"),
    search: Optional[str] = Query(None, description="Search in name, symbol, description"),
    db: AsyncSession = Depends(get_db)
):
    """Get paginated list of tokens with filtering options."""
    try:
        # Convert string market caps to Decimal if provided
        min_market_cap_decimal = None
        max_market_cap_decimal = None
        
        if min_market_cap:
            try:
                from decimal import Decimal
                min_market_cap_decimal = Decimal(min_market_cap)
            except Exception:
                raise HTTPException(status_code=400, detail="Invalid min_market_cap format")
        
        if max_market_cap:
            try:
                from decimal import Decimal
                max_market_cap_decimal = Decimal(max_market_cap)
            except Exception:
                raise HTTPException(status_code=400, detail="Invalid max_market_cap format")
        
        tokens, total = await get_tokens_with_pagination(
            db,
            page=page,
            limit=limit,
            sort_by=sort_by,
            sort_order=sort_order,
            creator_address=creator_address,
            is_graduated=is_graduated,
            min_market_cap=min_market_cap_decimal,
            max_market_cap=max_market_cap_decimal,
            search=search
        )
        
        # Convert to response format
        token_responses = []
        for token in tokens:
            token_response = TokenResponse(
                id=token.id,
                address=token.address,
                name=token.name,
                symbol=token.symbol,
                description=token.description or "",
                creator_address=token.creator_address,
                deployer_address=token.deployer_address,
                image_url=token.image_url or "",
                website=token.website or "",
                twitter=token.twitter or "",
                telegram=token.telegram or "",
                total_supply=str(token.total_supply),
                current_price=str(token.current_price),
                market_cap=str(token.market_cap),
                current_supply=str(token.current_supply),
                eth_reserve=str(token.eth_reserve),
                is_graduated=token.is_graduated,
                graduation_timestamp=token.graduation_timestamp,
                holders_count=token.holders_count,
                transactions_count=token.transactions_count,
                volume_24h=str(token.volume_24h),
                volume_total=str(token.volume_total),
                created_at=token.created_at,
                updated_at=token.updated_at,
                created_block=token.created_block,
                created_tx_hash=token.created_tx_hash
            )
            token_responses.append(token_response)
        
        return TokenListResponse(
            tokens=token_responses,
            total=total,
            page=page,
            limit=limit,
            has_next=total > page * limit
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting tokens: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get(
    "/{token_address}",
    response_model=TokenResponse,
    summary="Get token details",
    description="Get detailed information about a specific token"
)
@limiter.limit("60/minute")
async def get_token(
    request: Request,
    token_address: str,
    db: AsyncSession = Depends(get_db)
):
    """Get detailed token information."""
    try:
        # Validate address format
        if not token_address.startswith("0x") or len(token_address) != 42:
            raise HTTPException(status_code=400, detail="Invalid token address format")
        
        # Get token from database
        result = await db.execute(
            select(Token).where(Token.address == token_address.lower())
        )
        token = result.scalar()
        
        if not token:
            raise HTTPException(status_code=404, detail="Token not found")
        
        return TokenResponse(
            id=token.id,
            address=token.address,
            name=token.name,
            symbol=token.symbol,
            description=token.description or "",
            creator_address=token.creator_address,
            deployer_address=token.deployer_address,
            image_url=token.image_url or "",
            website=token.website or "",
            twitter=token.twitter or "",
            telegram=token.telegram or "",
            total_supply=str(token.total_supply),
            current_price=str(token.current_price),
            market_cap=str(token.market_cap),
            current_supply=str(token.current_supply),
            eth_reserve=str(token.eth_reserve),
            is_graduated=token.is_graduated,
            graduation_timestamp=token.graduation_timestamp,
            holders_count=token.holders_count,
            transactions_count=token.transactions_count,
            volume_24h=str(token.volume_24h),
            volume_total=str(token.volume_total),
            created_at=token.created_at,
            updated_at=token.updated_at,
            created_block=token.created_block,
            created_tx_hash=token.created_tx_hash
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting token {token_address}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get(
    "/{token_address}/price",
    response_model=PriceResponse,
    summary="Get token price",
    description="Get current price and statistics for a token"
)
@limiter.limit("100/minute")
async def get_token_price(
    request: Request,
    token_address: str,
    db: AsyncSession = Depends(get_db)
):
    """Get current token price and statistics."""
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
        
        # Calculate additional stats
        stats = await calculate_token_stats(db, token)
        
        return PriceResponse(
            token_address=token.address,
            current_price=str(token.current_price),
            market_cap=str(token.market_cap),
            volume_24h=str(stats["volume_24h"]),
            price_change_24h=str(stats["price_change_24h"]),
            price_change_percentage_24h=str(stats["price_change_percentage_24h"]),
            last_updated=token.updated_at or token.created_at
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting token price {token_address}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get(
    "/{token_address}/holders",
    response_model=HoldersListResponse,
    summary="Get token holders",
    description="Get list of token holders sorted by balance"
)
@limiter.limit("30/minute")
async def get_token_holders_endpoint(
    request: Request,
    token_address: str,
    limit: int = Query(100, ge=1, le=500, description="Maximum number of holders to return"),
    min_balance: Optional[str] = Query(None, description="Minimum balance to include"),
    db: AsyncSession = Depends(get_db)
):
    """Get token holders list."""
    try:
        # Validate address
        if not token_address.startswith("0x") or len(token_address) != 42:
            raise HTTPException(status_code=400, detail="Invalid token address format")
        
        # Convert min_balance if provided
        min_balance_decimal = None
        if min_balance:
            try:
                from decimal import Decimal
                min_balance_decimal = Decimal(min_balance)
            except Exception:
                raise HTTPException(status_code=400, detail="Invalid min_balance format")
        
        # Get holders
        holders = await get_token_holders(
            db, 
            token_address, 
            min_balance=min_balance_decimal, 
            limit=limit
        )
        
        # Convert to response format
        holder_responses = []
        for holder in holders:
            holder_response = TokenHolderResponse(
                holder_address=holder.holder_address,
                balance=str(holder.balance),
                percentage_owned=str(holder.percentage_owned),
                total_bought=str(holder.total_bought),
                total_sold=str(holder.total_sold),
                realized_profit_loss=str(holder.realized_profit_loss),
                first_buy_timestamp=holder.first_buy_timestamp,
                last_transaction_timestamp=holder.last_transaction_timestamp
            )
            holder_responses.append(holder_response)
        
        return HoldersListResponse(
            token_address=token_address,
            holders=holder_responses,
            total_holders=len(holder_responses)
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting token holders {token_address}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get(
    "/{token_address}/chart",
    response_model=ChartDataResponse,
    summary="Get token price chart data",
    description="Get historical price data for charting"
)
@limiter.limit("60/minute")
async def get_token_chart(
    request: Request,
    token_address: str,
    interval: str = Query("1h", description="Time interval (1m, 5m, 15m, 1h, 4h, 1d)"),
    limit: int = Query(500, ge=1, le=2000, description="Maximum data points"),
    db: AsyncSession = Depends(get_db)
):
    """Get token price chart data."""
    try:
        # Validate address
        if not token_address.startswith("0x") or len(token_address) != 42:
            raise HTTPException(status_code=400, detail="Invalid token address format")
        
        # Validate interval
        valid_intervals = ["1m", "5m", "15m", "1h", "4h", "1d"]
        if interval not in valid_intervals:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid interval. Must be one of: {', '.join(valid_intervals)}"
            )
        
        # Get price history
        price_history = await get_price_history(
            db, 
            token_address, 
            interval=interval, 
            limit=limit
        )
        
        # Convert to response format
        from ...schemas.schemas import PriceHistoryResponse
        history_responses = []
        for entry in price_history:
            history_response = PriceHistoryResponse(
                timestamp=entry.timestamp,
                price=str(entry.price),
                volume=str(entry.volume),
                market_cap=str(entry.market_cap) if entry.market_cap else None,
                open_price=str(entry.open_price) if entry.open_price else None,
                high_price=str(entry.high_price) if entry.high_price else None,
                low_price=str(entry.low_price) if entry.low_price else None,
                close_price=str(entry.close_price) if entry.close_price else None
            )
            history_responses.append(history_response)
        
        return ChartDataResponse(
            token_address=token_address,
            interval=interval,
            data=history_responses
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting token chart {token_address}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
