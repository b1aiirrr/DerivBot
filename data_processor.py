import pandas as pd
import pandas_ta as ta
from typing import Optional, Dict, Any

class DataProcessor:
    """Handles technical analysis calculations using pandas-ta."""

    @staticmethod
    def calculate_indicators(df: pd.DataFrame) -> pd.DataFrame:
        """Calculate required indicators for the trading strategy."""
        if df.empty or len(df) < 200:
            return df

        # Ensure numeric types
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        # 1. Market Regime Filter: ADX (Average Directional Index)
        adx = df.ta.adx(length=14)
        df = pd.concat([df, adx], axis=1)

        # 2. Baseline Trend: 200-period EMA
        df['ema_200'] = df.ta.ema(length=200)

        # 3. Entry Trigger: RSI (14)
        df['rsi_14'] = df.ta.rsi(length=14)

        # 4. Momentum: MACD (12, 26, 9)
        macd = df.ta.macd(fast=12, slow=26, signal=9)
        df = pd.concat([df, macd], axis=1)

        # 5. Dynamic Exit: ATR (Average True Range)
        df['atr_14'] = df.ta.atr(length=14)

        return df

    @staticmethod
    def check_market_regime(df: pd.DataFrame) -> bool:
        """Check if market is trending (ADX > 25)."""
        if df.empty or 'ADX_14' not in df.columns:
            return False
        
        last_adx = df['ADX_14'].iloc[-1]
        return last_adx > 25

    @staticmethod
    def identify_trend(df: pd.DataFrame) -> str:
        """Identify trend relative to 200 EMA."""
        if df.empty or 'ema_200' not in df.columns:
            return "neutral"
            
        last_close = df['close'].iloc[-1]
        last_ema = df['ema_200'].iloc[-1]
        
        if last_close > last_ema:
            return "bullish"
        elif last_close < last_ema:
            return "bearish"
        return "neutral"

    @staticmethod
    def detect_signals(df: pd.DataFrame) -> Optional[str]:
        """
        Detect entry signals based on RSI and MACD confluence.
        Returns 'buy', 'sell', or None.
        """
        if len(df) < 2:
            return None

        last_row = df.iloc[-1]
        prev_row = df.iloc[-2]

        # Check for columns
        required_cols = ['rsi_14', 'MACDh_12_26_9', 'ADX_14', 'ema_200']
        if not all(col in df.columns for col in required_cols):
            return None

        # 1. Regime Filter: ADX > 25
        if last_row['ADX_14'] <= 25:
            return None

        # 2. Trend Filter: EMA 200
        trend = DataProcessor.identify_trend(df)

        # 3. Entry Logic
        # Buy Signal: RSI crossing above 30 AND MACD Histogram shift (improving momentum)
        if trend == "bullish":
            rsi_crossing_up = prev_row['rsi_14'] <= 30 and last_row['rsi_14'] > 30
            macd_improving = last_row['MACDh_12_26_9'] > prev_row['MACDh_12_26_9']
            if rsi_crossing_up and macd_improving:
                return "buy"

        # Sell Signal: RSI crossing below 70 AND MACD Histogram shift (declining momentum)
        elif trend == "bearish":
            rsi_crossing_down = prev_row['rsi_14'] >= 70 and last_row['rsi_14'] < 70
            macd_declining = last_row['MACDh_12_26_9'] < prev_row['MACDh_12_26_9']
            if rsi_crossing_down and macd_declining:
                return "sell"

        return None

    @staticmethod
    def calculate_atr_bounds(df: pd.DataFrame, direction: str) -> Dict[str, float]:
        """Calculate TP/SL based on ATR multipliers."""
        if df.empty or 'atr_14' not in df.columns:
            return {}

        last_close = df['close'].iloc[-1]
        atr = df['atr_14'].iloc[-1]
        
        if direction == "buy":
            stop_loss = last_close - (1.5 * atr)
            take_profit = last_close + (3.0 * atr)
        else: # sell
            stop_loss = last_close + (1.5 * atr)
            take_profit = last_close - (3.0 * atr)

        return {
            "entry": last_close,
            "stop_loss": stop_loss,
            "take_profit": take_profit,
            "atr": atr
        }
