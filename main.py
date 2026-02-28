import asyncio
import os
import logging
from dotenv import load_dotenv

from connection_manager import ConnectionManager
from database_manager import DatabaseManager
from signal_engine import SignalEngine
from risk_manager import RiskManager
from executor import Executor

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("DerivBot")

# Configuration from .env
API_TOKEN = os.getenv("DERIV_API_TOKEN")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
SYMBOL = os.getenv("TRADING_SYMBOL", "R_100")
INTERVAL = int(os.getenv("TRADING_INTERVAL", "60"))

async def run_bot():
    if not all([API_TOKEN, SUPABASE_URL, SUPABASE_KEY]):
        logger.error("Missing credentials! Ensure DERIV_API_TOKEN, SUPABASE_URL, and SUPABASE_KEY are set.")
        return

    # 1. Initialize Managers
    db = DatabaseManager(SUPABASE_URL, SUPABASE_KEY)
    conn = ConnectionManager(API_TOKEN)
    risk = RiskManager(risk_per_trade=0.01) # 1% risk
    executor = Executor(conn, db)
    engine = SignalEngine(conn, symbol=SYMBOL, interval=INTERVAL)

    # 2. Logic to handle signals
    async def on_signal_received(direction, bounds):
        logger.info(f"Main processing signal: {direction} with bounds {bounds}")
        
        # A. Check execution permissions (consecutive losses breaker)
        if not risk.check_execution_allowed():
            return

        # B. Check Drawdown Kill Switch
        api = await conn.get_api()
        balance_data = await api.balance()
        current_balance = float(balance_data.get('balance', {}).get('balance', 0))
        
        if risk.daily_start_balance == 0:
            risk.set_start_balance(current_balance)
            
        if risk.check_kill_switch(current_balance):
            logger.critical("Kill Switch triggered. Stopping bot.")
            engine.stop()
            await conn.close()
            return

        # C. Calculate Stake
        stake = risk.calculate_stake(current_balance)
        
        # D. Execute Trade
        buy_id = await executor.execute_trade(
            symbol=SYMBOL,
            contract_type=direction,
            stake=stake,
            sl=bounds.get('stop_loss'),
            tp=bounds.get('take_profit')
        )
        
        if buy_id:
            # Note: Result would typically come from a proposal or stream update
            # For now, we assume execution implies starting the tracking
            logger.info(f"Trade {buy_id} is now being tracked.")
            # risk.record_trade_result(is_win=True/False) # This would be called by a separate monitor
        else:
            logger.error("Trade execution failed or timed out.")

    # Register callback
    engine.on_signal(on_signal_received)

    # 3. Start Connection and Engine
    logger.info("Initializing 360-degree Trading Bot...")
    db.log_event("INFO", "Main", f"Bot started for {SYMBOL}")

    try:
        await asyncio.gather(
            conn.connect(),
            engine.start()
        )
    except Exception as e:
        logger.error(f"Critical system error: {e}")
        db.log_event("ERROR", "Main", f"Critical error: {e}")
    finally:
        await conn.close()
        logger.info("Bot shut down.")

if __name__ == "__main__":
    try:
        asyncio.run(run_bot())
    except KeyboardInterrupt:
        logger.info("Stopped by user.")
