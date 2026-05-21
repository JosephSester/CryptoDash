"""
Binance public API client — no API key required for market data.
Uses REST endpoints for klines (OHLCV), ticker prices, and 24h stats.
"""

import aiohttp
import time
from typing import List, Optional

BASE_URL = "https://api.binance.us/api/v3"

# Top 25 pairs from the dataset + extras
DEFAULT_PAIRS = [
    "ADAUSDT", "APTUSDT", "ARBUSDT", "ATOMUSDT", "AVAXUSDT",
    "BCHUSDT", "BNBUSDT", "BTCUSDT", "DOGEUSDT", "DOTUSDT",
    "ETCUSDT", "ETHUSDT", "FILUSDT", "ICPUSDT", "LINKUSDT",
    "LTCUSDT", "NEARUSDT", "POLUSDT", "SHIBUSDT", "SOLUSDT",
    "TONUSDT", "TRXUSDT", "UNIUSDT", "XLMUSDT", "XRPUSDT",
]

TIMEFRAME_MAP = {
    "1m": "1m", "3m": "3m", "5m": "5m", "15m": "15m", "30m": "30m",
    "1h": "1h", "2h": "2h", "4h": "4h", "6h": "6h", "8h": "8h",
    "12h": "12h", "1d": "1d", "3d": "3d", "1w": "1w", "1M": "1M",
}


async def fetch_klines(symbol: str, interval: str = "12h", limit: int = 500) -> List[dict]:
    """Fetch OHLCV candles from Binance public API."""
    url = f"{BASE_URL}/klines"
    params = {
        "symbol": symbol.upper(),
        "interval": TIMEFRAME_MAP.get(interval, interval),
        "limit": min(limit, 1000),
    }

    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as resp:
            if resp.status != 200:
                text = await resp.text()
                raise Exception(f"Binance API error {resp.status}: {text}")
            data = await resp.json()

    bars = []
    for k in data:
        bars.append({
            "time": k[0] // 1000,  # ms -> seconds
            "open": float(k[1]),
            "high": float(k[2]),
            "low": float(k[3]),
            "close": float(k[4]),
            "volume": float(k[5]),
        })
    return bars


async def fetch_ticker_price(symbol: Optional[str] = None) -> dict:
    """Fetch current price for one or all symbols."""
    url = f"{BASE_URL}/ticker/price"
    params = {}
    if symbol:
        params["symbol"] = symbol.upper()

    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as resp:
            if resp.status != 200:
                text = await resp.text()
                raise Exception(f"Binance API error {resp.status}: {text}")
            return await resp.json()


async def fetch_24h_stats(symbol: Optional[str] = None) -> dict:
    """Fetch 24h price change statistics."""
    url = f"{BASE_URL}/ticker/24hr"
    params = {}
    if symbol:
        params["symbol"] = symbol.upper()

    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as resp:
            if resp.status != 200:
                text = await resp.text()
                raise Exception(f"Binance API error {resp.status}: {text}")
            return await resp.json()


async def fetch_all_pairs_24h() -> List[dict]:
    """Fetch 24h stats for all default pairs."""
    all_stats = await fetch_24h_stats()
    if isinstance(all_stats, list):
        return [s for s in all_stats if s.get("symbol") in DEFAULT_PAIRS]
    return []


async def fetch_exchange_info() -> dict:
    """Fetch exchange trading rules and symbol info."""
    url = f"{BASE_URL}/exchangeInfo"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status != 200:
                text = await resp.text()
                raise Exception(f"Binance API error {resp.status}: {text}")
            return await resp.json()
