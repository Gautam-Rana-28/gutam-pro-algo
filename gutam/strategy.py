import pandas as pd

def indicators(df):
    d = df.copy()
    d["ema50"] = d.close.ewm(span=50, adjust=False).mean()
    d["ema200"] = d.close.ewm(span=200, adjust=False).mean()
    delta = d.close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rs = gain / loss.replace(0, 1e-12)
    d["rsi"] = 100 - (100 / (1 + rs))
    fast = d.close.ewm(span=12, adjust=False).mean()
    slow = d.close.ewm(span=26, adjust=False).mean()
    d["macd"] = fast - slow
    d["macd_signal"] = d.macd.ewm(span=9, adjust=False).mean()
    prev = d.close.shift(1)
    tr = pd.concat([(d.high-d.low), (d.high-prev).abs(), (d.low-prev).abs()], axis=1).max(axis=1)
    d["atr"] = tr.ewm(alpha=1/14, adjust=False).mean()
    return d

def signal(df):
    # Use the last fully closed candle; MT5 index -1 is still forming.
    d = indicators(df)
    if len(d) < 205:
        return {"side": "WAIT", "reason": "Insufficient history"}
    c = d.iloc[-2]
    p = d.iloc[-3]
    if pd.isna(c.atr) or c.atr <= 0:
        return {"side": "WAIT", "reason": "ATR unavailable"}
    buy = c.ema50 > c.ema200 and c.close > c.ema50 and c.rsi >= 52 and c.macd > c.macd_signal and p.macd <= p.macd_signal
    sell = c.ema50 < c.ema200 and c.close < c.ema50 and c.rsi <= 48 and c.macd < c.macd_signal and p.macd >= p.macd_signal
    side = "BUY" if buy else "SELL" if sell else "WAIT"
    return {
        "side": side,
        "reason": "All trend and momentum checks passed" if side != "WAIT" else "No confirmed setup",
        "close": float(c.close), "atr": float(c.atr),
        "ema50": float(c.ema50), "ema200": float(c.ema200), "rsi": float(c.rsi),
        "macd": float(c.macd), "macd_signal": float(c.macd_signal),
        "candle_time": str(c.time),
    }
