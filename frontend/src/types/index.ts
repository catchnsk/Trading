export interface User {
  id: number;
  username: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface Watchlist {
  id: number;
  name: string;
  items: WatchlistItem[];
  created_at: string;
}

export interface WatchlistItem {
  id: number;
  symbol: string;
  added_at: string;
}

export interface Account {
  id: number;
  broker: string;
  mode: string;
  buying_power: number;
  equity: number;
  cash: number;
}

export interface Position {
  id: number;
  symbol: string;
  qty: number;
  avg_entry_price: number;
  current_price: number;
  market_value: number;
  unrealized_pl: number;
  realized_pl: number;
  side: string;
}

export interface Order {
  id: number;
  broker_order_id: string | null;
  idempotency_key: string;
  symbol: string;
  side: string;
  order_type: string;
  qty: number;
  limit_price: number | null;
  stop_price: number | null;
  filled_qty: number;
  filled_avg_price: number | null;
  status: string;
  notional: number | null;
  strategy_id: number | null;
  created_at: string;
  updated_at: string;
}

export interface Quote {
  symbol: string;
  price: number;
  bid: number | null;
  ask: number | null;
  volume: number | null;
  timestamp: string | null;
}

export interface Bar {
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface Strategy {
  id: number;
  name: string;
  description: string | null;
  strategy_type: string;
  config: Record<string, unknown>;
  enabled: boolean;
  schedule_cron: string | null;
  max_position_size: number;
  max_notional_per_trade: number;
  created_at: string;
}

export interface StrategyRun {
  id: number;
  strategy_id: number;
  started_at: string;
  ended_at: string | null;
  status: string;
  result: Record<string, unknown> | null;
  error: string | null;
}

export interface Signal {
  id: number;
  strategy_id: number;
  symbol: string;
  action: string;
  reason: string | null;
  price_at_signal: number | null;
  created_at: string;
}

export interface RiskSettings {
  id: number;
  max_orders_per_day: number;
  max_notional_per_order: number;
  max_position_size: number;
  max_daily_loss: number;
  symbol_allowlist: string;
  live_trading_enabled: boolean;
  trading_mode: string;
  kill_switch_active: boolean;
}

export interface AuditEvent {
  id: number;
  user_id: number | null;
  event_type: string;
  entity_type: string | null;
  entity_id: number | null;
  details: Record<string, unknown> | null;
  created_at: string;
}
