"use client";

import { useEffect, useState } from "react";
import AppLayout from "@/components/layout/AppLayout";
import { getRiskSettings, updateRiskSettings } from "@/lib/api";
import type { RiskSettings } from "@/types";

export default function SettingsPage() {
  const [settings, setSettings] = useState<RiskSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  // Form fields
  const [maxOrders, setMaxOrders] = useState("");
  const [maxNotional, setMaxNotional] = useState("");
  const [maxPosition, setMaxPosition] = useState("");
  const [maxLoss, setMaxLoss] = useState("");
  const [allowlist, setAllowlist] = useState("");
  const [liveEnabled, setLiveEnabled] = useState(false);
  const [tradingMode, setTradingMode] = useState("paper");

  useEffect(() => {
    async function load() {
      const s = await getRiskSettings();
      if (s) {
        setSettings(s);
        setMaxOrders(String(s.max_orders_per_day));
        setMaxNotional(String(s.max_notional_per_order));
        setMaxPosition(String(s.max_position_size));
        setMaxLoss(String(s.max_daily_loss));
        setAllowlist(s.symbol_allowlist);
        setLiveEnabled(s.live_trading_enabled);
        setTradingMode(s.trading_mode);
      }
      setLoading(false);
    }
    load();
  }, []);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setMsg("");
    try {
      const updated = await updateRiskSettings({
        max_orders_per_day: parseInt(maxOrders),
        max_notional_per_order: parseFloat(maxNotional),
        max_position_size: parseFloat(maxPosition),
        max_daily_loss: parseFloat(maxLoss),
        symbol_allowlist: allowlist,
        live_trading_enabled: liveEnabled,
        trading_mode: tradingMode,
      });
      setSettings(updated);
      setMsg("Settings saved successfully");
    } catch (err: unknown) {
      setMsg(err instanceof Error ? err.message : "Save failed");
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return (
      <AppLayout>
        <div className="animate-pulse text-gray-400">Loading settings...</div>
      </AppLayout>
    );
  }

  return (
    <AppLayout>
      <h2 className="text-xl font-bold mb-6">Settings</h2>

      <div className="max-w-2xl">
        {settings?.kill_switch_active && (
          <div className="bg-red-500/10 border border-red-500/30 text-red-400 px-4 py-3 rounded mb-6">
            Kill switch is ACTIVE. All trading is halted.
          </div>
        )}

        {msg && (
          <div className={`px-4 py-2 rounded mb-4 text-sm ${
            msg.includes("success") ? "bg-green-500/10 text-green-400" : "bg-red-500/10 text-red-400"
          }`}>
            {msg}
          </div>
        )}

        <form onSubmit={handleSave} className="space-y-6">
          {/* Trading Mode */}
          <div className="bg-surface-card border border-gray-800 rounded-lg p-4">
            <h3 className="font-medium mb-4">Trading Mode</h3>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs text-gray-500 mb-1">Mode</label>
                <select
                  value={tradingMode}
                  onChange={(e) => setTradingMode(e.target.value)}
                  className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm"
                >
                  <option value="paper">Paper Trading</option>
                  <option value="live">Live Trading</option>
                </select>
              </div>
              <div className="flex items-end">
                <label className="flex items-center gap-2 text-sm cursor-pointer">
                  <input
                    type="checkbox"
                    checked={liveEnabled}
                    onChange={(e) => setLiveEnabled(e.target.checked)}
                    className="rounded"
                  />
                  <span className={liveEnabled ? "text-red-400" : "text-gray-400"}>
                    Enable live trading
                  </span>
                </label>
              </div>
            </div>
            {liveEnabled && (
              <div className="mt-3 bg-red-500/10 border border-red-500/30 text-red-400 px-3 py-2 rounded text-xs">
                Live trading is enabled. Real money will be used. LIVE_TRADING_ENABLED env var must also be true.
              </div>
            )}
          </div>

          {/* Risk Limits */}
          <div className="bg-surface-card border border-gray-800 rounded-lg p-4">
            <h3 className="font-medium mb-4">Risk Limits</h3>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs text-gray-500 mb-1">Max Orders/Day</label>
                <input type="number" value={maxOrders} onChange={(e) => setMaxOrders(e.target.value)}
                  className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-brand-500" />
              </div>
              <div>
                <label className="block text-xs text-gray-500 mb-1">Max Notional/Order ($)</label>
                <input type="number" value={maxNotional} onChange={(e) => setMaxNotional(e.target.value)}
                  className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-brand-500" />
              </div>
              <div>
                <label className="block text-xs text-gray-500 mb-1">Max Position Size ($)</label>
                <input type="number" value={maxPosition} onChange={(e) => setMaxPosition(e.target.value)}
                  className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-brand-500" />
              </div>
              <div>
                <label className="block text-xs text-gray-500 mb-1">Max Daily Loss ($)</label>
                <input type="number" value={maxLoss} onChange={(e) => setMaxLoss(e.target.value)}
                  className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-brand-500" />
              </div>
            </div>
          </div>

          {/* Symbol Allowlist */}
          <div className="bg-surface-card border border-gray-800 rounded-lg p-4">
            <h3 className="font-medium mb-4">Symbol Allowlist</h3>
            <textarea
              value={allowlist}
              onChange={(e) => setAllowlist(e.target.value)}
              rows={3}
              className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
              placeholder="AAPL,MSFT,GOOGL,..."
            />
            <p className="text-xs text-gray-500 mt-1">Comma-separated list of allowed symbols</p>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="bg-brand-600 hover:bg-brand-700 text-white px-6 py-2 rounded text-sm font-medium transition-colors disabled:opacity-50"
          >
            {saving ? "Saving..." : "Save Settings"}
          </button>
        </form>
      </div>
    </AppLayout>
  );
}
