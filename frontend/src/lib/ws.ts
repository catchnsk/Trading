const WS_URL = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000";

export function createQuoteSocket(
  symbols: string[],
  onMessage: (data: Record<string, unknown>) => void,
): WebSocket | null {
  if (typeof window === "undefined") return null;

  const url = `${WS_URL}/ws/quotes?symbols=${symbols.join(",")}`;
  const ws = new WebSocket(url);

  ws.onopen = () => console.log("[WS] Quote stream connected");
  ws.onmessage = (event) => {
    try {
      const msg = JSON.parse(event.data);
      onMessage(msg);
    } catch {
      // ignore parse errors
    }
  };
  ws.onerror = (e) => console.error("[WS] Error:", e);
  ws.onclose = () => console.log("[WS] Quote stream disconnected");

  return ws;
}
