"""
Crypto trading simulator — virtual portfolio with Binance-style fees.
24/7 trading (no market hours), maker/taker fee model.
"""

from database import get_db
from datetime import datetime


MAKER_FEE = 0.001  # 0.1%
TAKER_FEE = 0.001  # 0.1%


def get_portfolio():
    conn = get_db()
    row = conn.execute("SELECT cash FROM portfolio WHERE id = 1").fetchone()
    cash = row["cash"] if row else 10000.0

    holdings = conn.execute("""
        SELECT id, symbol, quantity, avg_price, purchased_at, side
        FROM holdings ORDER BY purchased_at DESC
    """).fetchall()

    conn.close()
    return {
        "cash": round(cash, 2),
        "holdings": [dict(h) for h in holdings],
    }


def get_transactions(limit: int = 50):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM transactions ORDER BY timestamp DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_orders():
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM orders WHERE status = 'open' ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def place_market_buy(symbol: str, quantity: float, price: float):
    cost = quantity * price
    fee = cost * TAKER_FEE
    total = cost + fee

    conn = get_db()
    cash_row = conn.execute("SELECT cash FROM portfolio WHERE id = 1").fetchone()
    cash = cash_row["cash"]

    if total > cash:
        conn.close()
        return {"error": f"Insufficient funds. Need ${total:.2f}, have ${cash:.2f}"}

    conn.execute("UPDATE portfolio SET cash = cash - ? WHERE id = 1", (total,))

    existing = conn.execute(
        "SELECT id, quantity, avg_price FROM holdings WHERE symbol = ? AND side = 'long'",
        (symbol,)
    ).fetchone()

    if existing:
        new_qty = existing["quantity"] + quantity
        new_avg = ((existing["quantity"] * existing["avg_price"]) + cost) / new_qty
        conn.execute(
            "UPDATE holdings SET quantity = ?, avg_price = ? WHERE id = ?",
            (new_qty, new_avg, existing["id"])
        )
    else:
        conn.execute(
            "INSERT INTO holdings (symbol, quantity, avg_price, side) VALUES (?, ?, ?, 'long')",
            (symbol, quantity, price)
        )

    conn.execute(
        "INSERT INTO transactions (symbol, action, quantity, price, fee) VALUES (?, 'BUY', ?, ?, ?)",
        (symbol, quantity, price, fee)
    )

    conn.commit()
    conn.close()
    return {"success": True, "cost": round(cost, 2), "fee": round(fee, 2), "total": round(total, 2)}


def place_market_sell(symbol: str, quantity: float, price: float):
    conn = get_db()

    holding = conn.execute(
        "SELECT id, quantity, avg_price FROM holdings WHERE symbol = ? AND side = 'long'",
        (symbol,)
    ).fetchone()

    if not holding or holding["quantity"] < quantity:
        conn.close()
        avail = holding["quantity"] if holding else 0
        return {"error": f"Insufficient holdings. Have {avail}, trying to sell {quantity}"}

    proceeds = quantity * price
    fee = proceeds * TAKER_FEE
    net = proceeds - fee

    conn.execute("UPDATE portfolio SET cash = cash + ? WHERE id = 1", (net,))

    new_qty = holding["quantity"] - quantity
    if new_qty < 1e-10:
        conn.execute("DELETE FROM holdings WHERE id = ?", (holding["id"],))
    else:
        conn.execute("UPDATE holdings SET quantity = ? WHERE id = ?", (new_qty, holding["id"]))

    conn.execute(
        "INSERT INTO transactions (symbol, action, quantity, price, fee) VALUES (?, 'SELL', ?, ?, ?)",
        (symbol, quantity, price, fee)
    )

    pnl = (price - holding["avg_price"]) * quantity - fee
    conn.commit()
    conn.close()
    return {"success": True, "proceeds": round(proceeds, 2), "fee": round(fee, 2),
            "net": round(net, 2), "pnl": round(pnl, 2)}


def reset_portfolio(starting_cash: float = 10000.0):
    conn = get_db()
    conn.execute("DELETE FROM holdings")
    conn.execute("DELETE FROM transactions")
    conn.execute("DELETE FROM orders")
    conn.execute("UPDATE portfolio SET cash = ? WHERE id = 1", (starting_cash,))
    conn.commit()
    conn.close()
    return {"success": True, "cash": starting_cash}
