# Gutam Pro Algo Trading — starter build

A local Streamlit dashboard that reads MT5 market data and can submit orders through the MetaTrader 5 desktop terminal.

## Important limitations
- This is a starter implementation, not a validated profitable strategy.
- Paper mode is ON by default. Keep it ON until demo testing is complete.
- The `Start auto trading` control enables the engine, but this starter has no background scheduler. `Scan now` performs a scan and, if enabled, may place an order. Do not assume continuous unattended execution.
- Overnight auto-close is not implemented in this starter. Close positions manually or keep the engine stopped before market close. Add a tested session/flatten service before live unattended use.
- Daily loss calculation uses realized deal P/L only; floating losses, fees timing, slippage and gaps can make actual account drawdown exceed the configured limit.
- Broker symbol names, minimum lot, lot step, filling mode, stop distance and contract specifications vary. Confirm all of them in MT5 demo.
- Never put MT5 passwords in source code or expose the dashboard publicly.

## Requirements
- Windows 10/11 or Windows Server with desktop MT5 terminal installed and logged in.
- Python 3.11 or 3.12 (64-bit recommended).
- Vantage MT5 demo account first.
- MT5 Algo Trading enabled where required.

## Install
1. Extract the ZIP to a folder, e.g. `C:\GutamProAlgo`.
2. Open MetaTrader 5, log in to a DEMO account, and make sure NAS100 and XAUUSD are visible in Market Watch.
3. Open PowerShell in the extracted folder:
   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env`.
5. Edit `.env` and set the exact broker symbol names. Examples might include `NAS100`, `NAS100.x`, `USTEC`, `XAUUSD`, or `XAUUSD.a`; use the exact names shown by your broker, not these guesses.
6. Optional: enter terminal path and credentials in `.env`. Safer: leave credentials blank and log in through the MT5 desktop terminal.
7. Run:
   ```powershell
   streamlit run app.py
   ```
8. Open the local URL shown by Streamlit, usually `http://localhost:8501`.
9. Click **Connect / Refresh MT5**. Confirm account number/server and symbol data.
10. Keep **Paper mode** ON. Click **Scan now** and verify signals, prices and risk values.
11. Test for several weeks on demo, inspect journal/logs and compare every order with MT5.
12. Only after independent validation should you consider live mode. Start with the smallest broker-accepted volume, not an assumed 0.05 lot.

## Strategy (M5)
- Trend: EMA 50 above/below EMA 200.
- Price must close on the matching side of EMA 50.
- Momentum: RSI >= 52 for BUY, <= 48 for SELL.
- MACD line crosses signal line on the last completed candle.
- SL distance: 1.5 x ATR(14); TP distance: 2 x SL distance.
- One open position per instrument; max five new entries per day.
- Daily lock currently uses realized P/L only and is not a hard guarantee.

## Before live trading
A production release still needs: persistent database and audit log, background worker with heartbeat, broker-side symbol/volume/stop validation, floating-equity loss guard, robust duplicate-order/idempotency handling, session calendar and forced-flat logic, restart recovery, authentication/HTTPS, monitoring/alerts, and strategy backtesting/walk-forward testing.
