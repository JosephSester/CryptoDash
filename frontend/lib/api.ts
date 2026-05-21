const API_BASE = "http://localhost:8001";

async function fetchJson(path: string, options?: RequestInit) {
  const res = await fetch(`${API_BASE}${path}`, options);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

// Market Data
export const getPairs = () => fetchJson("/api/pairs");
export const getScreener = () => fetchJson("/api/screener");
export const getKlines = (symbol: string, interval = "12h", limit = 500) =>
  fetchJson(`/api/klines/${symbol}?interval=${interval}&limit=${limit}`);
export const getPrice = (symbol: string) => fetchJson(`/api/price/${symbol}`);
export const getStats = (symbol: string) => fetchJson(`/api/stats/${symbol}`);

// Triangle Detection
export const getTriangles = (symbol: string, interval = "12h") =>
  fetchJson(`/api/triangles/${symbol}?interval=${interval}`);
export const scanTriangles = (interval = "12h") =>
  fetchJson(`/api/scan/triangles?interval=${interval}`);

// Simulator
export const getPortfolio = () => fetchJson("/api/portfolio");
export const getTransactions = (limit = 50) =>
  fetchJson(`/api/transactions?limit=${limit}`);
export const getOrders = () => fetchJson("/api/orders");
export const tradeBuy = (symbol: string, quantity: number) =>
  fetchJson(`/api/trade/buy?symbol=${symbol}&quantity=${quantity}`, { method: "POST" });
export const tradeSell = (symbol: string, quantity: number) =>
  fetchJson(`/api/trade/sell?symbol=${symbol}&quantity=${quantity}`, { method: "POST" });
export const resetPortfolio = (cash = 10000) =>
  fetchJson(`/api/portfolio/reset?starting_cash=${cash}`, { method: "POST" });

// Bot
export const getBotState = () => fetchJson("/api/bot/state");
export const startBot = () => fetchJson("/api/bot/start", { method: "POST" });
export const stopBot = () => fetchJson("/api/bot/stop", { method: "POST" });
export const updateBotConfig = (params: Record<string, string | number>) => {
  const qs = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) qs.set(k, String(v));
  return fetchJson(`/api/bot/config?${qs}`, { method: "POST" });
};
