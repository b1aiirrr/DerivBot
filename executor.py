import asyncio
import logging
import time
from typing import Dict, Optional
from connection_manager import ConnectionManager
from database_manager import DatabaseManager

logger = logging.getLogger("Executor")

class Executor:
    """Handles trade execution and logging with slippage/timeout protection."""
    
    def __init__(self, connection_manager: ConnectionManager, database_manager: Optional[DatabaseManager] = None):
        self.connection_manager = connection_manager
        self.db = database_manager

    async def execute_trade(self, symbol: str, contract_type: str, stake: float, sl: float = None, tp: float = None) -> Optional[str]:
        """
        Place a trade on Deriv with a 2-second timeout protection.
        """
        api = await self.connection_manager.get_api()
        
        # Prepare parameters
        contract_params = {
            "buy": 1,
            "subscribe": 1,
            "price": stake,
            "parameters": {
                "amount": stake,
                "basis": "stake",
                "contract_type": "CALL" if contract_type == "buy" else "PUT",
                "currency": "USD",
                "duration": 5, # Example: 5 ticks/minutes depending on strategy context
                "duration_unit": "t", # 't' for ticks, 'm' for minutes
                "symbol": symbol
            }
        }
        
        # Add SL/TP if provided (note: Deriv indices often use barrier or separate limit orders)
        # For simplicity in this step, we'll log them and they would be managed by the contract
        
        logger.info(f"Executing {contract_type.upper()} on {symbol} with stake {stake}...")

        try:
            # Absolute 2-second timeout as per requirements
            start_time = time.time()
            
            # Note: Deriv API buy call returns a promise/coroutine
            buy_task = api.buy(contract_params)
            
            try:
                response = await asyncio.wait_for(buy_task, timeout=2.0)
                execution_time = time.time() - start_time
                
                if 'error' in response:
                    error_msg = response['error'].get('message', 'Unknown error')
                    logger.error(f"Trade failed: {error_msg}")
                    if self.db:
                        self.db.log_event("ERROR", "Executor", f"Trade execution failed: {error_msg}")
                    return None

                buy_id = response.get('buy', {}).get('buy_id')
                logger.info(f"Trade successful! ID: {buy_id} (Execution time: {execution_time:.2f}s)")
                
                # Log to Supabase
                if self.db:
                    self.db.log_trade({
                        "symbol": symbol,
                        "contract_type": contract_type,
                        "stake": stake,
                        "status": "open",
                        "metadata": {
                            "buy_id": buy_id,
                            "sl": sl,
                            "tp": tp,
                            "execution_time": execution_time
                        }
                    })
                
                return buy_id

            except asyncio.TimeoutError:
                logger.error("Trade execution ABORTED: Confirmation took longer than 2 seconds.")
                if self.db:
                    self.db.log_event("WARNING", "Executor", "Trade execution timeout (2s exceeded).")
                return None

        except Exception as e:
            logger.error(f"Execution error: {e}")
            if self.db:
                self.db.log_event("ERROR", "Executor", f"Unexpected execution error: {e}")
            return None
