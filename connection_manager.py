import asyncio
import json
import logging
import time
from typing import Optional, Callable, Any
import websockets
from deriv_api import DerivAPI

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("ConnectionManager")

class ConnectionManager:
    def __init__(self, api_token: str, app_id: int = 1089):
        self.api_token = api_token
        self.app_id = app_id
        self.ws_url = f"wss://ws.binaryws.com/websockets/v3?app_id={self.app_id}"
        self.api: Optional[DerivAPI] = None
        self.ws: Optional[websockets.WebSocketClientProtocol] = None
        self.is_connected = False
        self.reconnect_delay = 1  # Initial delay in seconds
        self.max_reconnect_delay = 60
        self._on_connect_callbacks = []

    def on_connect(self, callback: Callable[[], Any]):
        """Register a callback to be called when connection is established."""
        self._on_connect_callbacks.append(callback)

    async def connect(self):
        """Establish a resilient WebSocket connection with exponential backoff."""
        while True:
            try:
                logger.info(f"Connecting to Deriv API (App ID: {self.app_id})...")
                self.ws = await websockets.connect(self.ws_url)
                self.api = DerivAPI(connection=self.ws)
                
                # Authorize
                logger.info("Authorizing...")
                authorize = await self.api.authorize(self.api_token)
                logger.info(f"Authorized as: {authorize.get('authorize', {}).get('email')}")
                
                self.is_connected = True
                self.reconnect_delay = 1  # Reset delay on successful connection
                
                # Trigger callbacks
                for callback in self._on_connect_callbacks:
                    if asyncio.iscoroutinefunction(callback):
                        await callback()
                    else:
                        callback()

                # Keep connection alive and monitor
                await self._monitor_connection()
                
            except Exception as e:
                self.is_connected = False
                logger.error(f"Connection error: {e}")
                logger.info(f"Reconnecting in {self.reconnect_delay} seconds...")
                await asyncio.sleep(self.reconnect_delay)
                self.reconnect_delay = min(self.reconnect_delay * 2, self.max_reconnect_delay)

    async def _monitor_connection(self):
        """Monitor the connection and handle drops."""
        try:
            while self.is_connected:
                # Send a ping or check if ws is still open
                if self.ws.closed:
                    raise websockets.ConnectionClosed(None, None)
                await asyncio.sleep(10)
        except websockets.ConnectionClosed:
            logger.warning("WebSocket connection closed.")
        except Exception as e:
            logger.error(f"Error monitoring connection: {e}")
        finally:
            self.is_connected = False

    async def get_api(self) -> DerivAPI:
        """Get the active DerivAPI instance, waiting if necessary."""
        while not self.is_connected or self.api is None:
            await asyncio.sleep(0.5)
        return self.api

    async def close(self):
        """Close the connection."""
        self.is_connected = False
        if self.ws:
            await self.ws.close()
            logger.info("Connection closed.")

if __name__ == "__main__":
    # Example usage (would require a token)
    import os
    from dotenv import load_dotenv
    load_dotenv()
    
    TOKEN = os.getenv("DERIV_API_TOKEN", "your_token_here")
    
    async def main():
        manager = ConnectionManager(api_token=TOKEN)
        
        async def on_connected():
            logger.info("Bot is ready to trade!")
            api = await manager.get_api()
            # Example: Fetch account balance
            balance = await api.balance()
            logger.info(f"Current Balance: {balance.get('balance', {}).get('balance')}")

        manager.on_connect(on_connected)
        await manager.connect()

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
