"""
CryptoDash — FastAPI backend (port 8001)
Crypto screener + triangle detection + trading simulator + bot
"""

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from database import init_db
from binance_api import (
    fetch_klines, fetch_ticker_price, fetch_24h_stats,
    fetch_all_pairs_24h, DEFAULT_PAIRS
)
from triangle_detector import detect_triangles, Bar, DetectOptions
from simulator import (
    get_portfolio, get_transactions, get_orders,
    place_market_buy, place_market_sell, reset_portfolio
)
from bot_manager import bot

app = FastAPI(title="CryptoDash API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


# ── Market Data ──────────────────────────────────────────────

@app.get("/api/pairs")
def get_pairs():
    """Return the list of tracked crypto pairs."""
    return {"pairs": DEFAULT_PAIRS}


@app.get("/api/screener")
async def screener():
    """Fetch 24h stats for all tracked pairs — the main dashboard data."""
    stats = await fetch_all_pairs_24h()
    results = []
    for s in stats:
        results.append({
            "symbol": s.get("symbol", ""),
            "price": float(s.get("lastPrice", 0)),
            "change_pct": float(s.get("priceChangePercent", 0)),
            "high_24h": float(s.get("highPrice", 0)),
            "low_24h": float(s.get("lowPrice", 0)),
            "volume": float(s.get("volume", 0)),
            "quote_volume": float(s.get("quoteVolume", 0)),
            "trades": int(s.get("count", 0)),
        })
    results.sort(key=lambda x: abs(x["change_pct"]), reverse=True)
    return {"data": results}


@app.get("/api/klines/{symbol}")
async def get_klines(
    symbol: str,
    interval: str = Query("12h", description="Candle interval"),
    limit: int = Query(500, ge=1, le=1000),
):
    """Fetch OHLCV candles for a symbol."""
    bars = await fetch_klines(symbol, interval, limit)
    return {"symbol": symbol, "interval": interval, "bars": bars}


@app.get("/api/price/{symbol}")
async def get_price(symbol: str):
    """Fetch current price for a symbol."""
    data = await fetch_ticker_price(symbol)
    return data


@app.get("/api/stats/{symbol}")
async def get_stats(symbol: str):
    """Fetch 24h stats for a symbol."""
    data = await fetch_24h_stats(symbol)
    return data


# ── Triangle Detection ───────────────────────────────────────

@app.get("/api/triangles/{symbol}")
async def get_triangles(
    symbol: str,
    interval: str = Query("12h"),
    limit: int = Query(500, ge=100, le=1000),
    zig_min: int = Query(1),
    zig_max: int = Query(8),
    apex_min: float = Query(10.0),
    apex_max: float = Query(70.0),
    mode: str = Query("fast"),
):
    """Detect triangle patterns on a symbol's chart."""
    klines = await fetch_klines(symbol, interval, limit)
    bars = [Bar(time=k["time"], open=k["open"], high=k["high"],
                low=k["low"], close=k["close"], volume=k["volume"])
            for k in klines]

    opts = DetectOptions(
        zig_min=zig_min, zig_max=zig_max,
        apex_min=apex_min, apex_max=apex_max,
        mode=mode,
    )
    result = detect_triangles(bars, opts)

    triangles = []
    for t in result["triangles"]:
        triangles.append({
            "id": t.id, "pattern": t.pattern,
            "h1_bar": t.h1_bar, "h1_price": t.h1_price,
            "h2_bar": t.h2_bar, "h2_price": t.h2_price,
            "l1_bar": t.l1_bar, "l1_price": t.l1_price,
            "l2_bar": t.l2_bar, "l2_price": t.l2_price,
            "apex_angle": t.apex_angle, "apex_bar": t.apex_bar,
            "apex_price": t.apex_price, "span": t.span,
        })

    return {
        "symbol": symbol,
        "interval": interval,
        "pivots": result["pivots"],
        "triangles": triangles,
        "bars": klines,
    }


@app.get("/api/scan/triangles")
async def scan_all_triangles(
    interval: str = Query("12h"),
    limit: int = Query(500),
):
    """Scan all tracked pairs for triangle patterns."""
    results = []
    for symbol in DEFAULT_PAIRS:
        try:
            klines = await fetch_klines(symbol, interval, limit)
            bars = [Bar(time=k["time"], open=k["open"], high=k["high"],
                        low=k["low"], close=k["close"], volume=k["volume"])
                    for k in klines]

            opts = DetectOptions(zig_min=1, zig_max=8, apex_min=10, apex_max=70, mode="fast")
            result = detect_triangles(bars, opts)

            if result["triangles"]:
                latest = result["triangles"][-1]
                results.append({
                    "symbol": symbol,
                    "triangle_count": len(result["triangles"]),
                    "latest_pattern": latest.pattern,
                    "latest_apex_angle": latest.apex_angle,
                    "latest_span": latest.span,
                    "price": klines[-1]["close"] if klines else 0,
                })
        except Exception as e:
            pass  # skip symbols that error

    results.sort(key=lambda x: x["triangle_count"], reverse=True)
    return {"data": results, "total_scanned": len(DEFAULT_PAIRS)}


# ── Simulator ────────────────────────────────────────────────

@app.get("/api/portfolio")
def portfolio():
    return get_portfolio()


@app.get("/api/transactions")
def transactions(limit: int = Query(50)):
    return {"transactions": get_transactions(limit)}


@app.get("/api/orders")
def orders():
    return {"orders": get_orders()}


@app.post("/api/trade/buy")
async def trade_buy(symbol: str, quantity: float):
    price_data = await fetch_ticker_price(symbol)
    price = float(price_data["price"])
    return place_market_buy(symbol, quantity, price)


@app.post("/api/trade/sell")
async def trade_sell(symbol: str, quantity: float):
    price_data = await fetch_ticker_price(symbol)
    price = float(price_data["price"])
    return place_market_sell(symbol, quantity, price)


@app.post("/api/portfolio/reset")
def portfolio_reset(starting_cash: float = 10000.0):
    return reset_portfolio(starting_cash)


# ── Bot ──────────────────────────────────────────────────────

@app.get("/api/bot/state")
def bot_state():
    return bot.get_state()


@app.post("/api/bot/start")
def bot_start():
    return bot.start()


@app.post("/api/bot/stop")
def bot_stop():
    return bot.stop()


@app.post("/api/bot/config")
def bot_config(
    timeframe: str = None,
    scan_interval: int = None,
    max_positions: int = None,
    risk_per_trade: float = None,
    min_apex_angle: float = None,
    max_apex_angle: float = None,
):
    kwargs = {}
    if timeframe is not None: kwargs["timeframe"] = timeframe
    if scan_interval is not None: kwargs["scan_interval"] = scan_interval
    if max_positions is not None: kwargs["max_positions"] = max_positions
    if risk_per_trade is not None: kwargs["risk_per_trade"] = risk_per_trade
    if min_apex_angle is not None: kwargs["min_apex_angle"] = min_apex_angle
    if max_apex_angle is not None: kwargs["max_apex_angle"] = max_apex_angle
    return bot.update_config(**kwargs)


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
