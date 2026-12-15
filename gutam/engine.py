from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from gutam.strategy import signal
from gutam.mt5_bridge import MT5Bridge

IST = ZoneInfo("Asia/Kolkata")

class TradingEngine:
    def __init__(self):
        self.mt5 = MT5Bridge()
        self.enabled = False
        self.dry_run = True
        self.volume = 0.05
        self.max_trades_day = 5
        self.daily_loss_pct = 1.0
        self.atr_multiplier = 1.5
        self.rr = 2.0
        self.timeframe_name = "M5"
        self.symbols = {}

    def configure_symbols(self, nas100, xauusd):
        self.symbols = {"NAS100": nas100, "XAUUSD": xauusd}

    def status(self):
        try:
            account = self.mt5.account()
            return {"connected": True, "account": account, "enabled": self.enabled, "dry_run": self.dry_run}
        except Exception as e:
            return {"connected": False, "error": str(e), "enabled": self.enabled, "dry_run": self.dry_run}

    def analyze(self):
        out = {}
        for label, symbol in self.symbols.items():
            try:
                df = self.mt5.candles(symbol)
                out[label] = {"symbol": symbol, **signal(df), "tick": self.mt5.tick(symbol)}
            except Exception as e:
                out[label] = {"symbol": symbol, "side": "ERROR", "reason": str(e)}
        return out

    def risk_state(self):
        account = self.mt5.account()
        positions = self.mt5.positions()
        today = datetime.now(IST).date()
        deals = self._today_deals()
        entries = [d for d in deals if d.get("entry") == 0]
        realized = sum(float(d.get("profit", 0)) + float(d.get("commission", 0)) + float(d.get("swap", 0)) for d in deals)
        limit = float(account["balance"]) * self.daily_loss_pct / 100
        return {
            "open_positions": len(positions),
            "trades_today": len(entries),
            "realized_today": realized,
            "daily_loss_limit_money": limit,
            "daily_lock": realized <= -limit,
            "positions": positions,
        }

    def _today_deals(self):
        import MetaTrader5 as mt5
        start = datetime.now(IST).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
        rows = mt5.history_deals_get(start, datetime.now(timezone.utc))
        return [x._asdict() for x in (rows or [])]

    def run_once(self):
        if not self.enabled:
            return {"message": "Auto trading is OFF"}
        risk = self.risk_state()
        if risk["daily_lock"]:
            self.enabled = False
            return {"message": "Daily loss limit reached. Auto trading locked.", "risk": risk}
        if risk["trades_today"] >= self.max_trades_day:
            self.enabled = False
            return {"message": "Maximum daily trades reached. Auto trading locked.", "risk": risk}
        analyses = self.analyze()
        actions = []
        for label, data in analyses.items():
            if data.get("side") not in ("BUY", "SELL"):
                continue
            symbol = data["symbol"]
            # Prevent stacking: only one position per configured instrument.
            if any(p["symbol"] == symbol for p in risk["positions"]):
                continue
            atr = data["atr"]
            distance = atr * self.atr_multiplier
            entry = data["tick"]["ask"] if data["side"] == "BUY" else data["tick"]["bid"]
            sl = entry - distance if data["side"] == "BUY" else entry + distance
            tp = entry + distance * self.rr if data["side"] == "BUY" else entry - distance * self.rr
            action = {"instrument": label, "symbol": symbol, "side": data["side"], "volume": self.volume, "sl": sl, "tp": tp}
            if self.dry_run:
                action["result"] = "DRY RUN — no order sent"
            else:
                action["result"] = self.mt5.order(symbol, data["side"], self.volume, sl, tp)
            actions.append(action)
        return {"message": "Scan complete", "actions": actions, "analysis": analyses}

    def close_all(self):
        closed = []
        for p in self.mt5.positions():
            closed.append(self.mt5.close_position(p))
        return closed
