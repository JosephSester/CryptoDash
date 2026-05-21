"use client";

import { useState } from "react";
import { scanTriangles } from "@/lib/api";
import Link from "next/link";

export default function ScannerPage() {
  const [results, setResults] = useState<any[]>([]);
  const [scanning, setScanning] = useState(false);
  const [interval, setInterval_] = useState("12h");
  const [totalScanned, setTotalScanned] = useState(0);

  const runScan = async () => {
    setScanning(true);
    try {
      const res = await scanTriangles(interval);
      setResults(res.data || []);
      setTotalScanned(res.total_scanned || 0);
    } catch (e) {
      console.error("Scan error:", e);
    } finally {
      setScanning(false);
    }
  };

  return (
    <div className="flex flex-col h-screen">
      <header className="border-b border-gray-800 px-6 py-3 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-4">
          <Link href="/" className="text-xl font-bold bg-gradient-to-r from-blue-400 to-purple-500 bg-clip-text text-transparent">
            CryptoDash
          </Link>
          <span className="text-xs text-gray-500">Triangle Scanner</span>
        </div>
        <nav className="flex items-center gap-4">
          <Link href="/" className="text-sm text-blue-400 hover:text-blue-300">Dashboard</Link>
          <Link href="/simulator" className="text-sm text-blue-400 hover:text-blue-300">Simulator</Link>
        </nav>
      </header>

      <div className="flex-1 p-6 overflow-y-auto">
        <div className="flex items-center gap-4 mb-6">
          <select
            className="bg-gray-900 border border-gray-700 text-sm rounded px-3 py-2 text-gray-300"
            value={interval}
            onChange={(e) => setInterval_(e.target.value)}
          >
            <option value="1h">1h</option>
            <option value="4h">4h</option>
            <option value="12h">12h</option>
            <option value="1d">1D</option>
          </select>
          <button
            onClick={runScan}
            disabled={scanning}
            className="bg-blue-600 hover:bg-blue-500 text-white px-6 py-2 rounded font-semibold text-sm disabled:opacity-50"
          >
            {scanning ? "Scanning..." : "Scan All Pairs"}
          </button>
          {totalScanned > 0 && (
            <span className="text-sm text-gray-400">
              Scanned {totalScanned} pairs — {results.length} with triangles
            </span>
          )}
        </div>

        {results.length > 0 && (
          <div className="border border-gray-800 rounded-lg overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-xs text-gray-500 uppercase border-b border-gray-800 bg-gray-900/50">
                  <th className="text-left px-4 py-3">Symbol</th>
                  <th className="text-right px-4 py-3">Price</th>
                  <th className="text-right px-4 py-3">Triangles</th>
                  <th className="text-left px-4 py-3">Latest Pattern</th>
                  <th className="text-right px-4 py-3">Apex Angle</th>
                  <th className="text-right px-4 py-3">Span</th>
                </tr>
              </thead>
              <tbody>
                {results.map((r: any) => (
                  <tr key={r.symbol} className="border-b border-gray-800/50 hover:bg-gray-800/30">
                    <td className="px-4 py-2 font-semibold text-white">{r.symbol}</td>
                    <td className="px-4 py-2 text-right font-mono">
                      ${r.price < 1 ? r.price.toFixed(6) : r.price.toFixed(2)}
                    </td>
                    <td className="px-4 py-2 text-right">
                      <span className="text-orange-400 font-bold">{r.triangle_count}</span>
                    </td>
                    <td className="px-4 py-2">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          r.latest_pattern === "ASCENDING"
                            ? "bg-green-900/50 text-green-400"
                            : r.latest_pattern === "DESCENDING"
                            ? "bg-red-900/50 text-red-400"
                            : r.latest_pattern === "SYMMETRIC"
                            ? "bg-blue-900/50 text-blue-400"
                            : "bg-yellow-900/50 text-yellow-400"
                        }`}
                      >
                        {r.latest_pattern}
                      </span>
                    </td>
                    <td className="px-4 py-2 text-right font-mono">{r.latest_apex_angle.toFixed(1)}</td>
                    <td className="px-4 py-2 text-right">{r.latest_span} bars</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {!scanning && results.length === 0 && totalScanned === 0 && (
          <div className="text-center text-gray-600 py-16">
            <div className="text-4xl mb-4">&#9650;</div>
            <div className="text-lg font-semibold mb-2">Triangle Scanner</div>
            <div className="text-sm">Scans all 25 crypto pairs for active triangle patterns</div>
          </div>
        )}
      </div>
    </div>
  );
}
