"""
Web3 utility functions for blockchain interactions.
Handles connection to OKX X Layer and smart contract interactions.
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Tuple
from decimal import Decimal
from web3 import Web3, AsyncWeb3
# from web3.middleware import construct_sign_and_send_raw_middleware
try:
    from web3.middleware import geth_poa_middleware
except ImportError:
    # For newer versions of web3.py
    from web3.middleware import ExtraDataToPOAMiddleware
from web3.middleware import ExtraDataToPOAMiddleware
from web3.exceptions import ContractLogicError, TransactionNotFound
from eth_account import Account
from hexbytes import HexBytes

from ..core.config import settings, CONTRACT_ABIS

logger = logging.getLogger(__name__)


class Web3Client:
    """
    Web3 client for interacting with OKX X Layer blockchain.
    Handles contract calls, event fetching, and transaction management.
    """
    
    def __init__(self):
        logger.info("Initializing Web3 client... {}")
        logger.info(f"RPC URL: {settings.rpc_url}")
        self.w3 = Web3(Web3.HTTPProvider(settings.rpc_url))
        
        # Add POA middleware for OKX X Layer compatibility
        # TODO: Re-enable when web3.py POA middleware is compatible
        self.w3.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0)
        
        # Initialize contracts
        self._initialize_contracts()
        
        # Set up account if private key is provided
        if settings.SERVER_PRIVATE_KEY:
            self.account = Account.from_key(settings.SERVER_PRIVATE_KEY)
            logger.info(f"Initialized Web3 client with account: {self.account.address}")
        else:
            self.account = None
            logger.warning("No server private key provided")
    
    def _initialize_contracts(self):
        """Initialize smart contract instances."""
        try:
            self.token_factory = self.w3.eth.contract(
                address=Web3.to_checksum_address(settings.TOKEN_FACTORY_ADDRESS),
                abi=CONTRACT_ABIS["TokenFactory"]
            )
            
            self.bonding_curve = self.w3.eth.contract(
                address=Web3.to_checksum_address(settings.BONDING_CURVE_ADDRESS),
                abi=CONTRACT_ABIS["BondingCurve"]
            )
            
            logger.info("Smart contracts initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize contracts: {e}")
            self.token_factory = None
            self.bonding_curve = None
    
    async def get_latest_block_number(self) -> int:
        """Get the latest block number."""
        try:
            return await asyncio.to_thread(lambda: self.w3.eth.block_number)
        except Exception as e:
            logger.error(f"Failed to get latest block number: {e}")
            raise
    
    async def get_block(self, block_number: int) -> Dict:
        """Get block information."""
        try:
            return await asyncio.to_thread(
                lambda: self.w3.eth.get_block(block_number)
            )
        except Exception as e:
            logger.error(f"Failed to get block {block_number}: {e}")
            raise
    
    async def get_transaction_receipt(self, tx_hash: str) -> Dict:
        """Get transaction receipt."""
        try:
            return await asyncio.to_thread(
                lambda: self.w3.eth.get_transaction_receipt(tx_hash)
            )
        except TransactionNotFound:
            return None
        except Exception as e:
            logger.error(f"Failed to get transaction receipt {tx_hash}: {e}")
            raise
    
    async def get_contract_events(
        self, 
        contract_address: str, 
        abi: List[Dict], 
        start_block: int, 
        end_block: int
    ) -> List[Dict]:
        """Fetch contract events for a block range."""
        try:
            contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(contract_address),
                abi=abi
            )
            # Get all events from the contract
            events = []
            for event_name in [item['name'] for item in abi if item.get('type') == 'event']:
                event_filter = getattr(contract.events, event_name).create_filter(
                    from_block=start_block,
                    to_block=end_block
                )
                
                event_logs = event_filter.get_all_entries()
                events.extend(event_logs)
            
            return events
            
        except Exception as e:
            logger.error(f"Failed to fetch events for {contract_address}: {e}")
            return []
    
    async def get_token_info(self, token_address: str) -> Dict:
        """Get token information from PumpToken contract."""
        try:
            token_contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(token_address),
                abi=CONTRACT_ABIS["PumpToken"]
            )
            
            # Call getTokenInfo function
            token_info = await asyncio.to_thread(
                token_contract.functions.getTokenInfo().call
            )
            
            return {
                "creator": token_info[0],
                "creation_time": token_info[1],
                "graduated": token_info[2],
                "description": token_info[3],
                "image_url": token_info[4],
                "website": token_info[5],
                "twitter": token_info[6],
                "telegram": token_info[7],
            }
            
        except Exception as e:
            logger.error(f"Failed to get token info for {token_address}: {e}")
            return {}
    
    async def get_token_balance(self, token_address: str, holder_address: str) -> int:
        """Get token balance for a holder."""
        try:
            token_contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(token_address),
                abi=CONTRACT_ABIS["PumpToken"]
            )
            
            balance = await asyncio.to_thread(
                token_contract.functions.balanceOf(
                    Web3.to_checksum_address(holder_address)
                ).call
            )
            
            return balance
            
        except Exception as e:
            logger.error(f"Failed to get token balance: {e}")
            return 0
    
    async def get_current_price(self, token_address: str) -> Decimal:
        """Get current price from bonding curve."""
        try:
            if not self.bonding_curve:
                raise ValueError("Bonding curve contract not initialized")
            
            price_wei = await asyncio.to_thread(
                self.bonding_curve.functions.getCurrentPrice(
                    Web3.to_checksum_address(token_address)
                ).call
            )
            
            # Convert from wei to ETH
            return Decimal(str(price_wei)) / Decimal("1000000000000000000")
            
        except Exception as e:
            logger.error(f"Failed to get current price for {token_address}: {e}")
            return Decimal("0")
    
    async def calculate_buy_return(self, token_address: str, eth_amount: Decimal) -> int:
        """Calculate tokens returned for ETH amount."""
        try:
            if not self.bonding_curve:
                raise ValueError("Bonding curve contract not initialized")
            
            eth_amount_wei = int(eth_amount * Decimal("1000000000000000000"))
            
            tokens = await asyncio.to_thread(
                self.bonding_curve.functions.calculateBuyReturn(
                    Web3.to_checksum_address(token_address),
                    eth_amount_wei
                ).call
            )
            
            return tokens
            
        except Exception as e:
            logger.error(f"Failed to calculate buy return: {e}")
            return 0
    
    async def calculate_sell_return(self, token_address: str, token_amount: int) -> Decimal:
        """Calculate ETH returned for token amount."""
        try:
            if not self.bonding_curve:
                raise ValueError("Bonding curve contract not initialized")
            
            eth_wei = await asyncio.to_thread(
                self.bonding_curve.functions.calculateSellReturn(
                    Web3.to_checksum_address(token_address),
                    token_amount
                ).call
            )
            
            return Decimal(str(eth_wei)) / Decimal("1000000000000000000")
            
        except Exception as e:
            logger.error(f"Failed to calculate sell return: {e}")
            return Decimal("0")
    
    async def get_bonding_curve_config(self, token_address: str) -> Dict:
        """Get bonding curve configuration for a token."""
        try:
            if not self.bonding_curve:
                raise ValueError("Bonding curve contract not initialized")
            
            config = await asyncio.to_thread(
                self.bonding_curve.functions.getCurveConfig(
                    Web3.to_checksum_address(token_address)
                ).call
            )
            
            return {
                "is_active": config[0],
                "is_graduated": config[1],
                "current_supply": config[2],
                "eth_reserve": Decimal(str(config[3])) / Decimal("1000000000000000000"),
                "base_price": Decimal(str(config[4])) / Decimal("1000000000000000000"),
            }
            
        except Exception as e:
            logger.error(f"Failed to get curve config for {token_address}: {e}")
            return {}
    
    async def estimate_gas(self, transaction: Dict) -> int:
        """Estimate gas for a transaction."""
        try:
            gas_estimate = await asyncio.to_thread(
                lambda: self.w3.eth.estimate_gas(transaction)
            )
            
            # Add 20% buffer
            return int(gas_estimate * 1.2)
            
        except Exception as e:
            logger.error(f"Failed to estimate gas: {e}")
            return 200000  # Default gas limit
    
    async def get_gas_price(self) -> int:
        """Get current gas price."""
        try:
            return await asyncio.to_thread(lambda: self.w3.eth.gas_price)
        except Exception as e:
            logger.error(f"Failed to get gas price: {e}")
            return 20000000000  # Default 20 Gwei
    
    async def send_transaction(self, transaction: Dict) -> str:
        """Send a transaction to the blockchain."""
        try:
            if not self.account:
                raise ValueError("No account configured for sending transactions")
            
            # Set nonce if not provided
            if 'nonce' not in transaction:
                transaction['nonce'] = await asyncio.to_thread(
                    lambda: self.w3.eth.get_transaction_count(self.account.address)
                )
            
            # Set gas price if not provided
            if 'gasPrice' not in transaction:
                transaction['gasPrice'] = await self.get_gas_price()
            
            # Estimate gas if not provided
            if 'gas' not in transaction:
                transaction['gas'] = await self.estimate_gas(transaction)
            
            # Sign transaction
            signed_txn = self.account.sign_transaction(transaction)
            
            # Send transaction
            tx_hash = await asyncio.to_thread(
                lambda: self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            )
            
            return tx_hash.hex()
            
        except Exception as e:
            logger.error(f"Failed to send transaction: {e}")
            raise
    
    async def wait_for_transaction_receipt(self, tx_hash: str, timeout: int = 60) -> Dict:
        """Wait for transaction confirmation."""
        try:
            receipt = await asyncio.to_thread(
                lambda: self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=timeout)
            )
            
            return receipt
            
        except Exception as e:
            logger.error(f"Failed to wait for transaction receipt {tx_hash}: {e}")
            raise
    
    def is_connected(self) -> bool:
        """Check if connected to the blockchain."""
        try:
            return self.w3.is_connected()
        except Exception:
            return False
    
    def get_chain_id(self) -> int:
        """Get the current chain ID."""
        try:
            return self.w3.eth.chain_id
        except Exception as e:
            logger.error(f"Failed to get chain ID: {e}")
            return settings.chain_id


# Utility functions
async def wei_to_eth(wei_amount: int) -> Decimal:
    """Convert wei to ETH."""
    return Decimal(str(wei_amount)) / Decimal("1000000000000000000")


async def eth_to_wei(eth_amount: Decimal) -> int:
    """Convert ETH to wei."""
    return int(eth_amount * Decimal("1000000000000000000"))


async def validate_address(address: str) -> bool:
    """Validate Ethereum address format."""
    try:
        Web3.to_checksum_address(address)
        return True
    except ValueError:
        return False


async def validate_transaction_hash(tx_hash: str) -> bool:
    """Validate transaction hash format."""
    try:
        return len(tx_hash) == 66 and tx_hash.startswith('0x')
    except (TypeError, AttributeError):
        return False


# Global Web3 client instance
w3_client = None


def get_web3_client() -> Web3Client:
    """Get the global Web3 client instance."""
    global w3_client
    if w3_client is None:
        w3_client = Web3Client()
    return w3_client
