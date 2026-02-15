const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const API_PREFIX = `${API_URL}/api/v1`;

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("access_token");
}

function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("refresh_token");
}

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = getRefreshToken();
  if (!refreshToken) return null;

  try {
    const res = await fetch(`${API_PREFIX}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (!res.ok) return null;
    const data = await res.json();
    localStorage.setItem("access_token", data.access_token);
    localStorage.setItem("refresh_token", data.refresh_token);
    return data.access_token;
  } catch {
    return null;
  }
}

async function apiFetch(path: string, options: RequestInit = {}): Promise<Response> {
  let token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let res = await fetch(`${API_PREFIX}${path}`, { ...options, headers });

  if (res.status === 401 && token) {
    const newToken = await refreshAccessToken();
    if (newToken) {
      headers["Authorization"] = `Bearer ${newToken}`;
      res = await fetch(`${API_PREFIX}${path}`, { ...options, headers });
    } else {
      localStorage.removeItem("access_token");
      localStorage.removeItem("refresh_token");
      window.location.href = "/login";
    }
  }

  return res;
}

// ─── Auth ───
export async function login(username: string, password: string) {
  const res = await fetch(`${API_PREFIX}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) throw new Error((await res.json()).detail || "Login failed");
  const data = await res.json();
  localStorage.setItem("access_token", data.access_token);
  localStorage.setItem("refresh_token", data.refresh_token);
  return data;
}

export async function register(username: string, email: string, password: string) {
  const res = await fetch(`${API_PREFIX}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, email, password }),
  });
  if (!res.ok) throw new Error((await res.json()).detail || "Registration failed");
  return res.json();
}

export async function getMe() {
  const res = await apiFetch("/auth/me");
  if (!res.ok) throw new Error("Not authenticated");
  return res.json();
}

export function logout() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
  window.location.href = "/login";
}

// ─── Portfolio ───
export async function getAccount() {
  const res = await apiFetch("/portfolio/account");
  if (!res.ok) return null;
  return res.json();
}

export async function getPositions() {
  const res = await apiFetch("/portfolio/positions");
  if (!res.ok) return [];
  return res.json();
}

// ─── Watchlists ───
export async function getWatchlists() {
  const res = await apiFetch("/watchlists");
  if (!res.ok) return [];
  return res.json();
}

export async function createWatchlist(name: string) {
  const res = await apiFetch("/watchlists", {
    method: "POST",
    body: JSON.stringify({ name }),
  });
  if (!res.ok) throw new Error("Failed to create watchlist");
  return res.json();
}

export async function deleteWatchlist(id: number) {
  await apiFetch(`/watchlists/${id}`, { method: "DELETE" });
}

export async function addWatchlistItem(watchlistId: number, symbol: string) {
  const res = await apiFetch(`/watchlists/${watchlistId}/items`, {
    method: "POST",
    body: JSON.stringify({ symbol }),
  });
  if (!res.ok) throw new Error((await res.json()).detail || "Failed to add symbol");
  return res.json();
}

export async function removeWatchlistItem(watchlistId: number, symbol: string) {
  await apiFetch(`/watchlists/${watchlistId}/items/${symbol}`, { method: "DELETE" });
}

// ─── Orders ───
export async function getOrders(status?: string) {
  const params = status ? `?status=${status}` : "";
  const res = await apiFetch(`/orders${params}`);
  if (!res.ok) return [];
  return res.json();
}

export async function placeOrder(order: {
  symbol: string;
  side: string;
  qty: number;
  order_type: string;
  limit_price?: number;
  stop_price?: number;
}) {
  const res = await apiFetch("/orders", {
    method: "POST",
    body: JSON.stringify(order),
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Order placement failed");
  }
  return res.json();
}

export async function cancelOrder(orderId: number) {
  const res = await apiFetch(`/orders/${orderId}`, { method: "DELETE" });
  if (!res.ok) throw new Error("Cancel failed");
  return res.json();
}

// ─── Market Data ───
export async function getQuote(symbol: string) {
  const res = await apiFetch(`/market/quote/${symbol}`);
  if (!res.ok) return null;
  return res.json();
}

export async function getMultiQuotes(symbols: string[]) {
  const res = await apiFetch(`/market/quotes?symbols=${symbols.join(",")}`);
  if (!res.ok) return {};
  return res.json();
}

export async function getBars(symbol: string, timeframe = "1Min", limit = 100) {
  const res = await apiFetch(`/market/bars/${symbol}?timeframe=${timeframe}&limit=${limit}`);
  if (!res.ok) return [];
  return res.json();
}

// ─── Strategies ───
export async function getStrategies() {
  const res = await apiFetch("/strategies");
  if (!res.ok) return [];
  return res.json();
}

export async function createStrategy(data: {
  name: string;
  description?: string;
  strategy_type: string;
  config: Record<string, unknown>;
  max_position_size?: number;
  max_notional_per_trade?: number;
}) {
  const res = await apiFetch("/strategies", {
    method: "POST",
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to create strategy");
  return res.json();
}

export async function updateStrategy(id: number, data: Record<string, unknown>) {
  const res = await apiFetch(`/strategies/${id}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to update strategy");
  return res.json();
}

export async function deleteStrategy(id: number) {
  await apiFetch(`/strategies/${id}`, { method: "DELETE" });
}

export async function getStrategyRuns(strategyId: number) {
  const res = await apiFetch(`/strategies/${strategyId}/runs`);
  if (!res.ok) return [];
  return res.json();
}

export async function getStrategySignals(strategyId: number) {
  const res = await apiFetch(`/strategies/${strategyId}/signals`);
  if (!res.ok) return [];
  return res.json();
}

export async function activateKillSwitch() {
  const res = await apiFetch("/strategies/kill-switch", { method: "POST" });
  if (!res.ok) throw new Error("Kill switch activation failed");
  return res.json();
}

export async function resetKillSwitch() {
  const res = await apiFetch("/strategies/kill-switch/reset", { method: "POST" });
  if (!res.ok) throw new Error("Kill switch reset failed");
  return res.json();
}

// ─── Settings ───
export async function getRiskSettings() {
  const res = await apiFetch("/settings/risk");
  if (!res.ok) return null;
  return res.json();
}

export async function updateRiskSettings(data: Record<string, unknown>) {
  const res = await apiFetch("/settings/risk", {
    method: "PUT",
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error((await res.json()).detail || "Update failed");
  return res.json();
}

// ─── Audit ───
export async function getAuditEvents(eventType?: string, limit = 100) {
  const params = new URLSearchParams({ limit: String(limit) });
  if (eventType) params.set("event_type", eventType);
  const res = await apiFetch(`/audit?${params}`);
  if (!res.ok) return [];
  return res.json();
}
