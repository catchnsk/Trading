"use client";

import { useEffect, useState } from "react";
import AppLayout from "@/components/layout/AppLayout";
import { getOrders, placeOrder, cancelOrder } from "@/lib/api";
import type { Order } from "@/types";

export default function OrdersPage() {
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);
  const [symbol, setSymbol] = useState("");
  const [side, setSide] = useState("buy");
  const [orderType, setOrderType] = useState("market");
  const [qty, setQty] = useState("1");
  const [limitPrice, setLimitPrice] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function loadOrders() {
    const o = await getOrders();
    setOrders(o);
    setLoading(false);
  }

  useEffect(() => {
    loadOrders();
  }, []);

  async function handlePlace(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await placeOrder({
        symbol: symbol.toUpperCase(),
        side,
        qty: parseFloat(qty),
        order_type: orderType,
        limit_price: limitPrice ? parseFloat(limitPrice) : undefined,
      });
      setSymbol("");
      setQty("1");
      setLimitPrice("");
      await loadOrders();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Order failed");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleCancel(orderId: number) {
    try {
      await cancelOrder(orderId);
      await loadOrders();
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : "Cancel failed");
    }
  }

  return (
    <AppLayout>
      <h2 className="text-xl font-bold mb-6">Orders</h2>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Order Form */}
        <div className="lg:col-span-1">
          <div className="bg-surface-card border border-gray-800 rounded-lg p-4">
            <h3 className="font-medium mb-4">Place Order</h3>

            {error && (
              <div className="bg-red-500/10 border border-red-500/30 text-red-400 px-3 py-2 rounded mb-3 text-sm">
                {error}
              </div>
            )}

            <form onSubmit={handlePlace} className="space-y-3">
              <div>
                <label className="block text-xs text-gray-500 mb-1">Symbol</label>
                <input
                  value={symbol}
                  onChange={(e) => setSymbol(e.target.value)}
                  placeholder="AAPL"
                  className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-gray-500 mb-1">Side</label>
                  <select
                    value={side}
                    onChange={(e) => setSide(e.target.value)}
                    className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none"
                  >
                    <option value="buy">Buy</option>
                    <option value="sell">Sell</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-gray-500 mb-1">Type</label>
                  <select
                    value={orderType}
                    onChange={(e) => setOrderType(e.target.value)}
                    className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none"
                  >
                    <option value="market">Market</option>
                    <option value="limit">Limit</option>
                    <option value="stop">Stop</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs text-gray-500 mb-1">Quantity</label>
                <input
                  type="number"
                  value={qty}
                  onChange={(e) => setQty(e.target.value)}
                  min="0.01"
                  step="0.01"
                  className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
                  required
                />
              </div>

              {(orderType === "limit" || orderType === "stop_limit") && (
                <div>
                  <label className="block text-xs text-gray-500 mb-1">Limit Price</label>
                  <input
                    type="number"
                    value={limitPrice}
                    onChange={(e) => setLimitPrice(e.target.value)}
                    step="0.01"
                    className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
                  />
                </div>
              )}

              <button
                type="submit"
                disabled={submitting}
                className={`w-full py-2 rounded text-sm font-medium transition-colors disabled:opacity-50 ${
                  side === "buy"
                    ? "bg-green-600 hover:bg-green-700 text-white"
                    : "bg-red-600 hover:bg-red-700 text-white"
                }`}
              >
                {submitting ? "Placing..." : `${side === "buy" ? "Buy" : "Sell"} ${symbol.toUpperCase() || "..."}`}
              </button>
            </form>
          </div>
        </div>

        {/* Order History */}
        <div className="lg:col-span-2">
          <div className="bg-surface-card border border-gray-800 rounded-lg">
            <div className="px-4 py-3 border-b border-gray-800">
              <h3 className="text-sm font-medium text-gray-400">Order History</h3>
            </div>
            {loading ? (
              <p className="p-4 text-sm text-gray-500 animate-pulse">Loading...</p>
            ) : orders.length === 0 ? (
              <p className="p-4 text-sm text-gray-500">No orders yet</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-gray-500 text-xs uppercase border-b border-gray-800">
                      <th className="px-4 py-3 text-left">Time</th>
                      <th className="px-4 py-3 text-left">Symbol</th>
                      <th className="px-4 py-3 text-left">Side</th>
                      <th className="px-4 py-3 text-right">Qty</th>
                      <th className="px-4 py-3 text-left">Type</th>
                      <th className="px-4 py-3 text-right">Filled</th>
                      <th className="px-4 py-3 text-left">Status</th>
                      <th className="px-4 py-3 text-right"></th>
                    </tr>
                  </thead>
                  <tbody>
                    {orders.map((o) => (
                      <tr key={o.id} className="border-b border-gray-800/50 hover:bg-surface-elevated">
                        <td className="px-4 py-3 text-gray-400 text-xs">
                          {new Date(o.created_at).toLocaleString()}
                        </td>
                        <td className="px-4 py-3 font-medium">{o.symbol}</td>
                        <td className={`px-4 py-3 ${o.side === "buy" ? "text-green-400" : "text-red-400"}`}>
                          {o.side.toUpperCase()}
                        </td>
                        <td className="px-4 py-3 text-right">{o.qty}</td>
                        <td className="px-4 py-3 text-gray-400">{o.order_type}</td>
                        <td className="px-4 py-3 text-right">
                          {o.filled_qty}/{o.qty}
                          {o.filled_avg_price ? ` @ $${o.filled_avg_price.toFixed(2)}` : ""}
                        </td>
                        <td className="px-4 py-3">
                          <StatusBadge status={o.status} />
                        </td>
                        <td className="px-4 py-3 text-right">
                          {["pending", "submitted", "partial"].includes(o.status) && (
                            <button
                              onClick={() => handleCancel(o.id)}
                              className="text-xs text-red-400 hover:text-red-300"
                            >
                              Cancel
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      </div>
    </AppLayout>
  );
}

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    filled: "bg-green-500/10 text-green-400",
    partial: "bg-yellow-500/10 text-yellow-400",
    submitted: "bg-blue-500/10 text-blue-400",
    pending: "bg-gray-500/10 text-gray-400",
    cancelled: "bg-gray-500/10 text-gray-500",
    rejected: "bg-red-500/10 text-red-400",
  };
  return (
    <span className={`text-xs px-2 py-0.5 rounded-full ${colors[status] || "bg-gray-500/10 text-gray-400"}`}>
      {status}
    </span>
  );
}
