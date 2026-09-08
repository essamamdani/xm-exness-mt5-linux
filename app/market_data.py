import datetime as dt
from typing import Any

try:
    import yfinance as yf
except Exception:  # pragma: no cover
    yf = None

# Map our timeframe labels to yfinance interval strings
TIMEFRAME_MAP = {
    "1m": "1m",
    "5m": "5m",
    "15m": "15m",
    "30m": "30m",
    "1h": "1h",
    "4h": "1h",   # yfinance has no native 4h; we return 1h bars for now
    "1d": "1d",
    "1w": "1wk",
    "1mo": "1mo",
    "1y": "1mo",  # alias
}

# yfinance restricts how far back each intraday interval can go.
PERIOD_MAP = {
    "1m": "7d",
    "5m": "60d",
    "15m": "60d",
    "30m": "60d",
    "1h": "730d",
}

DEFAULT_COUNT = 100
MAX_COUNT = 5000


def _normalize_symbol(symbol: str) -> str:
    """Try to map common CFD/forex symbols to yfinance tickers."""
    sym = symbol.upper().strip()
    mapping = {
        # Spot metals map to SPOT tickers. GC=F/SI=F are FUTURES: they carry a basis
        # over spot, so serving them for XAUUSD hands the caller a different
        # instrument at a different price than the broker quotes. GC=F also stopped
        # resolving in 2026 ("possibly delisted"), which is how this was noticed.
        "XAUUSD": "XAUUSD=X",
        "GOLD": "XAUUSD=X",
        "XAGUSD": "XAGUSD=X",
        "SILVER": "XAGUSD=X",
        "USOIL": "CL=F",
        "OIL": "CL=F",
        "BRENT": "BZ=F",
        "BTCUSD": "BTC-USD",
        "ETHUSD": "ETH-USD",
    }
    if sym in mapping:
        return mapping[sym]
    # For forex pairs like EURUSD -> EURUSD=X
    if len(sym) == 6 and sym[:3].isalpha() and sym[3:].isalpha():
        return sym + "=X"
    return sym


def bar_timestamp(bar: dict[str, Any]) -> str | None:
    """The bar's own timestamp, whichever key the producing source used."""
    for key in ("Date", "time", "Time"):
        value = bar.get(key)
        if value:
            return str(value)
    return None


def bar_age_seconds(bar: dict[str, Any]) -> int | None:
    """Seconds between a bar's timestamp and now, or None when unparseable.

    Terminal stamps are broker server time. A broker on a non-UTC offset shifts this
    by a constant, which is survivable: the number is meant to separate "hours old"
    from "seconds old", and no plausible offset turns a five-hour stall into a fresh
    bar."""
    stamp = bar_timestamp(bar)
    if not stamp:
        return None
    text = stamp.strip().replace("T", " ")[:19]
    for fmt in ("%Y.%m.%d %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y.%m.%d %H:%M", "%Y-%m-%d %H:%M"):
        try:
            parsed = dt.datetime.strptime(text, fmt)
        except ValueError:
            continue
        now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
        return int((now - parsed).total_seconds())
    return None


def get_yfinance_bars(symbol: str, timeframe: str, count: int = DEFAULT_COUNT) -> dict[str, Any]:
    if yf is None:
        raise RuntimeError("yfinance is not installed")

    tf = TIMEFRAME_MAP.get(timeframe, timeframe)
    ticker = _normalize_symbol(symbol)
    max_bars = min(count, MAX_COUNT)

    # yfinance limits: intraday data only for limited look-back windows.
    period = PERIOD_MAP.get(tf, "max")

    try:
        hist = yf.Ticker(ticker).history(period=period, interval=tf)
    except Exception as e:
        raise RuntimeError(f"yfinance request failed for {symbol} ({timeframe}): {e}")

    if hist is None or hist.empty:
        raise RuntimeError(f"No yfinance data for {symbol} ({timeframe}). The provider may be rate-limited or the symbol is unsupported.")

    hist = hist.tail(max_bars).reset_index()
    if "Datetime" in hist.columns:
        hist.rename(columns={"Datetime": "Date"}, inplace=True)
    if "Date" in hist.columns:
        hist["Date"] = hist["Date"].dt.strftime("%Y-%m-%dT%H:%M:%S")

    records = hist[["Date", "Open", "High", "Low", "Close", "Volume"]].to_dict(orient="records")
    return {
        "source": "yfinance",
        "symbol": symbol,
        "timeframe": timeframe,
        "count": len(records),
        "bars": records,
    }


def get_price_from_yfinance(symbol: str) -> dict[str, Any] | None:
    try:
        data = get_yfinance_bars(symbol, "1m", count=1)
        bar = data["bars"][-1]
        return {
            "symbol": symbol,
            "bid": round(float(bar["Close"]), 5),
            "ask": round(float(bar["Close"]), 5),
            "last": round(float(bar["Close"]), 5),
            "source": "yfinance",
        }
    except Exception:
        return None
