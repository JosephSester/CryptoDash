"""
Triangle breakout bot — scans for triangle patterns on crypto pairs,
enters on confirmed breakouts, manages positions with TP/SL.
"""

import asyncio
import threading
import time
import logging
from datetime import datetime
from dataclasses import dataclass
from typing import Optional

from database import get_db
from binance_api import fetch_klines, fetch_ticker_price, DEFAULT_PAIRS
from triangle_detector import detect_triangles, Bar, DetectOptions
from simulator import place_market_buy, place_market_sell

logger = logging.getLogger("bot")
logging.basicConfig(level=logging.INFO)


@dataclass
class BotConfig:
    running: bool = False
    mode: str = "triangle_breakout"
    scan_interval: int = 60  # seconds between scans
    timeframe: str = "12h"
    max_positions: int = 5
    risk_per_trade: float = 0.02  # 2% of portfolio per trade
    min_apex_angle: float = 10.0
    max_apex_angle: float = 70.0
    zig_min: int = 1
    zig_max: int = 8


class TriangleBot:
    def __init__(self):
        self.config = BotConfig()
        self.thread: Optional[threading.Thread] = None
        self.activity_log: list = []
        self.active_signals: list = []

    def log(self, msg: str):
        entry = {"time": datetime.now().isoformat(), "message": msg}
        self.activity_log.append(entry)
        if len(self.activity_log) > 200:
            self.activity_log = self.activity_log[-200:]
        logger.info(msg)

    def get_state(self) -> dict:
        conn = get_db()
        row = conn.execute("SELECT * FROM bot_state WHERE id = 1").fetchone()
        conn.close()
        return {
            "running": self.config.running,
            "mode": self.config.mode,
            "timeframe": self.config.timeframe,
            "scan_interval": self.config.scan_interval,
            "max_positions": self.config.max_positions,
            "risk_per_trade": self.config.risk_per_trade,
            "min_apex_angle": self.config.min_apex_angle,
            "max_apex_angle": self.config.max_apex_angle,
            "active_signals": len(self.active_signals),
            "log": self.activity_log[-20:],
        }

    def start(self):
        if self.config.running:
            return {"error": "Bot is already running"}
        self.config.running = True
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        self.log("Bot started — scanning for triangle breakouts")
        self._save_state()
        return {"success": True}

    def stop(self):
        if not self.config.running:
            return {"error": "Bot is not running"}
        self.config.running = False
        self.log("Bot stopped")
        self._save_state()
        return {"success": True}

    def update_config(self, **kwargs):
        for key, val in kwargs.items():
            if hasattr(self.config, key) and key != "running":
                setattr(self.config, key, val)
        self._save_state()
        return {"success": True, "config": self.get_state()}

    def _save_state(self):
        conn = get_db()
        conn.execute(
            "UPDATE bot_state SET running = ?, mode = ?, max_positions = ?, risk_per_trade = ? WHERE id = 1",
            (1 if self.config.running else 0, self.config.mode,
             self.config.max_positions, self.config.risk_per_trade)
        )
        conn.commit()
        conn.close()

    def _run_loop(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        while self.config.running:
            try:
                loop.run_until_complete(self._scan_cycle())
            except Exception as e:
                self.log(f"Scan error: {e}")
            time.sleep(self.config.scan_interval)
        loop.close()

    async def _scan_cycle(self):
        self.log(f"Scanning {len(DEFAULT_PAIRS)} pairs on {self.config.timeframe}...")

        conn = get_db()
        holdings = conn.execute("SELECT symbol FROM holdings WHERE side = 'long'").fetchall()
        held_symbols = {h["symbol"] for h in holdings}
        num_positions = len(held_symbols)
        conn.close()

        if num_positions >= self.config.max_positions:
            self.log(f"Max positions reached ({num_positions}/{self.config.max_positions}), checking exits only")
            await self._check_exits(held_symbols)
            return

        opts = DetectOptions(
            zig_min=self.config.zig_min,
            zig_max=self.config.zig_max,
            apex_min=self.config.min_apex_angle,
            apex_max=self.config.max_apex_angle,
            mode="fast",
        )

        for symbol in DEFAULT_PAIRS:
            if not self.config.running:
                break
            if symbol in held_symbols:
                continue
            if num_positions >= self.config.max_positions:
                break

            try:
                klines = await fetch_klines(symbol, self.config.timeframe, limit=500)
                bars = [Bar(time=k["time"], open=k["open"], high=k["high"],
                            low=k["low"], close=k["close"], volume=k["volume"])
                        for k in klines]

                result = detect_triangles(bars, opts)
                triangles = result["triangles"]

                if not triangles:
                    continue

                # Check the most recent triangle for breakout
                tri = triangles[-1]
                last_bar = bars[-1]
                prev_bar = bars[-2] if len(bars) > 1 else bars[-1]

                upper_at_last = (tri.h1_price +
                    (tri.h2_price - tri.h1_price) / (tri.h2_bar - tri.h1_bar) *
                    (len(bars) - 1 - tri.h1_bar)) if tri.h2_bar != tri.h1_bar else tri.h1_price
                lower_at_last = (tri.l1_price +
                    (tri.l2_price - tri.l1_price) / (tri.l2_bar - tri.l1_bar) *
                    (len(bars) - 1 - tri.l1_bar)) if tri.l2_bar != tri.l1_bar else tri.l1_price

                # Check for upward breakout
                if last_bar.close > upper_at_last and prev_bar.close <= upper_at_last:
                    triangle_height = tri.h1_price - tri.l1_price
                    target = last_bar.close + triangle_height
                    stop = lower_at_last

                    # Calculate avg volume inside triangle vs breakout bar
                    tri_start = min(tri.h1_bar, tri.l1_bar)
                    tri_end = max(tri.h2_bar, tri.l2_bar)
                    inside_vols = [b.volume for b in bars[tri_start:tri_end + 1] if b.volume > 0]
                    avg_vol = sum(inside_vols) / len(inside_vols) if inside_vols else 0

                    if avg_vol > 0 and last_bar.volume < avg_vol * 1.2:
                        self.log(f"{symbol}: breakout detected but volume weak ({last_bar.volume:.0f} vs avg {avg_vol:.0f})")
                        continue

                    self.log(f"{symbol}: BREAKOUT UP detected! {tri.pattern} triangle, "
                             f"price={last_bar.close:.4f}, target={target:.4f}, stop={stop:.4f}")

                    # Size the position
                    portfolio = self._get_cash()
                    risk_amount = portfolio * self.config.risk_per_trade
                    price_risk = last_bar.close - stop
                    if price_risk <= 0:
                        continue
                    quantity = risk_amount / price_risk

                    result = place_market_buy(symbol, quantity, last_bar.close)
                    if result.get("success"):
                        self.log(f"{symbol}: BOUGHT {quantity:.4f} @ {last_bar.close:.4f} "
                                 f"(cost=${result['total']:.2f})")
                        self._save_signal(symbol, tri, "long", last_bar.close, target, stop)
                        num_positions += 1
                    else:
                        self.log(f"{symbol}: buy failed — {result.get('error')}")

                # Check for downward breakout
                elif last_bar.close < lower_at_last and prev_bar.close >= lower_at_last:
                    self.log(f"{symbol}: BREAKOUT DOWN detected ({tri.pattern}), "
                             f"skipping — short selling not yet implemented")

            except Exception as e:
                self.log(f"{symbol}: error — {e}")

        await self._check_exits(held_symbols)
        self.log(f"Scan complete. Positions: {num_positions}/{self.config.max_positions}")

    async def _check_exits(self, held_symbols: set):
        """Check TP/SL for open positions."""
        conn = get_db()
        signals = conn.execute(
            "SELECT * FROM triangle_signals WHERE status = 'active'"
        ).fetchall()
        conn.close()

        for sig in signals:
            symbol = sig["symbol"]
            if symbol not in held_symbols:
                continue

            try:
                price_data = await fetch_ticker_price(symbol)
                current_price = float(price_data["price"])
                target = sig["target_price"]
                stop = sig["stop_price"]

                if current_price >= target:
                    self.log(f"{symbol}: TARGET HIT at {current_price:.4f} (target={target:.4f})")
                    self._exit_position(symbol, current_price, "target_hit")
                elif current_price <= stop:
                    self.log(f"{symbol}: STOP LOSS at {current_price:.4f} (stop={stop:.4f})")
                    self._exit_position(symbol, current_price, "stop_loss")
            except Exception as e:
                self.log(f"{symbol}: exit check error — {e}")

    def _exit_position(self, symbol: str, price: float, reason: str):
        conn = get_db()
        holding = conn.execute(
            "SELECT quantity FROM holdings WHERE symbol = ? AND side = 'long'",
            (symbol,)
        ).fetchone()
        conn.close()

        if holding:
            result = place_market_sell(symbol, holding["quantity"], price)
            if result.get("success"):
                self.log(f"{symbol}: SOLD — {reason}, PnL=${result['pnl']:.2f}")
                conn = get_db()
                conn.execute(
                    "UPDATE triangle_signals SET status = ?, resolved_at = ? WHERE symbol = ? AND status = 'active'",
                    (reason, datetime.now().isoformat(), symbol)
                )
                conn.commit()
                conn.close()

    def _get_cash(self) -> float:
        conn = get_db()
        row = conn.execute("SELECT cash FROM portfolio WHERE id = 1").fetchone()
        conn.close()
        return row["cash"] if row else 0

    def _save_signal(self, symbol, tri, direction, entry_price, target, stop):
        conn = get_db()
        conn.execute("""
            INSERT INTO triangle_signals
            (symbol, timeframe, pattern, h1_bar, h1_price, h2_bar, h2_price,
             l1_bar, l1_price, l2_bar, l2_price, apex_angle, apex_bar,
             breakout_dir, breakout_price, target_price, stop_price)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (symbol, self.config.timeframe, tri.pattern,
              tri.h1_bar, tri.h1_price, tri.h2_bar, tri.h2_price,
              tri.l1_bar, tri.l1_price, tri.l2_bar, tri.l2_price,
              tri.apex_angle, tri.apex_bar,
              direction, entry_price, target, stop))
        conn.commit()
        conn.close()
        self.active_signals.append({"symbol": symbol, "direction": direction})


# Global bot instance
bot = TriangleBot()
