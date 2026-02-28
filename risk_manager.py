import logging
from typing import List, Dict

logger = logging.getLogger("RiskManager")

class RiskManager:
    """The Capital Protector: Handles position sizing and drawdown limits."""
    
    def __init__(self, risk_per_trade: float = 0.01, daily_drawdown_limit: float = 0.05, max_consecutive_losses: int = 3):
        self.risk_per_trade = risk_per_trade # 1% default
        self.daily_drawdown_limit = daily_drawdown_limit # 5% default
        self.max_consecutive_losses = max_consecutive_losses
        self.consecutive_losses = 0
        self.pause_until = 0 # Timestamp for loss breaker pause
        self.daily_start_balance = 0.0

    def set_start_balance(self, balance: float):
        """Set the balance at the start of the 24h period."""
        self.daily_start_balance = balance

    def calculate_stake(self, current_balance: float) -> float:
        """Calculate stake based on percentage of current balance."""
        stake = current_balance * self.risk_per_trade
        return round(stake, 2)

    def check_kill_switch(self, current_equity: float) -> bool:
        """
        Check if daily drawdown limit is reached.
        Returns True if Kill Switch should trigger.
        """
        if self.daily_start_balance <= 0:
            return False
            
        drawdown = (self.daily_start_balance - current_equity) / self.daily_start_balance
        if drawdown >= self.daily_drawdown_limit:
            logger.critical(f"KILL SWITCH TRIGGERED: Daily drawdown {drawdown:.2%} exceeded limit!")
            return True
        return False

    def check_execution_allowed(self) -> bool:
        """Check if trading is allowed (not paused by loss breaker)."""
        import time
        if time.time() < self.pause_until:
            logger.warning("Trading is currently paused due to consecutive losses.")
            return False
        return True

    def record_trade_result(self, is_win: bool):
        """Record trade result to manage consecutive losses."""
        import time
        if is_win:
            self.consecutive_losses = 0
        else:
            self.consecutive_losses += 1
            if self.consecutive_losses >= self.max_consecutive_losses:
                logger.warning(f"{self.max_consecutive_losses} consecutive losses reached. Pausing for 2 hours.")
                self.pause_until = time.time() + (2 * 3600)
                self.consecutive_losses = 0 # Reset after triggering pause

    def get_risk_report(self, current_equity: float) -> Dict:
        """Return a report for the dashboard."""
        drawdown = 0.0
        if self.daily_start_balance > 0:
            drawdown = (self.daily_start_balance - current_equity) / self.daily_start_balance
            
        return {
            "current_drawdown": max(0, drawdown),
            "consecutive_losses": self.consecutive_losses,
            "is_paused": not self.check_execution_allowed()
        }
