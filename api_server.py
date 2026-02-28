from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Deriv Trader Metrics API")

# Enable CORS for React dashboard
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Supabase
SB_URL = os.getenv("SUPABASE_URL")
SB_KEY = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(SB_URL, SB_KEY) if SB_URL and SB_KEY else None

@app.get("/")
async def root():
    return {"status": "online", "message": "Deriv Trader API is running"}

@app.get("/metrics")
async def get_metrics():
    """Fetch live metrics from Supabase."""
    if not supabase:
        return {"error": "Database not connected"}
    
    try:
        # Fetch status for win rate calculation
        trades_res = supabase.table("trades").select("status, profit_loss").execute()
        trades = trades_res.data
        
        total = len(trades)
        wins = len([t for t in trades if t['status'] == 'won'])
        losses = len([t for t in trades if t['status'] == 'lost'])
        
        win_rate = (wins / (wins + losses) * 100) if (wins + losses) > 0 else 0
        
        # Open positions
        open_positions = len([t for t in trades if t['status'] == 'open'])
        
        # Note: Current drawdown would ideally be calculated from a separate 'daily_stats' table
        # For simplicity, we return placeholders that would be updated by the bot
        return {
            "win_rate": round(win_rate, 2),
            "total_trades": total,
            "open_positions": open_positions,
            "current_drawdown": 0.0, # Placeholder
            "status": "active"
        }
    except Exception as e:
        return {"error": str(e)}

@app.get("/recent-trades")
async def get_recent_trades(limit: int = 10):
    """Fetch recent trade history."""
    if not supabase:
        return {"error": "Database not connected"}
    
    try:
        res = supabase.table("trades").select("*").order("timestamp", desc=True).limit(limit).execute()
        return res.data
    except Exception as e:
        return {"error": str(e)}

@app.get("/logs")
async def get_logs(limit: int = 20):
    """Fetch recent system logs."""
    if not supabase:
        return {"error": "Database not connected"}
    
    try:
        res = supabase.table("system_logs").select("*").order("timestamp", desc=True).limit(limit).execute()
        return res.data
    except Exception as e:
        return {"error": str(e)}
