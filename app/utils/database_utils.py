"""
Database utility functions for common operations.
Provides helper functions for database queries and operations.
"""

import logging
from typing import Optional, List, Tuple, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc, asc
from sqlalchemy.orm import selectinload
from datetime import datetime, timedelta
from decimal import Decimal

from ..models.models import Token, Transaction, TokenHolder, PriceHistory, User, SystemMetrics, EventLog

logger = logging.getLogger(__name__)


async def get_or_create_token(session: AsyncSession, token_address: str) -> Token:
    """Get existing token or create a new one if not found."""
    result = await session.execute(
        select(Token).where(Token.address == token_address.lower())
    )
    token = result.scalar()
    
    if not token:
        # Create a minimal token record if not found
        # This should ideally be populated by event listener
        token = Token(
            address=token_address.lower(),
            name="Unknown",
            symbol="UNK",
            creator_address="0x0000000000000000000000000000000000000000",
            deployer_address="0x0000000000000000000000000000000000000000"
        )
        session.add(token)
        await session.flush()  # To get the ID
        logger.warning(f"Created minimal token record for {token_address}")
    
    return token


async def get_tokens_with_pagination(
    session: AsyncSession,
    page: int = 1,
    limit: int = 50,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    creator_address: Optional[str] = None,
    is_graduated: Optional[bool] = None,
    min_market_cap: Optional[Decimal] = None,
    max_market_cap: Optional[Decimal] = None,
    search: Optional[str] = None
) -> Tuple[List[Token], int]:
    """Get tokens with pagination and filtering."""
    
    # Build base query
    query = select(Token)
    
    # Apply filters
    conditions = []
    
    if creator_address:
        conditions.append(Token.creator_address == creator_address.lower())
    
    if is_graduated is not None:
        conditions.append(Token.is_graduated == is_graduated)
    
    if min_market_cap is not None:
        conditions.append(Token.market_cap >= min_market_cap)
    
    if max_market_cap is not None:
        conditions.append(Token.market_cap <= max_market_cap)
    
    if search:
        search_term = f"%{search.lower()}%"
        conditions.append(
            or_(
                func.lower(Token.name).like(search_term),
                func.lower(Token.symbol).like(search_term),
                func.lower(Token.description).like(search_term)
            )
        )
    
    if conditions:
        query = query.where(and_(*conditions))
    
    # Get total count
    count_query = select(func.count(Token.id)).where(query.whereclause)
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0
    
    # Apply sorting
    sort_column = getattr(Token, sort_by, Token.created_at)
    if sort_order == "desc":
        query = query.order_by(desc(sort_column))
    else:
        query = query.order_by(asc(sort_column))
    
    # Apply pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)
    
    # Execute query
    result = await session.execute(query)
    tokens = result.scalars().all()
    
    return tokens, total


async def get_transactions_with_pagination(
    session: AsyncSession,
    page: int = 1,
    limit: int = 50,
    token_address: Optional[str] = None,
    user_address: Optional[str] = None,
    transaction_type: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
) -> Tuple[List[Transaction], int]:
    """Get transactions with pagination and filtering."""
    
    # Build base query with token relationship
    query = select(Transaction).options(selectinload(Transaction.token))
    
    # Apply filters
    conditions = []
    
    if token_address:
        # Join with Token to filter by address
        query = query.join(Token).where(Token.address == token_address.lower())
    
    if user_address:
        conditions.append(Transaction.user_address == user_address.lower())
    
    if transaction_type:
        conditions.append(Transaction.transaction_type == transaction_type)
    
    if start_date:
        conditions.append(Transaction.block_timestamp >= start_date)
    
    if end_date:
        conditions.append(Transaction.block_timestamp <= end_date)
    
    if conditions:
        query = query.where(and_(*conditions))
    
    # Get total count
    count_query = select(func.count(Transaction.id)).where(query.whereclause)
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0
    
    # Apply sorting (most recent first)
    query = query.order_by(desc(Transaction.block_timestamp))
    
    # Apply pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit)
    
    # Execute query
    result = await session.execute(query)
    transactions = result.scalars().all()
    
    return transactions, total


async def get_token_holders(
    session: AsyncSession,
    token_address: str,
    min_balance: Optional[Decimal] = None,
    limit: int = 100
) -> List[TokenHolder]:
    """Get token holders for a specific token."""
    
    # Get token first
    token_result = await session.execute(
        select(Token).where(Token.address == token_address.lower())
    )
    token = token_result.scalar()
    
    if not token:
        return []
    
    # Build query
    query = select(TokenHolder).where(TokenHolder.token_id == token.id)
    
    if min_balance is not None:
        query = query.where(TokenHolder.balance >= min_balance)
    
    # Sort by balance descending
    query = query.order_by(desc(TokenHolder.balance)).limit(limit)
    
    result = await session.execute(query)
    return result.scalars().all()


async def get_price_history(
    session: AsyncSession,
    token_address: str,
    interval: str = "1h",
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = 1000
) -> List[PriceHistory]:
    """Get price history for a token."""
    
    # Get token first
    token_result = await session.execute(
        select(Token).where(Token.address == token_address.lower())
    )
    token = token_result.scalar()
    
    if not token:
        return []
    
    # Build query
    query = select(PriceHistory).where(
        and_(
            PriceHistory.token_id == token.id,
            PriceHistory.interval == interval
        )
    )
    
    if start_date:
        query = query.where(PriceHistory.timestamp >= start_date)
    
    if end_date:
        query = query.where(PriceHistory.timestamp <= end_date)
    
    # Sort by timestamp
    query = query.order_by(asc(PriceHistory.timestamp)).limit(limit)
    
    result = await session.execute(query)
    return result.scalars().all()


async def calculate_token_stats(session: AsyncSession, token: Token) -> dict:
    """Calculate comprehensive stats for a token."""
    
    # Get 24h ago timestamp
    twenty_four_hours_ago = datetime.utcnow() - timedelta(hours=24)
    
    # Volume in last 24h
    volume_24h_result = await session.execute(
        select(func.coalesce(func.sum(Transaction.eth_amount), 0)).where(
            and_(
                Transaction.token_id == token.id,
                Transaction.block_timestamp >= twenty_four_hours_ago
            )
        )
    )
    volume_24h = volume_24h_result.scalar() or Decimal("0")
    
    # Price change in 24h
    price_24h_ago_result = await session.execute(
        select(Transaction.new_price).where(
            and_(
                Transaction.token_id == token.id,
                Transaction.block_timestamp <= twenty_four_hours_ago
            )
        ).order_by(desc(Transaction.block_timestamp)).limit(1)
    )
    price_24h_ago = price_24h_ago_result.scalar() or token.current_price
    
    price_change_24h = token.current_price - price_24h_ago
    price_change_percentage_24h = (
        (price_change_24h / price_24h_ago * 100) if price_24h_ago > 0 else Decimal("0")
    )
    
    # Holders count
    holders_count_result = await session.execute(
        select(func.count(TokenHolder.id)).where(
            and_(
                TokenHolder.token_id == token.id,
                TokenHolder.balance > 0
            )
        )
    )
    holders_count = holders_count_result.scalar() or 0
    
    # Graduation progress (assuming 69 ETH graduation threshold)
    graduation_threshold = Decimal("69")
    graduation_progress = min((token.eth_reserve / graduation_threshold) * 100, 100) if graduation_threshold > 0 else 0
    
    return {
        "volume_24h": volume_24h,
        "price_change_24h": price_change_24h,
        "price_change_percentage_24h": price_change_percentage_24h,
        "holders_count": holders_count,
        "graduation_progress": graduation_progress,
    }


async def calculate_platform_stats(session: AsyncSession) -> dict:
    """Calculate platform-wide statistics."""
    
    twenty_four_hours_ago = datetime.utcnow() - timedelta(hours=24)
    
    # Total tokens
    total_tokens_result = await session.execute(select(func.count(Token.id)))
    total_tokens = total_tokens_result.scalar() or 0
    
    # Total volume
    total_volume_result = await session.execute(
        select(func.coalesce(func.sum(Transaction.eth_amount), 0))
    )
    total_volume = total_volume_result.scalar() or Decimal("0")
    
    # Total transactions
    total_transactions_result = await session.execute(select(func.count(Transaction.id)))
    total_transactions = total_transactions_result.scalar() or 0
    
    # Graduated tokens
    graduated_tokens_result = await session.execute(
        select(func.count(Token.id)).where(Token.is_graduated == True)
    )
    graduated_tokens = graduated_tokens_result.scalar() or 0
    
    # Volume in last 24h
    volume_24h_result = await session.execute(
        select(func.coalesce(func.sum(Transaction.eth_amount), 0)).where(
            Transaction.block_timestamp >= twenty_four_hours_ago
        )
    )
    volume_24h = volume_24h_result.scalar() or Decimal("0")
    
    # New tokens in last 24h
    new_tokens_24h_result = await session.execute(
        select(func.count(Token.id)).where(
            Token.created_at >= twenty_four_hours_ago
        )
    )
    new_tokens_24h = new_tokens_24h_result.scalar() or 0
    
    # Active traders in last 24h
    active_traders_24h_result = await session.execute(
        select(func.count(func.distinct(Transaction.user_address))).where(
            Transaction.block_timestamp >= twenty_four_hours_ago
        )
    )
    active_traders_24h = active_traders_24h_result.scalar() or 0
    
    # Total fees collected (1% of all volume)
    total_fees_collected = total_volume * Decimal("0.01")
    
    return {
        "total_tokens": total_tokens,
        "total_volume": str(total_volume),
        "total_transactions": total_transactions,
        "graduated_tokens": graduated_tokens,
        "total_fees_collected": str(total_fees_collected),
        "volume_24h": str(volume_24h),
        "new_tokens_24h": new_tokens_24h,
        "active_traders_24h": active_traders_24h,
    }


async def store_system_metric(
    session: AsyncSession,
    metric_name: str,
    metric_value: Decimal,
    period: str = "current",
    unit: str = "count",
    description: Optional[str] = None
):
    """Store a system metric."""
    
    metric = SystemMetrics(
        metric_name=metric_name,
        metric_value=metric_value,
        period=period,
        unit=unit,
        description=description,
        timestamp=datetime.utcnow()
    )
    
    session.add(metric)
    await session.flush()


async def get_failed_events(session: AsyncSession, limit: int = 100) -> List[EventLog]:
    """Get failed events for reprocessing."""
    
    query = select(EventLog).where(
        and_(
            EventLog.processed == False,
            EventLog.error_message.isnot(None)
        )
    ).order_by(asc(EventLog.block_number)).limit(limit)
    
    result = await session.execute(query)
    return result.scalars().all()


async def cleanup_old_price_history(
    session: AsyncSession,
    days_to_keep: int = 90
) -> int:
    """Clean up old price history data."""
    
    cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
    
    # Delete old price history entries
    result = await session.execute(
        select(func.count(PriceHistory.id)).where(
            PriceHistory.timestamp < cutoff_date
        )
    )
    count_to_delete = result.scalar() or 0
    
    if count_to_delete > 0:
        await session.execute(
            select(PriceHistory).where(
                PriceHistory.timestamp < cutoff_date
            ).delete()
        )
        logger.info(f"Cleaned up {count_to_delete} old price history entries")
    
    return count_to_delete


async def update_token_holders_count(session: AsyncSession):
    """Update holders count for all tokens."""
    
    # Get all tokens
    tokens_result = await session.execute(select(Token))
    tokens = tokens_result.scalars().all()
    
    for token in tokens:
        # Count holders with non-zero balance
        holders_count_result = await session.execute(
            select(func.count(TokenHolder.id)).where(
                and_(
                    TokenHolder.token_id == token.id,
                    TokenHolder.balance > 0
                )
            )
        )
        holders_count = holders_count_result.scalar() or 0
        
        # Update token
        token.holders_count = holders_count
    
    await session.flush()
    logger.info(f"Updated holders count for {len(tokens)} tokens")
