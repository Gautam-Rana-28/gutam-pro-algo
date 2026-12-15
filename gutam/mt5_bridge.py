try:
    import MetaTrader5 as mt5
except ImportError:
    mt5 = None
import pandas as pd
from config import SETTINGS

class MT5Bridge:
    def __init__(self):
        self.connected = False

    def connect(self):
        self._require_mt5()
        kwargs = {}
        if SETTINGS.terminal_path:
            kwargs["path"] = SETTINGS.terminal_path
        if SETTINGS.login and SETTINGS.password and SETTINGS.server:
            kwargs.update(login=int(SETTINGS.login), password=SETTINGS.password, server=SETTINGS.server)
        self.connected = bool(mt5.initialize(**kwargs))
        if not self.connected:
            raise RuntimeError(f"MT5 initialize failed: {mt5.last_error()}")
        return mt5.account_info()

    def shutdown(self):
        if mt5 is not None:
            mt5.shutdown()
        self.connected = False

    def account(self):
        self._ensure()
        a = mt5.account_info()
        if a is None:
            raise RuntimeError(f"Account info unavailable: {mt5.last_error()}")
        return a._asdict()

    def symbol_info(self, symbol):
        self._ensure()
        info = mt5.symbol_info(symbol)
        if info is None:
            raise RuntimeError(f"Symbol '{symbol}' not found. Check Market Watch and .env symbol mapping.")
        if not info.visible and not mt5.symbol_select(symbol, True):
            raise RuntimeError(f"Could not select symbol {symbol}: {mt5.last_error()}")
        return mt5.symbol_info(symbol)

    def candles(self, symbol, timeframe=None, count=300):
        self._ensure()
        if timeframe is None:
            timeframe = mt5.TIMEFRAME_M5
        self.symbol_info(symbol)
        rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, count)
        if rates is None or len(rates) < 220:
            raise RuntimeError(f"Not enough candle data for {symbol}: {mt5.last_error()}")
        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
        return df

    def tick(self, symbol):
        self._ensure()
        self.symbol_info(symbol)
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            raise RuntimeError(f"No tick for {symbol}: {mt5.last_error()}")
        return tick._asdict()

    def positions(self, symbol=None):
        self._ensure()
        rows = mt5.positions_get(symbol=symbol) if symbol else mt5.positions_get()
        return [p._asdict() for p in (rows or [])]

    def order(self, symbol, side, volume, sl, tp, deviation=20, magic=260615):
        self._ensure()
        info = self.symbol_info(symbol)
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            raise RuntimeError(f"No tick for {symbol}")
        is_buy = side == "BUY"
        price = tick.ask if is_buy else tick.bid
        order_type = mt5.ORDER_TYPE_BUY if is_buy else mt5.ORDER_TYPE_SELL
        filling = info.filling_mode
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": float(volume),
            "type": order_type,
            "price": price,
            "sl": round(float(sl), info.digits),
            "tp": round(float(tp), info.digits),
            "deviation": deviation,
            "magic": magic,
            "comment": "GutamPro",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": filling,
        }
        check = mt5.order_check(request)
        if check is None:
            raise RuntimeError(f"Order check failed: {mt5.last_error()}")
        result = mt5.order_send(request)
        if result is None:
            raise RuntimeError(f"Order send failed: {mt5.last_error()}")
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            raise RuntimeError(f"Broker rejected order: {result.retcode} {result.comment}")
        return result._asdict()

    def close_position(self, position):
        self._ensure()
        symbol = position["symbol"]
        tick = mt5.symbol_info_tick(symbol)
        is_buy_position = position["type"] == mt5.POSITION_TYPE_BUY
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": position["volume"],
            "type": mt5.ORDER_TYPE_SELL if is_buy_position else mt5.ORDER_TYPE_BUY,
            "position": position["ticket"],
            "price": tick.bid if is_buy_position else tick.ask,
            "deviation": 30,
            "magic": position.get("magic", 260615),
            "comment": "GutamPro close",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.symbol_info(symbol).filling_mode,
        }
        result = mt5.order_send(request)
        if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
            raise RuntimeError(f"Close failed for ticket {position['ticket']}: {mt5.last_error() if result is None else result.comment}")
        return result._asdict()

    def _require_mt5(self):
        if mt5 is None:
            raise RuntimeError(
                "MetaTrader5 is only available on Windows with the MT5 desktop terminal installed. "
                "Run this app locally on Windows to connect to MT5."
            )

    def _ensure(self):
        self._require_mt5()
        if not self.connected:
            self.connect()
