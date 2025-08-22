"""
WebSocket endpoints for real-time updates.
Handles live price feeds and trading notifications.
"""

import json
import logging
import asyncio
from typing import Dict, Set
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from datetime import datetime

logger = logging.getLogger(__name__)
router = APIRouter()


class ConnectionManager:
    """Manages WebSocket connections for real-time updates."""
    
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
        self.token_subscribers: Dict[str, Set[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket):
        """Accept a new WebSocket connection."""
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"New WebSocket connection: {websocket.client}")
    
    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection."""
        self.active_connections.discard(websocket)
        
        # Remove from token subscriptions
        for token_address, subscribers in self.token_subscribers.items():
            subscribers.discard(websocket)
        
        logger.info(f"WebSocket disconnected: {websocket.client}")
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        """Send a message to a specific WebSocket."""
        try:
            await websocket.send_text(message)
        except Exception as e:
            logger.error(f"Error sending message to {websocket.client}: {e}")
            self.disconnect(websocket)
    
    async def broadcast(self, message: str):
        """Broadcast a message to all connected clients."""
        if not self.active_connections:
            return
        
        disconnected = set()
        for connection in self.active_connections.copy():
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"Error broadcasting to {connection.client}: {e}")
                disconnected.add(connection)
        
        # Clean up disconnected connections
        for connection in disconnected:
            self.disconnect(connection)
    
    async def broadcast_to_token_subscribers(self, token_address: str, message: str):
        """Broadcast a message to subscribers of a specific token."""
        subscribers = self.token_subscribers.get(token_address.lower(), set())
        
        if not subscribers:
            return
        
        disconnected = set()
        for connection in subscribers.copy():
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"Error sending to token subscriber {connection.client}: {e}")
                disconnected.add(connection)
        
        # Clean up disconnected connections
        for connection in disconnected:
            subscribers.discard(connection)
    
    def subscribe_to_token(self, token_address: str, websocket: WebSocket):
        """Subscribe a WebSocket to token-specific updates."""
        token_address = token_address.lower()
        if token_address not in self.token_subscribers:
            self.token_subscribers[token_address] = set()
        
        self.token_subscribers[token_address].add(websocket)
        logger.info(f"Client {websocket.client} subscribed to token {token_address}")
    
    def unsubscribe_from_token(self, token_address: str, websocket: WebSocket):
        """Unsubscribe a WebSocket from token-specific updates."""
        token_address = token_address.lower()
        if token_address in self.token_subscribers:
            self.token_subscribers[token_address].discard(websocket)
    
    def get_stats(self) -> Dict:
        """Get connection statistics."""
        return {
            "total_connections": len(self.active_connections),
            "token_subscriptions": {
                token: len(subscribers) 
                for token, subscribers in self.token_subscribers.items()
            }
        }


# Global connection manager
manager = ConnectionManager()


@router.websocket("/live")
async def websocket_endpoint(websocket: WebSocket):
    """Main WebSocket endpoint for live updates."""
    await manager.connect(websocket)
    
    try:
        # Send welcome message
        welcome_message = {
            "type": "welcome",
            "message": "Connected to Pump X Layer live updates",
            "timestamp": datetime.utcnow().isoformat(),
            "commands": [
                "subscribe:token_address - Subscribe to token updates",
                "unsubscribe:token_address - Unsubscribe from token updates",
                "ping - Ping the server"
            ]
        }
        await manager.send_personal_message(json.dumps(welcome_message), websocket)
        
        while True:
            # Receive messages from client
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data) if data.startswith('{') else {"command": data}
                command = message.get("command", "")
                
                if command.startswith("subscribe:"):
                    token_address = command.split(":", 1)[1]
                    manager.subscribe_to_token(token_address, websocket)
                    
                    response = {
                        "type": "subscription_success",
                        "token_address": token_address,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    await manager.send_personal_message(json.dumps(response), websocket)
                
                elif command.startswith("unsubscribe:"):
                    token_address = command.split(":", 1)[1]
                    manager.unsubscribe_from_token(token_address, websocket)
                    
                    response = {
                        "type": "unsubscription_success", 
                        "token_address": token_address,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    await manager.send_personal_message(json.dumps(response), websocket)
                
                elif command == "ping":
                    response = {
                        "type": "pong",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    await manager.send_personal_message(json.dumps(response), websocket)
                
                else:
                    response = {
                        "type": "error",
                        "message": f"Unknown command: {command}",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    await manager.send_personal_message(json.dumps(response), websocket)
                    
            except json.JSONDecodeError:
                error_response = {
                    "type": "error",
                    "message": "Invalid JSON format",
                    "timestamp": datetime.utcnow().isoformat()
                }
                await manager.send_personal_message(json.dumps(error_response), websocket)
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)


# Functions to be called by other services to send updates
async def broadcast_price_update(token_address: str, price_data: Dict):
    """Broadcast price update to relevant subscribers."""
    message = {
        "type": "price_update",
        "token_address": token_address,
        "data": price_data,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    await manager.broadcast_to_token_subscribers(
        token_address, 
        json.dumps(message)
    )


async def broadcast_new_trade(token_address: str, trade_data: Dict):
    """Broadcast new trade to relevant subscribers."""
    message = {
        "type": "new_trade",
        "token_address": token_address,
        "data": trade_data,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    await manager.broadcast_to_token_subscribers(
        token_address,
        json.dumps(message)
    )


async def broadcast_new_token(token_data: Dict):
    """Broadcast new token creation to all subscribers."""
    message = {
        "type": "new_token",
        "data": token_data,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    await manager.broadcast(json.dumps(message))


async def broadcast_token_graduation(token_address: str, graduation_data: Dict):
    """Broadcast token graduation to relevant subscribers."""
    message = {
        "type": "token_graduation",
        "token_address": token_address,
        "data": graduation_data,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    await manager.broadcast_to_token_subscribers(
        token_address,
        json.dumps(message)
    )


@router.get("/stats")
async def get_websocket_stats():
    """Get WebSocket connection statistics."""
    return {
        "success": True,
        "data": manager.get_stats(),
        "timestamp": datetime.utcnow().isoformat()
    }
