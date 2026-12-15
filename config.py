from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()

@dataclass
class Settings:
    nas100_symbol: str = os.getenv("NAS100_SYMBOL", "NAS100")
    xauusd_symbol: str = os.getenv("XAUUSD_SYMBOL", "XAUUSD")
    terminal_path: str = os.getenv("MT5_TERMINAL_PATH", "")
    login: str = os.getenv("MT5_LOGIN", "")
    password: str = os.getenv("MT5_PASSWORD", "")
    server: str = os.getenv("MT5_SERVER", "")

SETTINGS = Settings()
