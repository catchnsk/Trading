"use client";

import { useEffect, useState, useCallback } from "react";
import AppLayout from "@/components/layout/AppLayout";
import {
  getWatchlists,
  createWatchlist,
  deleteWatchlist,
  addWatchlistItem,
  removeWatchlistItem,
  getMultiQuotes,
} from "@/lib/api";
import { createQuoteSocket } from "@/lib/ws";
import type { Watchlist, Quote } from "@/types";

export default function WatchlistsPage() {
  const [watchlists, setWatchlists] = useState<Watchlist[]>([]);
  const [quotes, setQuotes] = useState<Record<string, Quote>>({});
  const [newName, setNewName] = useState("");
  const [newSymbol, setNewSymbol] = useState("");
  const [selectedWl, setSelectedWl] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  const loadWatchlists = useCallback(async () => {
    const wls = await getWatchlists();
    setWatchlists(wls);
    if (wls.length > 0 && !selectedWl) setSelectedWl(wls[0].id);

    // Fetch quotes for all symbols
    const allSymbols = wls.flatMap((wl: Watchlist) => wl.items.map((i) => i.symbol));
    const unique = [...new Set(allSymbols)];
    if (unique.length > 0) {
      const q = await getMultiQuotes(unique);
      setQuotes(q);
    }
    setLoading(false);
  }, [selectedWl]);

  useEffect(() => {
    loadWatchlists();
  }, [loadWatchlists]);

  // WebSocket for live quote updates
  useEffect(() => {
    const allSymbols = watchlists.flatMap((wl) => wl.items.map((i) => i.symbol));
    const unique = [...new Set(allSymbols)];
    if (unique.length === 0) return;

    const ws = createQuoteSocket(unique, (msg: Record<string, unknown>) => {
      if (msg.type === "quotes" && msg.data) {
        setQuotes((prev) => ({ ...prev, ...(msg.data as Record<string, Quote>) }));
      }
    });
    return () => ws?.close();
  }, [watchlists]);

  async function handleCreateWatchlist(e: React.FormEvent) {
    e.preventDefault();
    if (!newName.trim()) return;
    await createWatchlist(newName.trim());
    setNewName("");
    await loadWatchlists();
  }

  async function handleAddSymbol(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedWl || !newSymbol.trim()) return;
    try {
      await addWatchlistItem(selectedWl, newSymbol.trim().toUpperCase());
      setNewSymbol("");
      await loadWatchlists();
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : "Failed");
    }
  }

  async function handleRemoveSymbol(wlId: number, symbol: string) {
    await removeWatchlistItem(wlId, symbol);
    await loadWatchlists();
  }

  async function handleDeleteWatchlist(id: number) {
    if (!confirm("Delete this watchlist?")) return;
    await deleteWatchlist(id);
    if (selectedWl === id) setSelectedWl(null);
    await loadWatchlists();
  }

  const activeWl = watchlists.find((wl) => wl.id === selectedWl);

  if (loading) {
    return (
      <AppLayout>
        <div className="animate-pulse text-gray-400">Loading watchlists...</div>
      </AppLayout>
    );
  }

  return (
    <AppLayout>
      <h2 className="text-xl font-bold mb-6">Watchlists</h2>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        {/* Watchlist list */}
        <div className="col-span-1">
          <div className="bg-surface-card border border-gray-800 rounded-lg p-4">
            <form onSubmit={handleCreateWatchlist} className="flex gap-2 mb-4">
              <input
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder="New watchlist..."
                className="flex-1 bg-surface border border-gray-700 rounded px-2 py-1.5 text-sm focus:outline-none focus:border-brand-500"
              />
              <button type="submit" className="bg-brand-600 text-white px-3 py-1.5 rounded text-sm hover:bg-brand-700">
                Add
              </button>
            </form>
            <div className="space-y-1">
              {watchlists.map((wl) => (
                <div
                  key={wl.id}
                  className={`flex items-center justify-between px-3 py-2 rounded cursor-pointer text-sm ${
                    selectedWl === wl.id ? "bg-brand-500/10 text-brand-500" : "text-gray-400 hover:bg-surface-elevated"
                  }`}
                  onClick={() => setSelectedWl(wl.id)}
                >
                  <span>{wl.name}</span>
                  <button
                    onClick={(e) => { e.stopPropagation(); handleDeleteWatchlist(wl.id); }}
                    className="text-gray-600 hover:text-red-400 text-xs"
                  >
                    x
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Watchlist detail */}
        <div className="col-span-3">
          {activeWl ? (
            <div className="bg-surface-card border border-gray-800 rounded-lg">
              <div className="px-4 py-3 border-b border-gray-800 flex items-center justify-between">
                <h3 className="font-medium">{activeWl.name}</h3>
                <form onSubmit={handleAddSymbol} className="flex gap-2">
                  <input
                    value={newSymbol}
                    onChange={(e) => setNewSymbol(e.target.value)}
                    placeholder="Add symbol..."
                    className="bg-surface border border-gray-700 rounded px-2 py-1 text-sm w-28 focus:outline-none focus:border-brand-500"
                  />
                  <button type="submit" className="bg-brand-600 text-white px-3 py-1 rounded text-sm hover:bg-brand-700">
                    Add
                  </button>
                </form>
              </div>
              {activeWl.items.length === 0 ? (
                <p className="p-4 text-sm text-gray-500">No symbols in this watchlist</p>
              ) : (
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-gray-500 text-xs uppercase border-b border-gray-800">
                      <th className="px-4 py-3 text-left">Symbol</th>
                      <th className="px-4 py-3 text-right">Price</th>
                      <th className="px-4 py-3 text-right">Bid</th>
                      <th className="px-4 py-3 text-right">Ask</th>
                      <th className="px-4 py-3 text-right">Volume</th>
                      <th className="px-4 py-3 text-right"></th>
                    </tr>
                  </thead>
                  <tbody>
                    {activeWl.items.map((item) => {
                      const q = quotes[item.symbol];
                      return (
                        <tr key={item.id} className="border-b border-gray-800/50 hover:bg-surface-elevated">
                          <td className="px-4 py-3 font-medium">{item.symbol}</td>
                          <td className="px-4 py-3 text-right">{q ? `$${q.price.toFixed(2)}` : "..."}</td>
                          <td className="px-4 py-3 text-right text-gray-400">{q?.bid?.toFixed(2) || "-"}</td>
                          <td className="px-4 py-3 text-right text-gray-400">{q?.ask?.toFixed(2) || "-"}</td>
                          <td className="px-4 py-3 text-right text-gray-400">{q?.volume?.toLocaleString() || "-"}</td>
                          <td className="px-4 py-3 text-right">
                            <button
                              onClick={() => handleRemoveSymbol(activeWl.id, item.symbol)}
                              className="text-gray-600 hover:text-red-400 text-xs"
                            >
                              Remove
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              )}
            </div>
          ) : (
            <div className="bg-surface-card border border-gray-800 rounded-lg p-8 text-center text-gray-500">
              Select or create a watchlist
            </div>
          )}
        </div>
      </div>
    </AppLayout>
  );
}
