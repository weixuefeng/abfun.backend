"""
Pydantic schemas for API request/response models.
Defines data validation and serialization for all API endpoints.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal
import uuid


# Base schemas
class BaseSchema(BaseModel):
    """Base schema with common configuration."""
    
    class Config:
        from_attributes = True
        json_encoders = {
            Decimal: str,
            datetime: lambda v: v.isoformat(),
        }


# Token schemas
class TokenBase(BaseSchema):
    """Base token fields."""
    name: str = Field(..., min_length=1, max_length=100)
    symbol: str = Field(..., min_length=1, max_length=20)
    description: Optional[str] = Field(None, max_length=1000)
    image_url: Optional[str] = Field(None, max_length=12500)
    website: Optional[str] = Field(None, max_length=200)
    twitter: Optional[str] = Field(None, max_length=200)
    telegram: Optional[str] = Field(None, max_length=200)


class TokenCreate(TokenBase):
    """Schema for creating a new token."""
    creator_address: str = Field(..., pattern=r"^0x[a-fA-F0-9]{40}$")
    
    @field_validator('website', 'twitter', 'telegram')
    @classmethod
    def validate_urls(cls, v):
        """Validate URL formats."""
        if v and not v.startswith(('http://', 'https://')):
            if 'twitter.com' in v or 't.me' in v or v.startswith('@'):
                return v
            raise ValueError('URLs must start with http:// or https://')
        return v


class TokenUpdate(BaseSchema):
    """Schema for updating token metadata."""
    description: Optional[str] = Field(None, max_length=1000)
    image_url: Optional[str] = Field(None, max_length=500)
    website: Optional[str] = Field(None, max_length=200)
    twitter: Optional[str] = Field(None, max_length=200)
    telegram: Optional[str] = Field(None, max_length=200)


class TokenResponse(TokenBase):
    """Schema for token response."""
    id: uuid.UUID
    address: str
    creator_address: str
    deployer_address: str
    
    # Token economics
    total_supply: str
    current_price: str
    market_cap: str
    
    # Bonding curve data
    current_supply: str
    eth_reserve: str
    is_graduated: bool
    graduation_timestamp: Optional[datetime]
    
    # Platform data
    holders_count: int
    transactions_count: int
    volume_24h: str
    volume_total: str
    
    # Timestamps
    created_at: datetime
    updated_at: Optional[datetime]
    created_block: Optional[int]
    created_tx_hash: Optional[str]


class TokenListResponse(BaseSchema):
    """Schema for paginated token list."""
    tokens: List[TokenResponse]
    total: int
    page: int
    limit: int
    has_next: bool


# Transaction schemas
class TransactionBase(BaseSchema):
    """Base transaction fields."""
    token_address: str = Field(..., pattern=r"^0x[a-fA-F0-9]{40}$")
    user_address: str = Field(..., pattern=r"^0x[a-fA-F0-9]{40}$")
    transaction_type: str = Field(..., pattern=r"^(buy|sell)$")


class TransactionCreate(TransactionBase):
    """Schema for creating a new transaction record."""
    tx_hash: str = Field(..., pattern=r"^0x[a-fA-F0-9]{64}$")
    block_number: int = Field(..., gt=0)
    block_timestamp: datetime
    
    # Amounts
    eth_amount: str
    token_amount: str
    price_per_token: str
    
    # Optional fields
    platform_fee: Optional[str] = "0"
    gas_fee: Optional[str]
    new_price: Optional[str]
    new_supply: Optional[str]
    new_eth_reserve: Optional[str]


class TransactionResponse(TransactionBase):
    """Schema for transaction response."""
    id: uuid.UUID
    tx_hash: str
    block_number: int
    block_timestamp: datetime
    
    # Amounts
    eth_amount: str
    token_amount: str
    price_per_token: str
    platform_fee: str
    gas_fee: Optional[str]
    
    # State after transaction
    new_price: Optional[str]
    new_supply: Optional[str]
    new_eth_reserve: Optional[str]
    
    created_at: datetime


class TransactionListResponse(BaseSchema):
    """Schema for paginated transaction list."""
    transactions: List[TransactionResponse]
    total: int
    page: int
    limit: int
    has_next: bool


# Trading schemas
class BuyRequest(BaseSchema):
    """Schema for buy request."""
    token_address: str = Field(..., pattern=r"^0x[a-fA-F0-9]{40}$")
    eth_amount: str = Field(..., pattern=r"^\d+(\.\d+)?$")
    min_tokens_out: str = Field("0", pattern=r"^\d+$")
    slippage_tolerance: float = Field(0.05, ge=0, le=1)


class SellRequest(BaseSchema):
    """Schema for sell request."""
    token_address: str = Field(..., pattern=r"^0x[a-fA-F0-9]{40}$")
    token_amount: str = Field(..., pattern=r"^\d+$")
    min_eth_out: str = Field("0", pattern=r"^\d+(\.\d+)?$")
    slippage_tolerance: float = Field(0.05, ge=0, le=1)


class TradeQuote(BaseSchema):
    """Schema for trade quote response."""
    token_address: str
    trade_type: str  # 'buy' or 'sell'
    input_amount: str
    output_amount: str
    price_per_token: str
    price_impact: str
    platform_fee: str
    estimated_gas: str
    expires_at: datetime


# Price and chart schemas
class PriceResponse(BaseSchema):
    """Schema for current price response."""
    token_address: str
    current_price: str
    market_cap: str
    volume_24h: str
    price_change_24h: str
    price_change_percentage_24h: str
    last_updated: datetime


class PriceHistoryResponse(BaseSchema):
    """Schema for price history response."""
    timestamp: datetime
    price: str
    volume: str
    market_cap: Optional[str]
    
    # OHLC data for charting
    open_price: Optional[str]
    high_price: Optional[str]
    low_price: Optional[str]
    close_price: Optional[str]


class ChartDataResponse(BaseSchema):
    """Schema for chart data response."""
    token_address: str
    interval: str
    data: List[PriceHistoryResponse]


# User and holder schemas
class UserBase(BaseSchema):
    """Base user fields."""
    address: str = Field(..., pattern=r"^0x[a-fA-F0-9]{40}$")
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    bio: Optional[str] = Field(None, max_length=500)
    avatar_url: Optional[str] = Field(None, max_length=500)


class UserCreate(UserBase):
    """Schema for creating a user."""
    pass


class UserUpdate(BaseSchema):
    """Schema for updating user profile."""
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    bio: Optional[str] = Field(None, max_length=500)
    avatar_url: Optional[str] = Field(None, max_length=500)
    twitter_handle: Optional[str] = Field(None, max_length=100)
    telegram_username: Optional[str] = Field(None, max_length=100)
    website: Optional[str] = Field(None, max_length=200)


class UserResponse(UserBase):
    """Schema for user response."""
    id: uuid.UUID
    tokens_created: int
    total_trades: int
    total_volume: str
    created_at: datetime
    last_seen_at: Optional[datetime]


class TokenHolderResponse(BaseSchema):
    """Schema for token holder response."""
    holder_address: str
    balance: str
    percentage_owned: str
    total_bought: str
    total_sold: str
    realized_profit_loss: str
    first_buy_timestamp: Optional[datetime]
    last_transaction_timestamp: Optional[datetime]


class HoldersListResponse(BaseSchema):
    """Schema for token holders list."""
    token_address: str
    holders: List[TokenHolderResponse]
    total_holders: int


# Statistics schemas
class TokenStats(BaseSchema):
    """Schema for token statistics."""
    token_address: str
    current_price: str
    market_cap: str
    volume_24h: str
    volume_total: str
    price_change_24h: str
    price_change_percentage_24h: str
    holders_count: int
    transactions_count: int
    graduation_progress: str  # Percentage towards graduation
    eth_reserve: str


class PlatformStats(BaseSchema):
    """Schema for platform-wide statistics."""
    total_tokens: int
    total_volume: str
    total_transactions: int
    total_users: int
    graduated_tokens: int
    total_fees_collected: str
    volume_24h: str
    new_tokens_24h: int
    active_traders_24h: int


# WebSocket schemas
class WebSocketMessage(BaseSchema):
    """Schema for WebSocket messages."""
    type: str  # 'price_update', 'new_trade', 'new_token', etc.
    data: Dict[str, Any]
    timestamp: datetime


class PriceUpdateMessage(BaseSchema):
    """Schema for price update WebSocket message."""
    token_address: str
    price: str
    market_cap: str
    volume_24h: str
    price_change_24h: str
    timestamp: datetime


class TradeMessage(BaseSchema):
    """Schema for new trade WebSocket message."""
    token_address: str
    trade_type: str
    user_address: str
    eth_amount: str
    token_amount: str
    price_per_token: str
    tx_hash: str
    timestamp: datetime


# Error schemas
class ErrorResponse(BaseSchema):
    """Schema for error responses."""
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ValidationError(BaseSchema):
    """Schema for validation error responses."""
    error: str = "validation_error"
    message: str = "Request validation failed"
    details: List[Dict[str, str]]
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# API Response wrappers
class APIResponse(BaseSchema):
    """Generic API response wrapper."""
    success: bool = True
    data: Optional[Any] = None
    error: Optional[str] = None
    message: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class PaginationParams(BaseSchema):
    """Schema for pagination parameters."""
    page: int = Field(1, ge=1)
    limit: int = Field(50, ge=1, le=100)
    sort_by: Optional[str] = None
    sort_order: Optional[str] = Field("desc", pattern=r"^(asc|desc)$")


# Filter schemas
class TokenFilter(BaseSchema):
    """Schema for token filtering."""
    creator_address: Optional[str] = Field(None, pattern=r"^0x[a-fA-F0-9]{40}$")
    is_graduated: Optional[bool] = None
    min_market_cap: Optional[str] = None
    max_market_cap: Optional[str] = None
    min_volume: Optional[str] = None
    search: Optional[str] = Field(None, max_length=100)


class TransactionFilter(BaseSchema):
    """Schema for transaction filtering."""
    token_address: Optional[str] = Field(None, pattern=r"^0x[a-fA-F0-9]{40}$")
    user_address: Optional[str] = Field(None, pattern=r"^0x[a-fA-F0-9]{40}$")
    transaction_type: Optional[str] = Field(None, pattern=r"^(buy|sell)$")
    min_amount: Optional[str] = None
    max_amount: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
