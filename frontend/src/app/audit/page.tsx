"use client";

import { useEffect, useState } from "react";
import AppLayout from "@/components/layout/AppLayout";
import { getAuditEvents } from "@/lib/api";
import type { AuditEvent } from "@/types";

const EVENT_TYPES = [
  "",
  "order_placed",
  "order_cancelled",
  "order_rejected",
  "strategy_created",
  "strategy_enabled",
  "strategy_disabled",
  "kill_switch_activated",
  "kill_switch_reset",
  "settings_changed",
  "user_login",
  "user_registered",
];

export default function AuditPage() {
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [filter, setFilter] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      setLoading(true);
      const e = await getAuditEvents(filter || undefined, 200);
      setEvents(e);
      setLoading(false);
    }
    load();
  }, [filter]);

  return (
    <AppLayout>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-xl font-bold">Audit Log</h2>
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="bg-surface-card border border-gray-700 rounded px-3 py-2 text-sm"
        >
          <option value="">All Events</option>
          {EVENT_TYPES.filter(Boolean).map((t) => (
            <option key={t} value={t}>{t.replace(/_/g, " ")}</option>
          ))}
        </select>
      </div>

      <div className="bg-surface-card border border-gray-800 rounded-lg">
        {loading ? (
          <p className="p-4 text-sm text-gray-500 animate-pulse">Loading...</p>
        ) : events.length === 0 ? (
          <p className="p-4 text-sm text-gray-500">No audit events found</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-gray-500 text-xs uppercase border-b border-gray-800">
                  <th className="px-4 py-3 text-left">Time</th>
                  <th className="px-4 py-3 text-left">Event</th>
                  <th className="px-4 py-3 text-left">Entity</th>
                  <th className="px-4 py-3 text-left">Details</th>
                </tr>
              </thead>
              <tbody>
                {events.map((ev) => (
                  <tr key={ev.id} className="border-b border-gray-800/50 hover:bg-surface-elevated">
                    <td className="px-4 py-3 text-xs text-gray-400 whitespace-nowrap">
                      {new Date(ev.created_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-3">
                      <EventBadge type={ev.event_type} />
                    </td>
                    <td className="px-4 py-3 text-gray-400 text-xs">
                      {ev.entity_type ? `${ev.entity_type} #${ev.entity_id}` : "-"}
                    </td>
                    <td className="px-4 py-3 text-xs text-gray-500 max-w-md truncate">
                      {ev.details ? JSON.stringify(ev.details) : "-"}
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

function EventBadge({ type }: { type: string }) {
  const colors: Record<string, string> = {
    order_placed: "bg-green-500/10 text-green-400",
    order_cancelled: "bg-yellow-500/10 text-yellow-400",
    order_rejected: "bg-red-500/10 text-red-400",
    kill_switch_activated: "bg-red-500/10 text-red-400",
    kill_switch_reset: "bg-blue-500/10 text-blue-400",
    strategy_enabled: "bg-green-500/10 text-green-400",
    strategy_disabled: "bg-gray-500/10 text-gray-400",
    settings_changed: "bg-purple-500/10 text-purple-400",
    user_login: "bg-blue-500/10 text-blue-400",
    user_registered: "bg-blue-500/10 text-blue-400",
  };
  return (
    <span className={`text-xs px-2 py-0.5 rounded-full ${colors[type] || "bg-gray-500/10 text-gray-400"}`}>
      {type.replace(/_/g, " ")}
    </span>
  );
}
