"use client";

import { useEffect, useState, useCallback } from "react";
import { getScreener, getTriangles } from "@/lib/api";
import CandlestickChart from "@/components/CandlestickChart";
import Link from "next/link";

interface CryptoRow {
  symbol: string;
  price: number;
  change_pct: number;
  high_24h: number;
  low_24h: number;
  volume: number;
  quote_volume: number;
  trades: number;
}

interface TriangleData {
  bars: any[];
  triangles: any[];
  pivots: number;
}

export default function Home() {
  const [data, setData] = useState<CryptoRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedSymbol, setSelectedSymbol] = useState<string | null>(null);
  const [chartData, setChartData] = useState<TriangleData | null>(null);
  const [chartLoading, setChartLoading] = useState(false);
  const [interval, setInterval_] = useState("12h");
  const [lastUpdate, setLastUpdate] = useState("");

  const fetchScreener = useCallback(async () => {
    try {
      const res = await getScreener();
      setData(res.data || []);
      setLastUpdate(new Date().toLocaleTimeString());
    } catch (e) {
      console.error("Screener fetch error:", e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchScreener();
    const timer = setInterval(fetchScreener, 15000);
    return () => clearInterval(timer);
  }, [fetchScreener]);

  const loadChart = async (symbol: string) => {
    setSelectedSymbol(symbol);
    setChartLoading(true);
    try {
      const res = await getTriangles(symbol, interval);
      setChartData(res);
    } catch (e) {
      console.error("Chart load error:", e);
    } finally {
      setChartLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-screen">
      {/* Header */}
      <header className="border-b border-gray-800 px-6 py-3 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-4">
          <h1 className="text-xl font-bold bg-gradient-to-r from-blue-400 to-purple-500 bg-clip-text text-transparent">
            CryptoDash
          </h1>
          <span className="text-xs text-gray-500">Triangle Breakout Strategy</span>
        </div>
        <nav className="flex items-center gap-4">
          <Link href="/simulator" className="text-sm text-blue-400 hover:text-blue-300">
            Simulator
          </Link>
          <Link href="/scanner" className="text-sm text-blue-400 hover:text-blue-300">
            Scanner
          </Link>
          <span className="text-xs text-gray-600">Updated: {lastUpdate}</span>
        </nav>
      </header>

      <div className="flex flex-1 min-h-0">
        {/* Left panel - Screener table */}
        <div className="w-[420px] flex-shrink-0 border-r border-gray-800 overflow-y-auto">
          <div className="px-4 py-2 border-b border-gray-800 flex items-center justify-between">
            <span className="text-xs text-gray-500 font-semibold uppercase tracking-wider">
              {data.length} Pairs
            </span>
            <select
              className="bg-gray-900 border border-gray-700 text-sm rounded px-2 py-1 text-gray-300"
              value={interval}
              onChange={(e) => setInterval_(e.target.value)}
            >
              <option value="1h">1h</option>
              <option value="4h">4h</option>
              <option value="12h">12h</option>
              <option value="1d">1D</option>
              <option value="1w">1W</option>
            </select>
          </div>
          {loading ? (
            <div className="p-8 text-center text-gray-500">Loading...</div>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="text-xs text-gray-500 uppercase border-b border-gray-800">
                  <th className="text-left px-4 py-2">Pair</th>
                  <th className="text-right px-4 py-2">Price</th>
                  <th className="text-right px-4 py-2">24h %</th>
                  <th className="text-right px-4 py-2">Volume</th>
                </tr>
              </thead>
              <tbody>
                {data.map((row) => (
                  <tr
                    key={row.symbol}
                    className={`border-b border-gray-800/50 cursor-pointer hover:bg-gray-800/50 transition ${
                      selectedSymbol === row.symbol ? "bg-blue-900/20" : ""
                    }`}
                    onClick={() => loadChart(row.symbol)}
                  >
                    <td className="px-4 py-2 font-semibold text-white">{row.symbol}</td>
                    <td className="px-4 py-2 text-right font-mono">
                      ${row.price < 1 ? row.price.toFixed(6) : row.price.toFixed(2)}
                    </td>
                    <td
                      className={`px-4 py-2 text-right font-bold ${
                        row.change_pct >= 0 ? "text-green-400" : "text-red-400"
                      }`}
                    >
                      {row.change_pct >= 0 ? "+" : ""}
                      {row.change_pct.toFixed(2)}%
                    </td>
                    <td className="px-4 py-2 text-right text-gray-400">
                      {row.volume >= 1_000_000
                        ? (row.volume / 1_000_000).toFixed(1) + "M"
                        : row.volume >= 1_000
                        ? (row.volume / 1_000).toFixed(1) + "K"
                        : row.volume.toFixed(0)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        {/* Right panel - Chart + Triangle Info */}
        <div className="flex-1 flex flex-col min-w-0 p-4 gap-4">
          {selectedSymbol && chartData ? (
            <>
              {/* Info bar */}
              <div className="flex items-center gap-6 bg-gray-900/50 border border-gray-800 rounded-lg px-4 py-3">
                <span className="text-lg font-bold text-blue-400">{selectedSymbol}</span>
                <span className="text-sm text-gray-400">{interval}</span>
                <div className="flex gap-4 ml-auto">
                  <div className="text-center">
                    <div className="text-lg font-bold text-orange-400">
                      {chartData.triangles?.length || 0}
                    </div>
                    <div className="text-[10px] text-gray-500 uppercase">Triangles</div>
                  </div>
                  <div className="text-center">
                    <div className="text-lg font-bold text-white">{chartData.pivots || 0}</div>
                    <div className="text-[10px] text-gray-500 uppercase">Pivots</div>
                  </div>
                  <div className="text-center">
                    <div className="text-lg font-bold text-white">{chartData.bars?.length || 0}</div>
                    <div className="text-[10px] text-gray-500 uppercase">Bars</div>
                  </div>
                </div>
              </div>

              {/* Chart */}
              {chartLoading ? (
                <div className="flex-1 flex items-center justify-center text-gray-500">
                  Loading chart...
                </div>
              ) : (
                <div className="flex-1 min-h-0">
                  <CandlestickChart
                    bars={chartData.bars || []}
                    triangles={chartData.triangles || []}
                    height={500}
                  />
                </div>
              )}

              {/* Triangle list */}
              {chartData.triangles && chartData.triangles.length > 0 && (
                <div className="border border-gray-800 rounded-lg overflow-auto max-h-48">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="text-gray-500 uppercase border-b border-gray-800 bg-gray-900/50">
                        <th className="px-3 py-2 text-left">#</th>
                        <th className="px-3 py-2 text-left">Pattern</th>
                        <th className="px-3 py-2 text-right">Apex Angle</th>
                        <th className="px-3 py-2 text-right">Span</th>
                        <th className="px-3 py-2 text-right">H1 Price</th>
                        <th className="px-3 py-2 text-right">L1 Price</th>
                        <th className="px-3 py-2 text-right">Height %</th>
                      </tr>
                    </thead>
                    <tbody>
                      {chartData.triangles.map((t: any, i: number) => (
                        <tr key={i} className="border-b border-gray-800/50 hover:bg-gray-800/30">
                          <td className="px-3 py-1.5 text-gray-400">{t.id}</td>
                          <td className="px-3 py-1.5">
                            <span
                              className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                t.pattern === "ASCENDING"
                                  ? "bg-green-900/50 text-green-400"
                                  : t.pattern === "DESCENDING"
                                  ? "bg-red-900/50 text-red-400"
                                  : t.pattern === "SYMMETRIC"
                                  ? "bg-blue-900/50 text-blue-400"
                                  : "bg-yellow-900/50 text-yellow-400"
                              }`}
                            >
                              {t.pattern}
                            </span>
                          </td>
                          <td className="px-3 py-1.5 text-right font-mono">{t.apex_angle.toFixed(1)}</td>
                          <td className="px-3 py-1.5 text-right">{t.span} bars</td>
                          <td className="px-3 py-1.5 text-right font-mono">${t.h1_price.toFixed(2)}</td>
                          <td className="px-3 py-1.5 text-right font-mono">${t.l1_price.toFixed(2)}</td>
                          <td className="px-3 py-1.5 text-right font-mono text-orange-400">
                            {(((t.h1_price - t.l1_price) / t.h1_price) * 100).toFixed(2)}%
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          ) : (
            <div className="flex-1 flex items-center justify-center text-gray-600">
              <div className="text-center">
                <div className="text-4xl mb-4">&#9650;</div>
                <div className="text-lg font-semibold mb-2">Select a crypto pair</div>
                <div className="text-sm">Click any pair to view its chart and detected triangle patterns</div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
