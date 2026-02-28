import os
import logging
from typing import Dict, Any, Optional
from supabase import create_client, Client
from datetime import datetime

logger = logging.getLogger("DatabaseManager")

class DatabaseManager:
    """Handles all interactions with Supabase (PostgreSQL)."""
    
    def __init__(self, url: str, key: str):
        self.url = url
        self.key = key
        self.client: Client = create_client(self.url, self.key)

    def log_event(self, level: str, module: str, message: str, details: Optional[Dict] = None):
        """Log a system event or error to the system_logs table."""
        try:
            data = {
                "level": level,
                "module": module,
                "message": message,
                "details": details or {}
            }
            self.client.table("system_logs").insert(data).execute()
        except Exception as e:
            logger.error(f"Failed to log event to Supabase: {e}")

    def log_trade(self, trade_data: Dict[str, Any]):
        """Log a trade or trade update to the trades table."""
        try:
            self.client.table("trades").insert(trade_data).execute()
        except Exception as e:
            logger.error(f"Failed to log trade to Supabase: {e}")

    def update_trade(self, trade_id: str, update_data: Dict[str, Any]):
        """Update an existing trade record."""
        try:
            self.client.table("trades").update(update_data).eq("id", trade_id).execute()
        except Exception as e:
            logger.error(f"Failed to update trade in Supabase: {e}")

    def get_daily_stats(self):
        """Fetch stats for the daily drawdown limit check."""
        # This will be implemented when we build the Kill Switch logic
        pass

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    
    SB_URL = os.getenv("SUPABASE_URL")
    SB_KEY = os.getenv("SUPABASE_KEY")
    
    if SB_URL and SB_KEY:
        db = DatabaseManager(SB_URL, SB_KEY)
        db.log_event("INFO", "DatabaseManager", "Database connection initialized.")
    else:
        print("Supabase credentials not found in .env")
