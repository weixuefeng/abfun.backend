"""
Blockchain event listener for monitoring smart contract events.
Handles real-time synchronization of on-chain events with database.
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone
from decimal import Decimal
from web3 import Web3
# from web3.middleware import geth_poa_middleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from contextlib import asynccontextmanager
from hexbytes import HexBytes
from web3.datastructures import AttributeDict

from ..core.config import settings, CONTRACT_ABIS
from ..db.database import async_session_local
from ..models.models import Token, Transaction, EventLog, TokenHolder
from ..utils.web3_utils import Web3Client
from ..utils.database_utils import get_or_create_token

logger = logging.getLogger(__name__)


class BlockchainEventListener:
    """
    Monitors blockchain events and synchronizes them with the database.
    Handles TokenCreated, Buy, Sell, and TokenGraduated events.
    """
    
    def __init__(self):
        self.w3_client = Web3Client()
        self.is_running = False
        self.last_processed_block = None
        
        # Event handlers mapping
        self.event_handlers = {
            "TokenCreated": self._handle_token_created,
            "Buy": self._handle_buy_transaction,
            "Sell": self._handle_sell_transaction,
            "TokenGraduated": self._handle_token_graduated,
        }
    
    async def start(self):
        """Start the event listener."""
        if self.is_running:
            logger.warning("Event listener is already running")
            return
        
        self.is_running = True
        logger.info("Starting blockchain event listener")
        
        # Initialize starting block
        await self._initialize_starting_block()
        
        # Start the main listening loop
        await self._listen_for_events()
    
    async def stop(self):
        """Stop the event listener."""
        self.is_running = False
        logger.info("Stopping blockchain event listener")
    
    async def _initialize_starting_block(self):
        """Initialize the starting block for event listening."""
        async with async_session_local() as session:
            # Get the latest processed block from database
            result = await session.execute(
                select(EventLog.block_number).order_by(EventLog.block_number.desc()).limit(1)
            )
            last_block = result.scalar()
            
            if last_block:
                self.last_processed_block = last_block
                logger.info(f"Resuming from block {last_block}")
            else:
                # Start from current block if no previous events
                if settings.EVENT_START_BLOCK == "latest":
                    current_block = await self.w3_client.get_latest_block_number()
                    self.last_processed_block = current_block
                else:
                    self.last_processed_block = int(settings.EVENT_START_BLOCK)
                logger.info(f"Starting from block {self.last_processed_block}")
    
    async def _listen_for_events(self):
        """Main event listening loop."""
        while self.is_running:
            try:
                await self._process_new_blocks()
                await asyncio.sleep(settings.EVENT_POLLING_INTERVAL)
            except Exception as e:
                import traceback
                traceback.print_exc()
                logger.error(f"Error in event listening loop: {e}")
                await asyncio.sleep(10)  # Wait before retrying
    
    async def _process_new_blocks(self):
        """Process new blocks for events."""
        current_block = await self.w3_client.get_latest_block_number()
        if current_block <= self.last_processed_block:
            return
        
        # Process blocks in batches
        start_block = self.last_processed_block + 1
        end_block = min(start_block + settings.EVENT_BATCH_SIZE - 1, current_block)
        
        logger.info(f"Processing blocks {start_block} to {end_block}")
        
        # Get events for all contracts
        events = await self._fetch_events_for_range(start_block, end_block)
        logger.info(f"Fetched {len(events)} events from blocks {start_block} to {end_block}")
        # Process events
        await self._process_events(events)
        
        # Update last processed block
        self.last_processed_block = end_block
    
    async def _fetch_events_for_range(self, start_block: int, end_block: int) -> List[Dict]:
        """Fetch all relevant events for a block range."""
        all_events = []
        
        # Fetch events from TokenFactory
        factory_events = await self._fetch_contract_events(
            settings.TOKEN_FACTORY_ADDRESS,
            CONTRACT_ABIS["TokenFactory"],
            start_block,
            end_block
        )
        all_events.extend(factory_events)
        
        # Fetch events from BondingCurve
        curve_events = await self._fetch_contract_events(
            settings.BONDING_CURVE_ADDRESS,
            CONTRACT_ABIS["BondingCurve"],
            start_block,
            end_block
        )
        all_events.extend(curve_events)
        
        return all_events
    
    async def _fetch_contract_events(
        self, 
        contract_address: str, 
        abi: List[Dict], 
        start_block: int, 
        end_block: int
    ) -> List[Dict]:
        """Fetch events for a specific contract."""
        try:
            return await self.w3_client.get_contract_events(
                contract_address, abi, start_block, end_block
            )
        except Exception as e:
            logger.error(f"Error fetching events for {contract_address}: {e}")
            return []
    
    async def _process_events(self, events: List[Dict]):
        """Process a list of events."""
        async with async_session_local() as session:
            for event in events:
                try:
                    await self._process_single_event(session, event)
                except Exception as e:
                    import traceback
                    traceback.print_exc()
                    logger.error(f"Error processing event {event}: {e}")
                    # Log the failed event for later processing
                    await self._log_failed_event(session, event, str(e))
            
            await session.commit()
    
    def _convert_to_json_serializable(self, obj: Any) -> Any:
        """Convert Web3.py data structures to JSON-serializable format."""
        if isinstance(obj, AttributeDict):
            return {key: self._convert_to_json_serializable(value) for key, value in obj.items()}
        elif isinstance(obj, (HexBytes, bytes)):
            return obj.hex()
        elif isinstance(obj, list):
            return [self._convert_to_json_serializable(item) for item in obj]
        elif isinstance(obj, tuple):
            return [self._convert_to_json_serializable(item) for item in obj]
        elif isinstance(obj, dict):
            return {key: self._convert_to_json_serializable(value) for key, value in obj.items()}
        else:
            return obj
    
    async def _process_single_event(self, session: AsyncSession, event: Dict):
        """Process a single blockchain event."""
        event_name = event.get("event")
        
        # Check if event already processed
        existing_event = await session.execute(
            select(EventLog).where(
                EventLog.tx_hash == event["transactionHash"].hex(),
                EventLog.log_index == event["logIndex"]
            )
        )
        if existing_event.scalar():
            return  # Already processed
        
        # Convert event args to JSON-serializable format
        serializable_event_data = self._convert_to_json_serializable(event["args"])
        # Log the event
        event_log = EventLog(
            tx_hash=event["transactionHash"].hex(),
            log_index=event["logIndex"],
            block_number=event["blockNumber"],
            block_timestamp=datetime.fromtimestamp(
                (await self.w3_client.get_block(event["blockNumber"]))["timestamp"],
                tz=timezone.utc
            ),
            contract_address=event["address"],
            event_name=event_name,
            event_signature=event["event"],
            event_data=serializable_event_data,
            processed=False
        )
        session.add(event_log)
        
        # Handle the specific event
        handler = self.event_handlers.get(event_name)
        if handler:
            await handler(session, event, event_log)
            event_log.processed = True
            event_log.processed_at = datetime.utcnow()
        else:
            logger.warning(f"No handler for event {event_name}")
    
    async def _handle_token_created(self, session: AsyncSession, event: Dict, event_log: EventLog):
        """Handle TokenCreated event."""
        args = event["args"]
        
        # Get token info from the PumpToken contract
        token_info = await self.w3_client.get_token_info(args["token"])
        
        # Create token record
        token = Token(
            address=args["token"].lower(),
            name=args["name"],
            symbol=args["symbol"],
            description=args["description"] or token_info.get("description", ""),
            creator_address=args["creator"].lower(),
            deployer_address=settings.DEPLOYER_ADDRESS.lower(),
            image_url=args["imageUrl"],
            website=token_info.get("website", ""),
            twitter=token_info.get("twitter", ""),
            telegram=token_info.get("telegram", ""),
            total_supply=Decimal("1000000000000000000000000000"),  # 1B tokens with 18 decimals
            current_price=Decimal("0.0001"),  # Starting price
            created_block=event["blockNumber"],
            created_tx_hash=event["transactionHash"].hex(),
        )
        
        session.add(token)
        
        logger.info(f"Created token: {token.symbol} at {token.address}")
    
    async def _handle_buy_transaction(self, session: AsyncSession, event: Dict, event_log: EventLog):
        """Handle Buy event."""
        args = event["args"]
        
        # Get or create token
        token = await get_or_create_token(session, args["token"].lower())
        
        # Create transaction record
        transaction = Transaction(
            tx_hash=event["transactionHash"].hex(),
            block_number=event["blockNumber"],
            block_timestamp=event_log.block_timestamp,
            token_id=token.id,
            user_address=args["buyer"].lower(),
            transaction_type="buy",
            eth_amount=Decimal(str(args["ethAmount"])) / Decimal("1000000000000000000"),  # Convert from wei
            token_amount=Decimal(str(args["tokenAmount"])),
            price_per_token=Decimal(str(args["newPrice"])) / Decimal("1000000000000000000"),
            platform_fee=Decimal(str(args["ethAmount"])) * Decimal("0.01"),  # 1% fee
            new_price=Decimal(str(args["newPrice"])) / Decimal("1000000000000000000"),
        )
        session.add(transaction)
        
        # Update token stats
        token.current_price = transaction.new_price
        token.transactions_count += 1
        token.volume_total += transaction.eth_amount
        token.volume_24h += transaction.eth_amount  # This should be calculated properly
        
        # Update or create token holder
        await self._update_token_holder(
            session, token, args["buyer"].lower(), 
            args["tokenAmount"], "buy", event_log.block_timestamp
        )
        
        logger.info(f"Buy transaction: {args['buyer']} bought {args['tokenAmount']} {token.symbol}")
    
    async def _handle_sell_transaction(self, session: AsyncSession, event: Dict, event_log: EventLog):
        """Handle Sell event."""
        args = event["args"]
        
        # Get token
        result = await session.execute(
            select(Token).where(Token.address == args["token"].lower())
        )
        token = result.scalar()
        if not token:
            logger.error(f"Token not found for sell event: {args['token']}")
            return
        
        # Create transaction record
        transaction = Transaction(
            tx_hash=event["transactionHash"].hex(),
            block_number=event["blockNumber"],
            block_timestamp=event_log.block_timestamp,
            token_id=token.id,
            user_address=args["seller"].lower(),
            transaction_type="sell",
            eth_amount=Decimal(str(args["ethAmount"])) / Decimal("1000000000000000000"),
            token_amount=Decimal(str(args["tokenAmount"])),
            price_per_token=Decimal(str(args["newPrice"])) / Decimal("1000000000000000000"),
            platform_fee=Decimal(str(args["ethAmount"])) * Decimal("0.01"),
            new_price=Decimal(str(args["newPrice"])) / Decimal("1000000000000000000"),
        )
        session.add(transaction)
        
        # Update token stats
        token.current_price = transaction.new_price
        token.transactions_count += 1
        token.volume_total += transaction.eth_amount
        token.volume_24h += transaction.eth_amount
        
        # Update token holder
        await self._update_token_holder(
            session, token, args["seller"].lower(), 
            args["tokenAmount"], "sell", event_log.block_timestamp
        )
        
        logger.info(f"Sell transaction: {args['seller']} sold {args['tokenAmount']} {token.symbol}")
    
    async def _handle_token_graduated(self, session: AsyncSession, event: Dict, event_log: EventLog):
        """Handle TokenGraduated event."""
        args = event["args"]
        
        # Update token graduation status
        result = await session.execute(
            select(Token).where(Token.address == args["token"].lower())
        )
        token = result.scalar()
        if token:
            token.is_graduated = True
            token.graduation_timestamp = event_log.block_timestamp
            token.current_price = Decimal(str(args["finalPrice"])) / Decimal("1000000000000000000")
            
            logger.info(f"Token graduated: {token.symbol} at price {token.current_price}")
    
    async def _update_token_holder(
        self, 
        session: AsyncSession, 
        token: Token, 
        holder_address: str, 
        amount: int, 
        transaction_type: str, 
        timestamp: datetime
    ):
        """Update or create token holder record."""
        # Get existing holder or create new one
        result = await session.execute(
            select(TokenHolder).where(
                TokenHolder.token_id == token.id,
                TokenHolder.holder_address == holder_address
            )
        )
        holder = result.scalar()
        
        amount_decimal = Decimal(str(amount))
        
        if not holder:
            holder = TokenHolder(
                token_id=token.id,
                holder_address=holder_address,
                balance=amount_decimal if transaction_type == "buy" else 0,
                first_buy_timestamp=timestamp if transaction_type == "buy" else None,
                last_transaction_timestamp=timestamp
            )
            session.add(holder)
        else:
            if transaction_type == "buy":
                holder.balance += amount_decimal
                holder.total_bought += amount_decimal
                if not holder.first_buy_timestamp:
                    holder.first_buy_timestamp = timestamp
            else:  # sell
                holder.balance -= amount_decimal
                holder.total_sold += amount_decimal
            
            holder.last_transaction_timestamp = timestamp
        
        # Update percentage owned (this is approximate, should be calculated more precisely)
        if token.total_supply > 0:
            holder.percentage_owned = (holder.balance / token.total_supply) * 100
    
    async def _log_failed_event(self, session: AsyncSession, event: Dict, error_message: str):
        """Log a failed event for later processing."""
        # Convert event args to JSON-serializable format
        serializable_event_data = self._convert_to_json_serializable(event.get("args", {}))
        
        event_log = EventLog(
            tx_hash=event["transactionHash"].hex(),
            log_index=event["logIndex"],
            block_number=event["blockNumber"],
            block_timestamp=datetime.fromtimestamp(
                (await self.w3_client.get_block(event["blockNumber"]))["timestamp"],
                tz=timezone.utc
            ),
            contract_address=event["address"],
            event_name=event.get("event", "unknown"),
            event_signature=event["topics"][0].hex() if event.get("topics") else "",
            event_data=serializable_event_data,
            processed=False,
            error_message=error_message
        )
        session.add(event_log)


# Global event listener instance
event_listener = None


async def start_event_listener():
    """Start the blockchain event listener."""
    global event_listener
    if event_listener is None:
        event_listener = BlockchainEventListener()
    
    await event_listener.start()


async def stop_event_listener():
    """Stop the blockchain event listener."""
    global event_listener
    if event_listener:
        await event_listener.stop()


@asynccontextmanager
async def get_event_listener():
    """Context manager to get the event listener."""
    global event_listener
    if event_listener is None:
        event_listener = BlockchainEventListener()
    
    yield event_listener
