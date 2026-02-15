"use client";

import { useEffect, useState } from "react";
import AppLayout from "@/components/layout/AppLayout";
import {
  getStrategies,
  createStrategy,
  updateStrategy,
  deleteStrategy,
  getStrategyRuns,
  getStrategySignals,
  activateKillSwitch,
  resetKillSwitch,
} from "@/lib/api";
import type { Strategy, StrategyRun, Signal } from "@/types";

export default function StrategiesPage() {
  const [strategies, setStrategies] = useState<Strategy[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [runs, setRuns] = useState<StrategyRun[]>([]);
  const [signals, setSignals] = useState<Signal[]>([]);
  const [showCreate, setShowCreate] = useState(false);
  const [loading, setLoading] = useState(true);

  // Create form
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [symbols, setSymbols] = useState("SPY");
  const [fastPeriod, setFastPeriod] = useState("5");
  const [slowPeriod, setSlowPeriod] = useState("20");
  const [tradeQty, setTradeQty] = useState("1");

  async function load() {
    const s = await getStrategies();
    setStrategies(s);
    setLoading(false);
  }

  useEffect(() => {
    load();
  }, []);

  useEffect(() => {
    if (selectedId) {
      Promise.all([getStrategyRuns(selectedId), getStrategySignals(selectedId)]).then(
        ([r, s]) => {
          setRuns(r);
          setSignals(s);
        }
      );
    }
  }, [selectedId]);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    await createStrategy({
      name,
      description,
      strategy_type: "ma_crossover",
      config: {
        symbols: symbols.split(",").map((s) => s.trim().toUpperCase()),
        fast_period: parseInt(fastPeriod),
        slow_period: parseInt(slowPeriod),
        qty: parseFloat(tradeQty),
      },
    });
    setShowCreate(false);
    setName("");
    setDescription("");
    await load();
  }

  async function handleToggle(s: Strategy) {
    await updateStrategy(s.id, { enabled: !s.enabled });
    await load();
  }

  async function handleDelete(id: number) {
    if (!confirm("Delete this strategy?")) return;
    await deleteStrategy(id);
    if (selectedId === id) setSelectedId(null);
    await load();
  }

  async function handleKillSwitch() {
    if (!confirm("KILL SWITCH: This will disable ALL strategies and cancel all open orders. Continue?")) return;
    await activateKillSwitch();
    await load();
    alert("Kill switch activated. All strategies disabled.");
  }

  async function handleResetKill() {
    await resetKillSwitch();
    alert("Kill switch reset.");
  }

  const selected = strategies.find((s) => s.id === selectedId);

  return (
    <AppLayout>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-xl font-bold">Strategies</h2>
        <div className="flex gap-2">
          <button
            onClick={() => setShowCreate(!showCreate)}
            className="bg-brand-600 hover:bg-brand-700 text-white px-4 py-2 rounded text-sm"
          >
            New Strategy
          </button>
          <button
            onClick={handleKillSwitch}
            className="bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded text-sm"
          >
            Kill Switch
          </button>
          <button
            onClick={handleResetKill}
            className="bg-gray-700 hover:bg-gray-600 text-white px-4 py-2 rounded text-sm"
          >
            Reset Kill
          </button>
        </div>
      </div>

      {/* Create Form */}
      {showCreate && (
        <div className="bg-surface-card border border-gray-800 rounded-lg p-4 mb-6">
          <h3 className="font-medium mb-3">Create MA Crossover Strategy</h3>
          <form onSubmit={handleCreate} className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="col-span-2">
              <label className="block text-xs text-gray-500 mb-1">Name</label>
              <input value={name} onChange={(e) => setName(e.target.value)} required
                className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-brand-500" />
            </div>
            <div className="col-span-2">
              <label className="block text-xs text-gray-500 mb-1">Description</label>
              <input value={description} onChange={(e) => setDescription(e.target.value)}
                className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-brand-500" />
            </div>
            <div>
              <label className="block text-xs text-gray-500 mb-1">Symbols (comma-sep)</label>
              <input value={symbols} onChange={(e) => setSymbols(e.target.value)} required
                className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-brand-500" />
            </div>
            <div>
              <label className="block text-xs text-gray-500 mb-1">Fast Period</label>
              <input type="number" value={fastPeriod} onChange={(e) => setFastPeriod(e.target.value)}
                className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-brand-500" />
            </div>
            <div>
              <label className="block text-xs text-gray-500 mb-1">Slow Period</label>
              <input type="number" value={slowPeriod} onChange={(e) => setSlowPeriod(e.target.value)}
                className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-brand-500" />
            </div>
            <div>
              <label className="block text-xs text-gray-500 mb-1">Qty per Trade</label>
              <input type="number" value={tradeQty} onChange={(e) => setTradeQty(e.target.value)}
                className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:border-brand-500" />
            </div>
            <div className="col-span-2 md:col-span-4">
              <button type="submit" className="bg-brand-600 hover:bg-brand-700 text-white px-6 py-2 rounded text-sm">
                Create
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Strategy List */}
        <div className="lg:col-span-1 space-y-2">
          {loading ? (
            <div className="animate-pulse text-gray-400 text-sm">Loading...</div>
          ) : strategies.length === 0 ? (
            <p className="text-gray-500 text-sm">No strategies created</p>
          ) : (
            strategies.map((s) => (
              <div
                key={s.id}
                onClick={() => setSelectedId(s.id)}
                className={`bg-surface-card border rounded-lg p-4 cursor-pointer transition-colors ${
                  selectedId === s.id ? "border-brand-500" : "border-gray-800 hover:border-gray-700"
                }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="font-medium text-sm">{s.name}</span>
                  <span className={`text-xs px-2 py-0.5 rounded-full ${
                    s.enabled ? "bg-green-500/10 text-green-400" : "bg-gray-500/10 text-gray-500"
                  }`}>
                    {s.enabled ? "Active" : "Disabled"}
                  </span>
                </div>
                <p className="text-xs text-gray-500">{s.description || s.strategy_type}</p>
                <div className="flex gap-2 mt-2">
                  <button
                    onClick={(e) => { e.stopPropagation(); handleToggle(s); }}
                    className={`text-xs px-2 py-1 rounded ${
                      s.enabled ? "bg-red-500/10 text-red-400 hover:bg-red-500/20" : "bg-green-500/10 text-green-400 hover:bg-green-500/20"
                    }`}
                  >
                    {s.enabled ? "Disable" : "Enable"}
                  </button>
                  <button
                    onClick={(e) => { e.stopPropagation(); handleDelete(s.id); }}
                    className="text-xs px-2 py-1 rounded bg-gray-500/10 text-gray-400 hover:bg-red-500/10 hover:text-red-400"
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Strategy Detail */}
        <div className="lg:col-span-2">
          {selected ? (
            <div className="space-y-4">
              <div className="bg-surface-card border border-gray-800 rounded-lg p-4">
                <h3 className="font-medium mb-2">Configuration</h3>
                <pre className="text-xs text-gray-400 bg-surface rounded p-3 overflow-x-auto">
                  {JSON.stringify(selected.config, null, 2)}
                </pre>
              </div>

              {/* Recent Runs */}
              <div className="bg-surface-card border border-gray-800 rounded-lg">
                <div className="px-4 py-3 border-b border-gray-800">
                  <h3 className="text-sm font-medium text-gray-400">Recent Runs</h3>
                </div>
                {runs.length === 0 ? (
                  <p className="p-4 text-sm text-gray-500">No runs yet</p>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="text-gray-500 text-xs uppercase border-b border-gray-800">
                          <th className="px-4 py-2 text-left">Started</th>
                          <th className="px-4 py-2 text-left">Status</th>
                          <th className="px-4 py-2 text-left">Result</th>
                        </tr>
                      </thead>
                      <tbody>
                        {runs.slice(0, 10).map((r) => (
                          <tr key={r.id} className="border-b border-gray-800/50">
                            <td className="px-4 py-2 text-xs text-gray-400">{new Date(r.started_at).toLocaleString()}</td>
                            <td className="px-4 py-2">
                              <span className={`text-xs px-2 py-0.5 rounded-full ${
                                r.status === "completed" ? "bg-green-500/10 text-green-400" :
                                r.status === "error" ? "bg-red-500/10 text-red-400" :
                                "bg-yellow-500/10 text-yellow-400"
                              }`}>{r.status}</span>
                            </td>
                            <td className="px-4 py-2 text-xs text-gray-400 max-w-xs truncate">
                              {r.error || (r.result ? JSON.stringify(r.result) : "-")}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>

              {/* Recent Signals */}
              <div className="bg-surface-card border border-gray-800 rounded-lg">
                <div className="px-4 py-3 border-b border-gray-800">
                  <h3 className="text-sm font-medium text-gray-400">Recent Signals</h3>
                </div>
                {signals.length === 0 ? (
                  <p className="p-4 text-sm text-gray-500">No signals yet</p>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="text-gray-500 text-xs uppercase border-b border-gray-800">
                          <th className="px-4 py-2 text-left">Time</th>
                          <th className="px-4 py-2 text-left">Symbol</th>
                          <th className="px-4 py-2 text-left">Action</th>
                          <th className="px-4 py-2 text-right">Price</th>
                          <th className="px-4 py-2 text-left">Reason</th>
                        </tr>
                      </thead>
                      <tbody>
                        {signals.slice(0, 20).map((sig) => (
                          <tr key={sig.id} className="border-b border-gray-800/50">
                            <td className="px-4 py-2 text-xs text-gray-400">{new Date(sig.created_at).toLocaleString()}</td>
                            <td className="px-4 py-2 font-medium">{sig.symbol}</td>
                            <td className={`px-4 py-2 ${
                              sig.action === "buy" ? "text-green-400" :
                              sig.action === "sell" ? "text-red-400" : "text-gray-400"
                            }`}>{sig.action}</td>
                            <td className="px-4 py-2 text-right">{sig.price_at_signal ? `$${sig.price_at_signal.toFixed(2)}` : "-"}</td>
                            <td className="px-4 py-2 text-xs text-gray-500 max-w-xs truncate">{sig.reason}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="bg-surface-card border border-gray-800 rounded-lg p-8 text-center text-gray-500">
              Select a strategy to view details
            </div>
          )}
        </div>
      </div>
    </AppLayout>
  );
}
