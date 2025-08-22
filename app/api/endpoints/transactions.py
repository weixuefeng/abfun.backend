"""
Transactions API endpoints.
Handles transaction listing and details.
"""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from slowapi import Limiter
from slowapi.util import get_remote_address

from ...db.database import get_db
from ...schemas.schemas import TransactionResponse, TransactionListResponse
from ...utils.database_utils import get_transactions_with_pagination

logger = logging.getLogger(__name__)
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get(
    "/",
    response_model=TransactionListResponse,
    summary="Get transactions",
    description="Get paginated list of transactions with optional filtering"
)
@limiter.limit("30/minute")
async def get_transactions(
    request: Request,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    token_address: Optional[str] = Query(None),
    user_address: Optional[str] = Query(None),
    transaction_type: Optional[str] = Query(None, regex="^(buy|sell)$"),
    db: AsyncSession = Depends(get_db)
):
    """Get paginated transactions list."""
    try:
        transactions, total = await get_transactions_with_pagination(
            db,
            page=page,
            limit=limit,
            token_address=token_address,
            user_address=user_address,
            transaction_type=transaction_type
        )
        
        # Convert to response format
        transaction_responses = []
        for tx in transactions:
            tx_response = TransactionResponse(
                id=tx.id,
                tx_hash=tx.tx_hash,
                block_number=tx.block_number,
                block_timestamp=tx.block_timestamp,
                token_address=tx.token.address if tx.token else "",
                user_address=tx.user_address,
                transaction_type=tx.transaction_type,
                eth_amount=str(tx.eth_amount),
                token_amount=str(tx.token_amount),
                price_per_token=str(tx.price_per_token),
                platform_fee=str(tx.platform_fee),
                gas_fee=str(tx.gas_fee) if tx.gas_fee else None,
                new_price=str(tx.new_price) if tx.new_price else None,
                new_supply=str(tx.new_supply) if tx.new_supply else None,
                new_eth_reserve=str(tx.new_eth_reserve) if tx.new_eth_reserve else None,
                created_at=tx.created_at
            )
            transaction_responses.append(tx_response)
        
        return TransactionListResponse(
            transactions=transaction_responses,
            total=total,
            page=page,
            limit=limit,
            has_next=total > page * limit
        )
    
    except Exception as e:
        logger.error(f"Error getting transactions: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
