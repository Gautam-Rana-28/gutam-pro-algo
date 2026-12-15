import streamlit as st
import pandas as pd
from config import SETTINGS
from gutam.engine import TradingEngine

st.set_page_config(page_title="Gutam Pro Algo", page_icon="📈", layout="wide")
st.title("📈 Gutam Pro Algo Trading")
st.caption("NAS100 + XAUUSD | MT5 execution bridge | Demo-first deployment")

if "engine" not in st.session_state:
    st.session_state.engine = TradingEngine()
engine = st.session_state.engine
engine.configure_symbols(SETTINGS.nas100_symbol, SETTINGS.xauusd_symbol)

with st.sidebar:
    st.header("Connection")
    if st.button("Connect / Refresh MT5", use_container_width=True):
        try:
            a = engine.mt5.connect()
            st.success(f"Connected: {a.login} — {a.server}")
        except Exception as e:
            st.error(str(e))
    st.divider()
    st.subheader("Execution safety")
    engine.dry_run = st.toggle("Paper mode (no real orders)", value=engine.dry_run, help="Keep ON while testing.")
    engine.volume = st.number_input("Fixed lot size", min_value=0.01, max_value=10.0, value=float(engine.volume), step=0.01)
    engine.max_trades_day = st.number_input("Max entries per day", min_value=1, max_value=50, value=int(engine.max_trades_day))
    engine.daily_loss_pct = st.number_input("Daily loss lock (%)", min_value=0.1, max_value=10.0, value=float(engine.daily_loss_pct), step=0.1)
    engine.atr_multiplier = st.number_input("ATR stop multiplier", min_value=0.5, max_value=5.0, value=float(engine.atr_multiplier), step=0.1)
    engine.rr = st.number_input("Reward / risk", min_value=1.0, max_value=5.0, value=float(engine.rr), step=0.25)
    st.warning("Live mode can place real orders. Verify symbol, volume, contract size, margin and SL/TP on demo first.")

status = engine.status()
a, b, c, d = st.columns(4)
a.metric("MT5 connection", "Connected" if status["connected"] else "Disconnected")
if status.get("connected"):
    acc = status["account"]
    b.metric("Balance", f'{acc["balance"]:.2f} {acc["currency"]}')
    c.metric("Equity", f'{acc["equity"]:.2f} {acc["currency"]}')
    d.metric("Trading mode", "PAPER" if engine.dry_run else "LIVE")
else:
    st.error(status.get("error", "Connect MT5 first."))

st.subheader("Trading controls")
x, y, z = st.columns(3)
with x:
    if st.button("▶ Start auto trading", type="primary", use_container_width=True):
        if not status["connected"]:
            st.error("Connect MT5 first.")
        elif not engine.dry_run:
            st.session_state.live_confirm = True
        else:
            engine.enabled = True
            st.success("Paper auto-scanning enabled.")
with y:
    if st.button("⏸ Stop auto trading", use_container_width=True):
        engine.enabled = False
        st.info("Auto trading stopped.")
with z:
    if st.button("🔄 Scan now", use_container_width=True):
        try:
            st.session_state.last_scan = engine.run_once() if engine.enabled else {"analysis": engine.analyze(), "message": "Manual analysis only; no order sent."}
        except Exception as e:
            st.error(str(e))

if st.session_state.get("live_confirm", False):
    st.error("LIVE ORDER CONFIRMATION: this can place real trades on your account.")
    q1, q2 = st.columns(2)
    with q1:
        if st.button("I UNDERSTAND — ENABLE LIVE", type="primary"):
            engine.dry_run = False
            engine.enabled = True
            st.session_state.live_confirm = False
            st.success("Live auto trading enabled. Keep this dashboard open.")
    with q2:
        if st.button("Cancel live activation"):
            st.session_state.live_confirm = False

st.write("Auto trading status:", "🟢 RUNNING" if engine.enabled else "🔴 STOPPED")
if engine.enabled:
    st.info("This starter build does not run a background scheduler. Use Scan now for each scan; the next iteration can add a supervised scheduler/service.")

st.subheader("Market analysis")
try:
    analysis = engine.analyze()
    cols = st.columns(2)
    for col, (name, data) in zip(cols, analysis.items()):
        with col:
            st.markdown(f"### {name} — `{data.get('symbol','')}`")
            st.metric("Signal", data.get("side", "—"))
            st.write(data.get("reason", ""))
            if data.get("side") not in ("ERROR", "WAIT"):
                st.write({k: data.get(k) for k in ["close", "ema50", "ema200", "rsi", "atr"]})
except Exception as e:
    st.warning(f"Market analysis unavailable: {e}")

st.subheader("Risk and open positions")
if status["connected"]:
    try:
        risk = engine.risk_state()
        r1, r2, r3 = st.columns(3)
        r1.metric("Open positions", risk["open_positions"])
        r2.metric("Entries today", risk["trades_today"])
        r3.metric("Realized P/L today", f'{risk["realized_today"]:.2f}')
        if risk["daily_lock"]:
            st.error("Daily loss lock active.")
        if risk["positions"]:
            st.dataframe(pd.DataFrame(risk["positions"]), use_container_width=True)
        else:
            st.info("No open positions.")
        if st.button("Close ALL open positions", type="secondary"):
            if st.session_state.get("confirm_close", False):
                st.write(engine.close_all())
                st.session_state.confirm_close = False
            else:
                st.session_state.confirm_close = True
                st.warning("Press the button again to confirm closing all positions.")
    except Exception as e:
        st.warning(f"Risk data unavailable: {e}")

st.caption("Prototype: run locally on the same Windows computer as the logged-in MT5 terminal. Do not expose this dashboard to the public internet.")
