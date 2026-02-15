"use client";

import { useEffect, useState } from "react";
import AppLayout from "@/components/layout/AppLayout";
import { getAccount, getPositions, getBars } from "@/lib/api";
import { useAppStore } from "@/store/store";
import type { Account, Position, Bar } from "@/types";
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from "recharts";

export default function DashboardPage() {
  const { account, setAccount, positions, setPositions } = useAppStore();
  const [equityCurve, setEquityCurve] = useState<{ time: string; value: number }[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const [acct, pos] = await Promise.all([getAccount(), getPositions()]);
        setAccount(acct);
        setPositions(pos || []);

        // Simulated equity curve from SPY bars
        const bars: Bar[] = await getBars("SPY", "1Min", 60);
        const base = acct?.equity || 100000;
        setEquityCurve(
          bars.map((b, i) => ({
            time: new Date(b.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
            value: Math.round(base + (b.close - bars[0].close) * 100),
          }))
        );
      } catch (err) {
        console.error("Dashboard load error:", err);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [setAccount, setPositions]);

  if (loading) {
    return (
      <AppLayout>
        <div className="animate-pulse text-gray-400">Loading dashboard...</div>
      </AppLayout>
    );
  }

  const totalUnrealizedPL = positions.reduce((acc, p) => acc + p.unrealized_pl, 0);

  return (
    <AppLayout>
      <h2 className="text-xl font-bold mb-6">Dashboard</h2>

      {/* Account Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
        <StatCard label="Equity" value={fmt(account?.equity)} />
        <StatCard label="Buying Power" value={fmt(account?.buying_power)} />
        <StatCard label="Cash" value={fmt(account?.cash)} />
        <StatCard
          label="Unrealized P&L"
          value={fmt(totalUnrealizedPL)}
          color={totalUnrealizedPL >= 0 ? "text-green-400" : "text-red-400"}
        />
      </div>

      {/* Equity Curve */}
      <div className="bg-surface-card border border-gray-800 rounded-lg p-4 mb-8">
        <h3 className="text-sm font-medium text-gray-400 mb-4">Portfolio Value</h3>
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={equityCurve}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2a2d3a" />
            <XAxis dataKey="time" tick={{ fontSize: 11, fill: "#6b7280" }} />
            <YAxis tick={{ fontSize: 11, fill: "#6b7280" }} domain={["auto", "auto"]} />
            <Tooltip
              contentStyle={{ backgroundColor: "#1a1d29", border: "1px solid #374151", borderRadius: "8px" }}
              labelStyle={{ color: "#9ca3af" }}
            />
            <Line type="monotone" dataKey="value" stroke="#22c55e" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Positions Table */}
      <div className="bg-surface-card border border-gray-800 rounded-lg">
        <div className="px-4 py-3 border-b border-gray-800">
          <h3 className="text-sm font-medium text-gray-400">Open Positions</h3>
        </div>
        {positions.length === 0 ? (
          <p className="p-4 text-sm text-gray-500">No open positions</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-gray-500 text-xs uppercase border-b border-gray-800">
                  <th className="px-4 py-3 text-left">Symbol</th>
                  <th className="px-4 py-3 text-right">Qty</th>
                  <th className="px-4 py-3 text-right">Avg Price</th>
                  <th className="px-4 py-3 text-right">Current</th>
                  <th className="px-4 py-3 text-right">Market Value</th>
                  <th className="px-4 py-3 text-right">P&L</th>
                </tr>
              </thead>
              <tbody>
                {positions.map((p) => (
                  <tr key={p.id} className="border-b border-gray-800/50 hover:bg-surface-elevated">
                    <td className="px-4 py-3 font-medium">{p.symbol}</td>
                    <td className="px-4 py-3 text-right">{p.qty}</td>
                    <td className="px-4 py-3 text-right">${p.avg_entry_price.toFixed(2)}</td>
                    <td className="px-4 py-3 text-right">${p.current_price.toFixed(2)}</td>
                    <td className="px-4 py-3 text-right">${p.market_value.toFixed(2)}</td>
                    <td className={`px-4 py-3 text-right font-medium ${p.unrealized_pl >= 0 ? "text-green-400" : "text-red-400"}`}>
                      {p.unrealized_pl >= 0 ? "+" : ""}${p.unrealized_pl.toFixed(2)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AppLayout>
  );
}

function StatCard({ label, value, color }: { label: string; value: string; color?: string }) {
  return (
    <div className="bg-surface-card border border-gray-800 rounded-lg p-4">
      <p className="text-xs text-gray-500 uppercase tracking-wide">{label}</p>
      <p className={`text-xl font-bold mt-1 ${color || "text-white"}`}>{value}</p>
    </div>
  );
}

function fmt(val?: number | null): string {
  if (val == null) return "$0.00";
  return "$" + val.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}
