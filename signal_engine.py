import asyncio
import logging
import pandas as pd
from typing import Optional, List, Dict
from connection_manager import ConnectionManager
from data_processor import DataProcessor

# Setup logging
logger = logging.getLogger("SignalEngine")

class SignalEngine:
    """
    Orchestrates data fetching, indicator calculation, and signal detection.
    """
    def __init__(self, connection_manager: ConnectionManager, symbol: str = "R_100", interval: int = 60):
        self.connection_manager = connection_manager
        self.symbol = symbol
        self.interval = interval # Interval in seconds (60 = 1 min)
        self.df = pd.DataFrame()
        self.is_running = False
        self.on_signal_callbacks = []

    def on_signal(self, callback):
        """Register a callback for when a signal is detected."""
        self.on_signal_callbacks.append(callback)

    async def start(self):
        """Initialize data and start listening for updates."""
        self.is_running = True
        api = await self.connection_manager.get_api()

        # 1. Fetch historical data (e.g., 500 candles to warm up indicators like EMA 200)
        logger.info(f"Fetching historical data for {self.symbol}...")
        try:
            history = await api.ticks_history({
                'ticks_history': self.symbol,
                'adjust_start_time': 1,
                'count': 500,
                'end': 'latest',
                'style': 'candles',
                'granularity': self.interval
            })
            
            candles = history.get('candles', [])
            self.df = pd.DataFrame(candles)
            if not self.df.empty:
                self.df['epoch'] = pd.to_datetime(self.df['epoch'], unit='s')
                self.df = self.df.rename(columns={'epoch': 'timestamp'})
                logger.info(f"Fetched {len(self.df)} candles.")
            else:
                logger.error("No historical data received.")
        except Exception as e:
            logger.error(f"Error fetching symbols: {e}")

        # 2. Subscribe to candles
        logger.info(f"Subscribing to live candles for {self.symbol}...")
        try:
            subscription = await api.subscribe({
                'ticks_history': self.symbol,
                'adjust_start_time': 1,
                'subscribe': 1,
                'granularity': self.interval,
                'style': 'candles'
            })
            
            # Start processing the stream
            async for update in subscription:
                if not self.is_running:
                    break
                await self._handle_update(update)
        except Exception as e:
            logger.error(f"Subscription error: {e}")
            self.is_running = False

    async def _handle_update(self, update: Dict):
        """Handle incoming candle updates."""
        try:
            candle = update.get('ohlc')
            if not candle:
                return

            # Convert to DataFrame row
            new_row = {
                'timestamp': pd.to_datetime(candle['open_time'], unit='s'),
                'open': float(candle['open']),
                'high': float(candle['high']),
                'low': float(candle['low']),
                'close': float(candle['close']),
                'volume': 0 # Deriv synthetic indices don't usually have volume
            }
            
            # Check if this is a new candle or an update to the current one
            if not self.df.empty and self.df['timestamp'].iloc[-1] == new_row['timestamp']:
                # Update existing last row
                for key in new_row:
                    self.df.iloc[-1, self.df.columns.get_loc(key)] = new_row[key]
            else:
                # Add new row
                self.df = pd.concat([self.df, pd.DataFrame([new_row])], ignore_index=True)
                # Keep window manageable
                if len(self.df) > 1000:
                    self.df = self.df.iloc[-1000:].reset_index(drop=True)

            # Recalculate indicators and check for signal
            # Optimization: Only calculate if we have enough data
            if len(self.df) >= 200:
                processed_df = DataProcessor.calculate_indicators(self.df.copy())
                signal = DataProcessor.detect_signals(processed_df)
                
                if signal:
                    logger.info(f"!!! SIGNAL DETECTED: {signal.upper()} on {self.symbol} !!!")
                    atr_bounds = DataProcessor.calculate_atr_bounds(processed_df, signal)
                    
                    # Notify callbacks
                    for callback in self.on_signal_callbacks:
                        if asyncio.iscoroutinefunction(callback):
                            await callback(signal, atr_bounds)
                        else:
                            callback(signal, atr_bounds)

        except Exception as e:
            logger.error(f"Error handling update: {e}")

    def stop(self):
        """Stop the signal engine."""
        self.is_running = False

if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    load_dotenv()
    
    TOKEN = os.getenv("DERIV_API_TOKEN", "your_token_here")
    
    async def main():
        conn = ConnectionManager(api_token=TOKEN)
        engine = SignalEngine(connection_manager=conn, symbol="R_100")
        
        async def on_signal_detected(direction, bounds):
            print(f"Signal: {direction}, TP: {bounds['take_profit']}, SL: {bounds['stop_loss']}")

        engine.on_signal(on_signal_detected)
        
        # Start connection and engine concurrently
        await asyncio.gather(
            conn.connect(),
            engine.start()
        )

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
