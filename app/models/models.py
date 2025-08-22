"""
Database models for Pump X Layer platform.
Defines all SQLAlchemy models for tokens, transactions, users, and events.
"""

from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Numeric, Index, ForeignKey, BigInteger
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import uuid

from ..db.database import Base


class Token(Base):
    """Model for meme tokens created on the platform."""
    
    __tablename__ = "tokens"
    
    # Primary fields
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    address = Column(String(42), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    symbol = Column(String(20), nullable=False)
    description = Column(Text)
    
    # Creator information
    creator_address = Column(String(42), nullable=False, index=True)
    deployer_address = Column(String(42), nullable=False)
    
    # Metadata
    image_url = Column(String(500))
    website = Column(String(200))
    twitter = Column(String(200))
    telegram = Column(String(200))
    
    # Token economics
    total_supply = Column(Numeric(precision=78, scale=0), default=0)  # Support very large numbers
    current_price = Column(Numeric(precision=36, scale=18), default=0)
    market_cap = Column(Numeric(precision=36, scale=18), default=0)
    
    # Bonding curve data
    current_supply = Column(Numeric(precision=78, scale=0), default=0)
    eth_reserve = Column(Numeric(precision=36, scale=18), default=0)
    is_graduated = Column(Boolean, default=False)
    graduation_timestamp = Column(DateTime(timezone=True))
    
    # Platform data
    holders_count = Column(Integer, default=0)
    transactions_count = Column(Integer, default=0)
    volume_24h = Column(Numeric(precision=36, scale=18), default=0)
    volume_total = Column(Numeric(precision=36, scale=18), default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Block information
    created_block = Column(BigInteger)
    created_tx_hash = Column(String(66))
    
    # Relationships
    transactions = relationship("Transaction", back_populates="token")
    price_history = relationship("PriceHistory", back_populates="token")
    token_holders = relationship("TokenHolder", back_populates="token")
    
    # Indexes
    __table_args__ = (
        Index('idx_tokens_creator', 'creator_address'),
        Index('idx_tokens_created_at', 'created_at'),
        Index('idx_tokens_market_cap', 'market_cap'),
        Index('idx_tokens_volume', 'volume_24h'),
    )
    
    def __repr__(self):
        return f"<Token(address={self.address}, symbol={self.symbol})>"


class Transaction(Base):
    """Model for buy/sell transactions on bonding curves."""
    
    __tablename__ = "transactions"
    
    # Primary fields
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tx_hash = Column(String(66), unique=True, nullable=False, index=True)
    block_number = Column(BigInteger, nullable=False)
    block_timestamp = Column(DateTime(timezone=True), nullable=False)
    
    # Transaction details
    token_id = Column(UUID(as_uuid=True), ForeignKey('tokens.id'), nullable=False)
    user_address = Column(String(42), nullable=False, index=True)
    transaction_type = Column(String(4), nullable=False)  # 'buy' or 'sell'
    
    # Amounts
    eth_amount = Column(Numeric(precision=36, scale=18), nullable=False)
    token_amount = Column(Numeric(precision=78, scale=0), nullable=False)
    price_per_token = Column(Numeric(precision=36, scale=18), nullable=False)
    
    # Fees
    platform_fee = Column(Numeric(precision=36, scale=18), default=0)
    gas_fee = Column(Numeric(precision=36, scale=18))
    
    # State after transaction
    new_price = Column(Numeric(precision=36, scale=18))
    new_supply = Column(Numeric(precision=78, scale=0))
    new_eth_reserve = Column(Numeric(precision=36, scale=18))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    token = relationship("Token", back_populates="transactions")
    
    # Indexes
    __table_args__ = (
        Index('idx_transactions_token_user', 'token_id', 'user_address'),
        Index('idx_transactions_type', 'transaction_type'),
        Index('idx_transactions_timestamp', 'block_timestamp'),
        Index('idx_transactions_token_timestamp', 'token_id', 'block_timestamp'),
    )
    
    def __repr__(self):
        return f"<Transaction(hash={self.tx_hash}, type={self.transaction_type})>"


class PriceHistory(Base):
    """Model for tracking token price over time."""
    
    __tablename__ = "price_history"
    
    # Primary fields
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    token_id = Column(UUID(as_uuid=True), ForeignKey('tokens.id'), nullable=False)
    
    # Price data
    price = Column(Numeric(precision=36, scale=18), nullable=False)
    market_cap = Column(Numeric(precision=36, scale=18))
    volume = Column(Numeric(precision=36, scale=18), default=0)
    supply = Column(Numeric(precision=78, scale=0))
    
    # Time interval (1m, 5m, 1h, 1d, etc.)
    interval = Column(String(10), nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    
    # OHLCV data for charting
    open_price = Column(Numeric(precision=36, scale=18))
    high_price = Column(Numeric(precision=36, scale=18))
    low_price = Column(Numeric(precision=36, scale=18))
    close_price = Column(Numeric(precision=36, scale=18))
    
    # Relationships
    token = relationship("Token", back_populates="price_history")
    
    # Indexes
    __table_args__ = (
        Index('idx_price_history_token_interval', 'token_id', 'interval', 'timestamp'),
        Index('idx_price_history_timestamp', 'timestamp'),
    )


class TokenHolder(Base):
    """Model for tracking token holders and their balances."""
    
    __tablename__ = "token_holders"
    
    # Primary fields
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    token_id = Column(UUID(as_uuid=True), ForeignKey('tokens.id'), nullable=False)
    holder_address = Column(String(42), nullable=False, index=True)
    
    # Balance information
    balance = Column(Numeric(precision=78, scale=0), default=0)
    percentage_owned = Column(Numeric(precision=10, scale=6), default=0)
    
    # Stats
    total_bought = Column(Numeric(precision=78, scale=0), default=0)
    total_sold = Column(Numeric(precision=78, scale=0), default=0)
    first_buy_timestamp = Column(DateTime(timezone=True))
    last_transaction_timestamp = Column(DateTime(timezone=True))
    
    # Realized PnL
    realized_profit_loss = Column(Numeric(precision=36, scale=18), default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    token = relationship("Token", back_populates="token_holders")
    
    # Constraints
    __table_args__ = (
        Index('idx_token_holders_unique', 'token_id', 'holder_address', unique=True),
        Index('idx_token_holders_balance', 'balance'),
    )


class EventLog(Base):
    """Model for storing blockchain events."""
    
    __tablename__ = "event_logs"
    
    # Primary fields
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tx_hash = Column(String(66), nullable=False, index=True)
    log_index = Column(Integer, nullable=False)
    block_number = Column(BigInteger, nullable=False, index=True)
    block_timestamp = Column(DateTime(timezone=True), nullable=False)
    
    # Event details
    contract_address = Column(String(42), nullable=False, index=True)
    event_name = Column(String(50), nullable=False)
    event_signature = Column(String(66), nullable=False)
    
    # Event data (stored as JSON)
    event_data = Column(JSON)
    
    # Processing status
    processed = Column(Boolean, default=False)
    processed_at = Column(DateTime(timezone=True))
    error_message = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Indexes
    __table_args__ = (
        Index('idx_event_logs_contract_event', 'contract_address', 'event_name'),
        Index('idx_event_logs_processed', 'processed'),
        Index('idx_event_logs_block_timestamp', 'block_timestamp'),
        Index('idx_event_logs_unique', 'tx_hash', 'log_index', unique=True),
    )


class User(Base):
    """Model for platform users (optional - for future features)."""
    
    __tablename__ = "users"
    
    # Primary fields
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    address = Column(String(42), unique=True, nullable=False, index=True)
    
    # Profile information
    username = Column(String(50), unique=True)
    bio = Column(Text)
    avatar_url = Column(String(500))
    
    # Social links
    twitter_handle = Column(String(100))
    telegram_username = Column(String(100))
    website = Column(String(200))
    
    # Stats
    tokens_created = Column(Integer, default=0)
    total_trades = Column(Integer, default=0)
    total_volume = Column(Numeric(precision=36, scale=18), default=0)
    
    # Settings
    email_notifications = Column(Boolean, default=False)
    push_notifications = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_seen_at = Column(DateTime(timezone=True))


class SystemMetrics(Base):
    """Model for storing system-wide metrics and statistics."""
    
    __tablename__ = "system_metrics"
    
    # Primary fields
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    metric_name = Column(String(100), nullable=False)
    metric_value = Column(Numeric(precision=36, scale=18), nullable=False)
    
    # Metadata
    description = Column(Text)
    unit = Column(String(20))  # 'ETH', 'USD', 'count', 'percentage', etc.
    
    # Time data
    period = Column(String(20))  # 'all_time', '24h', '7d', '30d'
    timestamp = Column(DateTime(timezone=True), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Indexes
    __table_args__ = (
        Index('idx_system_metrics_name_period', 'metric_name', 'period', 'timestamp'),
    )
