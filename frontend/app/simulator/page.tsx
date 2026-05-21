"use client";

import { useEffect, useState, useCallback } from "react";
import {
  getPortfolio, getTransactions, tradeBuy, tradeSell, resetPortfolio,
  getBotState, startBot, stopBot, getPrice
} from "@/lib/api";
import Link from "next/link";

export default function SimulatorPage() {
  const [portfolio, setPortfolio] = useState<any>(null);
  const [transactions, setTransactions] = useState<any[]>([]);
  const [botState, setBotState] = useState<any>(null);
  const [tab, setTab] = useState<"portfolio" | "trade" | "history" | "bot">("portfolio");
  const [tradeSymbol, setTradeSymbol] = useState("BTCUSDT");
  const [tradeQty, setTradeQty] = useState("");
  const [tradeMsg, setTradeMsg] = useState("");
  const [currentPrice, setCurrentPrice] = useState<number | null>(null);
  const [lastUpdate, setLastUpdate] = useState("");

  const refresh = useCallback(async () => {
    try {
      const [p, t, b] = await Promise.all([
        getPortfolio(),
        getTransactions(),
        getBotState(),
      ]);
      setPortfolio(p);
      setTransactions(t.transactions || []);
      setBotState(b);
      setLastUpdate(new Date().toLocaleTimeString());
    } catch (e) {
      console.error("Refresh error:", e);
    }
  }, []);

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 15000);
    return () => clearInterval(timer);
  }, [refresh]);

  const fetchPrice = async () => {
    try {
      const data = await getPrice(tradeSymbol);
      setCurrentPrice(parseFloat(data.price));
    } catch { setCurrentPrice(null); }
  };

  useEffect(() => { fetchPrice(); }, [tradeSymbol]);

  const handleBuy = async () => {
    const qty = parseFloat(tradeQty);
    if (!qty || qty <= 0) return setTradeMsg("Enter a valid quantity");
    const res = await tradeBuy(tradeSymbol, qty);
    setTradeMsg(res.error || `Bought! Cost: $${res.total} (fee: $${res.fee})`);
    refresh();
  };

  const handleSell = async () => {
    const qty = parseFloat(tradeQty);
    if (!qty || qty <= 0) return setTradeMsg("Enter a valid quantity");
    const res = await tradeSell(tradeSymbol, qty);
    setTradeMsg(res.error || `Sold! Net: $${res.net} PnL: $${res.pnl}`);
    refresh();
  };

  const handleReset = async () => {
    if (confirm("Reset portfolio to $10,000?")) {
      await resetPortfolio();
      refresh();
    }
  };

  const totalValue = portfolio
    ? portfolio.cash + (portfolio.holdings || []).reduce(
        (sum: number, h: any) => sum + h.quantity * h.avg_price, 0
      )
    : 0;

  return (
    <div className="flex flex-col h-screen">
      <header className="border-b border-gray-800 px-6 py-3 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-4">
          <Link href="/" className="text-xl font-bold bg-gradient-to-r from-blue-400 to-purple-500 bg-clip-text text-transparent">
            CryptoDash
          </Link>
          <span className="text-xs text-gray-500">Simulator</span>
        </div>
        <span className="text-xs text-gray-600">Updated: {lastUpdate}</span>
      </header>

      <div className="flex-1 p-6 overflow-y-auto">
        {/* Portfolio summary */}
        <div className="flex gap-4 mb-6">
          <div className="bg-gray-900 border border-gray-800 rounded-lg px-6 py-4 flex-1">
            <div className="text-xs text-gray-500 uppercase">Cash</div>
            <div className="text-2xl font-bold text-white">${portfolio?.cash?.toFixed(2) || "0.00"}</div>
          </div>
          <div className="bg-gray-900 border border-gray-800 rounded-lg px-6 py-4 flex-1">
            <div className="text-xs text-gray-500 uppercase">Portfolio Value</div>
            <div className="text-2xl font-bold text-orange-400">${totalValue.toFixed(2)}</div>
          </div>
          <div className="bg-gray-900 border border-gray-800 rounded-lg px-6 py-4 flex-1">
            <div className="text-xs text-gray-500 uppercase">Holdings</div>
            <div className="text-2xl font-bold text-white">{portfolio?.holdings?.length || 0}</div>
          </div>
          <div className="bg-gray-900 border border-gray-800 rounded-lg px-6 py-4 flex-1">
            <div className="text-xs text-gray-500 uppercase">Bot</div>
            <div className={`text-2xl font-bold ${botState?.running ? "text-green-400" : "text-gray-500"}`}>
              {botState?.running ? "RUNNING" : "STOPPED"}
            </div>
          </div>
        </div>

        {/* Tabs */}
        <div className="flex gap-1 mb-4">
          {(["portfolio", "trade", "history", "bot"] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-2 rounded-t text-sm font-semibold capitalize ${
                tab === t ? "bg-gray-800 text-white" : "text-gray-500 hover:text-gray-300"
              }`}
            >
              {t}
            </button>
          ))}
        </div>

        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          {/* Portfolio Tab */}
          {tab === "portfolio" && (
            <div>
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-sm font-semibold text-gray-400 uppercase">Holdings</h2>
                <button onClick={handleReset} className="text-xs text-red-400 hover:text-red-300">
                  Reset Portfolio
                </button>
              </div>
              {portfolio?.holdings?.length > 0 ? (
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-xs text-gray-500 uppercase border-b border-gray-800">
                      <th className="text-left py-2">Symbol</th>
                      <th className="text-right py-2">Qty</th>
                      <th className="text-right py-2">Avg Price</th>
                      <th className="text-right py-2">Value</th>
                      <th className="text-right py-2">Side</th>
                    </tr>
                  </thead>
                  <tbody>
                    {portfolio.holdings.map((h: any) => (
                      <tr key={h.id} className="border-b border-gray-800/50">
                        <td className="py-2 font-semibold text-white">{h.symbol}</td>
                        <td className="py-2 text-right font-mono">{h.quantity.toFixed(6)}</td>
                        <td className="py-2 text-right font-mono">${h.avg_price.toFixed(2)}</td>
                        <td className="py-2 text-right font-mono text-orange-400">
                          ${(h.quantity * h.avg_price).toFixed(2)}
                        </td>
                        <td className="py-2 text-right">
                          <span className={`text-xs font-bold ${h.side === "long" ? "text-green-400" : "text-red-400"}`}>
                            {h.side.toUpperCase()}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <div className="text-center text-gray-600 py-8">No holdings yet</div>
              )}
            </div>
          )}

          {/* Trade Tab */}
          {tab === "trade" && (
            <div className="max-w-md">
              <div className="space-y-4">
                <div>
                  <label className="text-xs text-gray-500 uppercase block mb-1">Symbol</label>
                  <input
                    className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-white"
                    value={tradeSymbol}
                    onChange={(e) => setTradeSymbol(e.target.value.toUpperCase())}
                    onBlur={fetchPrice}
                  />
                  {currentPrice && (
                    <div className="text-xs text-gray-400 mt-1">Current: ${currentPrice.toFixed(4)}</div>
                  )}
                </div>
                <div>
                  <label className="text-xs text-gray-500 uppercase block mb-1">Quantity</label>
                  <input
                    type="number"
                    className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-white"
                    value={tradeQty}
                    onChange={(e) => setTradeQty(e.target.value)}
                    placeholder="0.001"
                    step="any"
                  />
                </div>
                <div className="flex gap-2">
                  <button onClick={handleBuy} className="flex-1 bg-green-700 hover:bg-green-600 text-white py-2 rounded font-semibold">
                    Buy
                  </button>
                  <button onClick={handleSell} className="flex-1 bg-red-700 hover:bg-red-600 text-white py-2 rounded font-semibold">
                    Sell
                  </button>
                </div>
                {tradeMsg && <div className="text-sm text-yellow-400">{tradeMsg}</div>}
              </div>
            </div>
          )}

          {/* History Tab */}
          {tab === "history" && (
            <div>
              <h2 className="text-sm font-semibold text-gray-400 uppercase mb-4">Transaction History</h2>
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-xs text-gray-500 uppercase border-b border-gray-800">
                    <th className="text-left py-2">Time</th>
                    <th className="text-left py-2">Symbol</th>
                    <th className="text-left py-2">Action</th>
                    <th className="text-right py-2">Qty</th>
                    <th className="text-right py-2">Price</th>
                    <th className="text-right py-2">Fee</th>
                  </tr>
                </thead>
                <tbody>
                  {transactions.map((t: any) => (
                    <tr key={t.id} className="border-b border-gray-800/50">
                      <td className="py-1.5 text-xs text-gray-400">{t.timestamp}</td>
                      <td className="py-1.5 font-semibold text-white">{t.symbol}</td>
                      <td className={`py-1.5 font-bold text-xs ${t.action === "BUY" ? "text-green-400" : "text-red-400"}`}>
                        {t.action}
                      </td>
                      <td className="py-1.5 text-right font-mono">{t.quantity.toFixed(6)}</td>
                      <td className="py-1.5 text-right font-mono">${t.price.toFixed(4)}</td>
                      <td className="py-1.5 text-right font-mono text-gray-500">${t.fee.toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {transactions.length === 0 && (
                <div className="text-center text-gray-600 py-8">No transactions yet</div>
              )}
            </div>
          )}

          {/* Bot Tab */}
          {tab === "bot" && (
            <div>
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-sm font-semibold text-gray-400 uppercase">Triangle Breakout Bot</h2>
                <div className="flex gap-2">
                  <button
                    onClick={async () => { await startBot(); refresh(); }}
                    className="bg-green-700 hover:bg-green-600 text-white px-4 py-1.5 rounded text-sm font-semibold"
                    disabled={botState?.running}
                  >
                    Start
                  </button>
                  <button
                    onClick={async () => { await stopBot(); refresh(); }}
                    className="bg-red-700 hover:bg-red-600 text-white px-4 py-1.5 rounded text-sm font-semibold"
                    disabled={!botState?.running}
                  >
                    Stop
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4 mb-6">
                <div className="bg-gray-800 rounded p-3">
                  <div className="text-xs text-gray-500">Mode</div>
                  <div className="text-white font-semibold">{botState?.mode || "—"}</div>
                </div>
                <div className="bg-gray-800 rounded p-3">
                  <div className="text-xs text-gray-500">Timeframe</div>
                  <div className="text-white font-semibold">{botState?.timeframe || "—"}</div>
                </div>
                <div className="bg-gray-800 rounded p-3">
                  <div className="text-xs text-gray-500">Max Positions</div>
                  <div className="text-white font-semibold">{botState?.max_positions || "—"}</div>
                </div>
                <div className="bg-gray-800 rounded p-3">
                  <div className="text-xs text-gray-500">Risk Per Trade</div>
                  <div className="text-white font-semibold">
                    {botState?.risk_per_trade ? (botState.risk_per_trade * 100).toFixed(1) + "%" : "—"}
                  </div>
                </div>
                <div className="bg-gray-800 rounded p-3">
                  <div className="text-xs text-gray-500">Apex Angle Range</div>
                  <div className="text-white font-semibold">
                    {botState?.min_apex_angle || "—"} - {botState?.max_apex_angle || "—"}
                  </div>
                </div>
                <div className="bg-gray-800 rounded p-3">
                  <div className="text-xs text-gray-500">Active Signals</div>
                  <div className="text-orange-400 font-semibold">{botState?.active_signals || 0}</div>
                </div>
              </div>

              <h3 className="text-xs text-gray-500 uppercase mb-2">Activity Log</h3>
              <div className="bg-gray-800 rounded p-3 max-h-64 overflow-y-auto font-mono text-xs">
                {botState?.log?.length > 0 ? (
                  botState.log.map((entry: any, i: number) => (
                    <div key={i} className="py-0.5">
                      <span className="text-gray-500">{entry.time?.split("T")[1]?.slice(0, 8)}</span>{" "}
                      <span className="text-gray-300">{entry.message}</span>
                    </div>
                  ))
                ) : (
                  <div className="text-gray-600">No activity yet. Start the bot to begin scanning.</div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
