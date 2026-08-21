import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))
ACCOUNTS_DIR = DATA_DIR / "accounts"
DB_PATH = DATA_DIR / "accounts.db"
PRIMARY_WINE = Path(os.environ.get("PRIMARY_WINE", "/home/headless/.wine"))
API_PORT = int(os.environ.get("API_PORT", "8000"))
API_HOST = os.environ.get("API_HOST", "0.0.0.0")
API_TOKEN = os.environ.get("API_TOKEN", "")
VNC_ENABLED = os.environ.get("VNC_ENABLED", "true").lower() in ("1", "true", "yes")
VNC_PASSWORD = os.environ.get("VNC_PASSWORD", "password")
SCREEN_RESOLUTION = os.environ.get("SCREEN_RESOLUTION", "1024x768")
DATA_REQUEST_TIMEOUT_S = max(float(os.environ.get("DATA_REQUEST_TIMEOUT_S", "20")), 1)
TICK_REQUEST_MAX_WINDOW_S = max(
    1, min(int(os.environ.get("TICK_REQUEST_MAX_WINDOW_S", "60")), 60)
)
RATE_REQUEST_MAX_WINDOW_S = max(
    1, min(int(os.environ.get("RATE_REQUEST_MAX_WINDOW_S", "86400")), 86400)
)

PRIMARY_GENERIC = PRIMARY_WINE / "drive_c/Program Files/MetaTrader 5"
PRIMARY_EXNESS = PRIMARY_WINE / "drive_c/Program Files/MetaTrader 5 EXNESS"
PRIMARY_XM = PRIMARY_WINE / "drive_c/Program Files/XM Global MT5"
