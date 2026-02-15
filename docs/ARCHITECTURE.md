# Trading Platform — Architecture Vision & Design Document

> **Version:** 1.0
> **Date:** 2026-02-15
> **Status:** Implemented (Local), Production-Readiness Roadmap Below

---

## 1. Executive Summary

A self-hosted, Robinhood-style trading platform designed for individual traders and quant developers. The system provides real-time market data, portfolio management, order execution, and automated strategy running — all behind strict safety controls. It defaults to paper trading and requires explicit multi-gate authorization for live trading.

**Core design principles:**
- **Safety-first**: Paper trading by default; live trading gated behind env var + DB flag + UI confirmation
- **Local-first**: Runs entirely on `docker-compose up` with zero external dependencies
- **Pluggable**: Broker, market data, and strategy implementations are swappable via clean abstractions
- **Auditable**: Every trade action, strategy decision, and configuration change is logged to an append-only audit table
- **Extensible**: Adding a new broker, data source, or strategy type requires implementing one interface

---

## 2. System Architecture

### 2.1 High-Level Component Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              USER (Browser)                            │
│                                                                        │
│   ┌──────────────────────────────────────────────────────────────────┐  │
│   │                     Next.js Frontend (:3002)                    │  │
│   │                                                                  │  │
│   │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │  │
│   │  │Dashboard │ │Watchlists│ │ Orders   │ │Strategies│           │  │
│   │  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘           │  │
│   │       │             │            │             │                 │  │
│   │  ┌────▼─────────────▼────────────▼─────────────▼───────────┐    │  │
│   │  │              Zustand Store (Client State)               │    │  │
│   │  └────┬──────────────────────────────────────┬─────────────┘    │  │
│   │       │ REST (fetch)                         │ WebSocket        │  │
│   └───────┼──────────────────────────────────────┼──────────────────┘  │
└───────────┼──────────────────────────────────────┼──────────────────────┘
            │                                      │
            ▼                                      ▼
┌───────────────────────────────────────────────────────────────────────┐
│                      FastAPI Backend (:8000)                          │
│                                                                       │
│  ┌─────────────────────────────────────────────────────────────────┐  │
│  │                     Middleware Layer                             │  │
│  │  Request ID · Timing · CORS · JWT Auth · Structured Logging     │  │
│  └─────────────────────────────────────────────────────────────────┘  │
│                                                                       │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │
│  │Auth API  │ │Orders API│ │Portfolio │ │Strategy  │ │Settings  │  │
│  │          │ │          │ │  API     │ │  API     │ │  API     │  │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘  │
│       │             │            │             │             │        │
│  ┌────▼─────────────▼────────────▼─────────────▼─────────────▼────┐  │
│  │                      Service Layer                             │  │
│  │                                                                 │  │
│  │  ┌─────────────┐  ┌──────────────┐  ┌───────────────────────┐  │  │
│  │  │RiskEngine   │  │AuditLogger   │  │MarketDataService      │  │  │
│  │  │validates    │  │append-only   │  │quotes + bars + cache  │  │  │
│  │  │every order  │  │every action  │  │Redis TTL 15s          │  │  │
│  │  └──────┬──────┘  └──────────────┘  └───────────┬───────────┘  │  │
│  │         │                                        │              │  │
│  │  ┌──────▼──────────────────────────────────────  │  ──────────┐ │  │
│  │  │              BrokerClient (Abstract)           │           │ │  │
│  │  │  ┌─────────────┐  ┌─────────────┐  ┌─────────▼─────────┐ │ │  │
│  │  │  │PaperBroker  │  │AlpacaBroker │  │ IBKR/Tradier Stub │ │ │  │
│  │  │  │(in-memory)  │  │(REST API)   │  │ (future)          │ │ │  │
│  │  │  └─────────────┘  └─────────────┘  └───────────────────┘ │ │  │
│  │  └──────────────────────────────────────────────────────────┘ │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                                                                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐   │
│  │  WebSocket   │  │  WS Manager  │  │  Health / Metrics        │   │
│  │  /ws/quotes  │  │  broadcast() │  │  /health  /health/ready  │   │
│  └──────────────┘  └──────────────┘  └──────────────────────────┘   │
└───────────────────────────────────────────────────────────────────────┘
            │                │                  │
            ▼                ▼                  ▼
┌────────────────┐ ┌─────────────────┐ ┌─────────────────────────────┐
│  PostgreSQL    │ │     Redis       │ │     Celery (Worker + Beat)  │
│  (:5436)       │ │   (:6380)       │ │                             │
│                │ │                 │ │  ┌───────────────────────┐  │
│  12 tables     │ │  Quote cache    │ │  │ run_enabled_strategies│  │
│  append-only   │ │  Session store  │ │  │ every 60s via Beat    │  │
│  audit log     │ │  Rate limiting  │ │  │                       │  │
│                │ │  Celery broker  │ │  │ run_single_strategy   │  │
│                │ │                 │ │  │ per-symbol signals    │  │
└────────────────┘ └─────────────────┘ │  └───────────────────────┘  │
                                       └─────────────────────────────┘
```

### 2.2 Container Topology

```
docker-compose services:
┌─────────────────────────────────────────────────┐
│  postgres:16-alpine     — persistent data store │
│  redis:7-alpine         — cache + message broker│
│  backend (FastAPI)      — API server            │
│  celery-worker          — background tasks      │
│  celery-beat            — task scheduler         │
│  frontend (Next.js)     — web UI                │
└─────────────────────────────────────────────────┘

Network: trading_default (bridge)
Volumes: pgdata, redisdata (named, persistent)
```

---

## 3. Data Architecture

### 3.1 Entity-Relationship Model

```
                    ┌──────────┐
                    │  users   │
                    │──────────│
                    │ id (PK)  │
                    │ username │
                    │ email    │
                    │ password │
                    │ role     │◄─── admin | trader
                    │ is_active│
                    └────┬─────┘
                         │ 1:N
          ┌──────────────┼──────────────┬──────────────┐
          ▼              ▼              ▼              ▼
   ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐
   │ watchlists │ │  accounts  │ │ strategies │ │audit_events│
   │────────────│ │────────────│ │────────────│ │────────────│
   │ id (PK)    │ │ id (PK)    │ │ id (PK)    │ │ id (PK)    │
   │ user_id FK │ │ user_id FK │ │ user_id FK │ │ user_id FK │
   │ name       │ │ broker     │ │ name       │ │ event_type │
   └────┬───────┘ │ mode       │ │ type       │ │ entity_type│
        │ 1:N     │ buying_pwr │ │ config JSON│ │ details JSON
        ▼         │ equity     │ │ enabled    │ │ (append-only)
 ┌──────────────┐ │ cash       │ │ max_notional│ └────────────┘
 │watchlist_items│ └────┬───────┘ └────┬───────┘
 │──────────────│      │ 1:N          │ 1:N
 │ id (PK)      │      │              ├──────────────┐
 │ watchlist_id  │      │              ▼              ▼
 │ symbol        │      │       ┌────────────┐ ┌────────────┐
 │ UQ(wl,symbol) │      │       │strategy_runs│ │  signals   │
 └──────────────┘      │       │────────────│ │────────────│
                        │       │ status     │ │ symbol     │
              ┌─────────┼───┐   │ result JSON│ │ action     │
              ▼             ▼   │ error      │ │ reason     │
       ┌────────────┐ ┌────────┐└────────────┘ │ price      │
       │ positions  │ │ orders │                └────────────┘
       │────────────│ │────────│
       │ symbol     │ │ symbol │
       │ qty        │ │ side   │
       │ avg_entry  │ │ type   │
       │ current_px │ │ qty    │
       │ unrealzd_pl│ │ status │──► pending|submitted|partial|
       │ realized_pl│ │idempotency    filled|cancelled|rejected
       └────────────┘ │ key (UQ)│
                      │ notional│
                      │strat_id │──► FK to strategies (nullable)
                      └────┬────┘
                           │ 1:N
                           ▼
                      ┌─────────┐
                      │  fills  │
                      │─────────│
                      │ order_id│
                      │ qty     │
                      │ price   │
                      │ time    │
                      └─────────┘

Standalone:
┌───────────────┐
│ risk_settings │  (singleton row)
│───────────────│
│ max_orders_day│
│ max_notional  │
│ max_position  │
│ max_daily_loss│
│ allowlist     │
│ live_enabled  │
│ kill_switch   │
└───────────────┘
```

### 3.2 Table Summary

| Table | Rows | Purpose | Write Pattern |
|---|---|---|---|
| users | Low | Authentication + RBAC | Insert on register |
| accounts | 1-2 per user | Paper/Live trading accounts | Insert on register, update on sync |
| watchlists | Low | User-organized symbol groups | CRUD |
| watchlist_items | Low | Symbols in watchlists | CRUD |
| positions | Medium | Current holdings per account | Upsert on broker sync |
| orders | High | Full order lifecycle | Insert + status updates |
| fills | High | Execution records | Append-only |
| strategies | Low | Automation configurations | CRUD |
| strategy_runs | High | Execution history | Append-only |
| signals | High | Per-symbol trade signals | Append-only |
| audit_events | High | Full activity audit trail | **Append-only (never update/delete)** |
| risk_settings | 1 | Global risk configuration | Update by admin only |

---

## 4. Request Flow Architecture

### 4.1 Order Placement Flow

```
Browser                  FastAPI                RiskEngine          BrokerClient        DB
  │                        │                      │                    │                │
  │  POST /orders          │                      │                    │                │
  │  {AAPL, buy, 5, mkt}  │                      │                    │                │
  │───────────────────────►│                      │                    │                │
  │                        │                      │                    │                │
  │                        │  1. JWT verify        │                    │                │
  │                        │  2. Get account       │                    │                │
  │                        │  3. Idempotency check │                    │                │
  │                        │                      │                    │                │
  │                        │  4. Get quote (AAPL)  │                    │                │
  │                        │      → Redis cache    │                    │                │
  │                        │      → or Alpaca API  │                    │                │
  │                        │                      │                    │                │
  │                        │──validate_order()────►│                    │                │
  │                        │                      │                    │                │
  │                        │                      │ ✓ Kill switch off  │                │
  │                        │                      │ ✓ Symbol in list   │                │
  │                        │                      │ ✓ Notional < max   │                │
  │                        │                      │ ✓ Position < max   │                │
  │                        │                      │ ✓ Orders today < N │                │
  │                        │                      │ ✓ Daily loss OK    │                │
  │                        │◄─────────OK──────────│                    │                │
  │                        │                      │                    │                │
  │                        │──place_order()───────────────────────────►│                │
  │                        │                      │                    │  Execute order │
  │                        │◄─────────BrokerOrder─────────────────────│                │
  │                        │                      │                    │                │
  │                        │──INSERT order, fill──────────────────────────────────────►│
  │                        │──INSERT audit_event──────────────────────────────────────►│
  │                        │                      │                    │                │
  │◄───OrderResponse───────│                      │                    │                │
  │   {filled, $150.25}    │                      │                    │                │
```

### 4.2 Strategy Execution Flow

```
Celery Beat                  Celery Worker            Strategy           DB
  │                              │                      │                │
  │  every 60s                   │                      │                │
  │──run_enabled_strategies()───►│                      │                │
  │                              │                      │                │
  │                              │  1. Check kill switch │                │
  │                              │  2. Load enabled strategies           │
  │                              │                      │                │
  │                              │  For each strategy:  │                │
  │                              │──dispatch task──────►│                │
  │                              │                      │                │
  │                              │  run_single_strategy: │                │
  │                              │  1. Load config       │                │
  │                              │  2. Check allowlist   │                │
  │                              │  3. Fetch bars        │                │
  │                              │                      │                │
  │                              │──compute_signal()───►│                │
  │                              │                      │                │
  │                              │                      │ MA crossover   │
  │                              │                      │ fast vs slow   │
  │                              │◄──signal: buy/sell/hold               │
  │                              │                      │                │
  │                              │  If buy/sell:         │                │
  │                              │  ✓ Check notional limit               │
  │                              │  ✓ Record signal─────────────────────►│
  │                              │  ✓ Place order───────────────────────►│
  │                              │  ✓ Update run status─────────────────►│
```

### 4.3 WebSocket Quote Streaming

```
Browser                  FastAPI WS Handler        MarketDataService      Redis
  │                        │                          │                    │
  │  WS /ws/quotes         │                          │                    │
  │  ?symbols=AAPL,SPY     │                          │                    │
  │───────────────────────►│                          │                    │
  │                        │  accept()                │                    │
  │◄──connection opened────│                          │                    │
  │                        │                          │                    │
  │                        │  loop every 5s:          │                    │
  │                        │──get_multi_quotes()─────►│                    │
  │                        │                          │──GET cache────────►│
  │                        │                          │◄──hit or miss──────│
  │                        │                          │                    │
  │                        │                          │  if miss:          │
  │                        │                          │  → Alpaca API      │
  │                        │                          │  → SET cache 15s──►│
  │                        │                          │                    │
  │                        │◄──{AAPL: $150, SPY: $500}│                    │
  │◄──JSON frame───────────│                          │                    │
  │  {type: "quotes",      │                          │                    │
  │   data: {...}}         │                          │                    │
  │                        │                          │                    │
  │  ... repeats ...       │                          │                    │
```

---

## 5. Security Architecture

### 5.1 Authentication Flow

```
┌──────────┐     POST /auth/login      ┌──────────┐
│  Client  │──────────────────────────►│  FastAPI  │
│          │  {username, password}      │          │
│          │                            │  bcrypt  │
│          │◄──────────────────────────│  verify  │
│          │  {access_token (30min),    │          │
│          │   refresh_token (7day)}    │          │
└──────────┘                            └──────────┘
     │
     │  All subsequent requests:
     │  Authorization: Bearer <access_token>
     │
     │  On 401:
     │  POST /auth/refresh {refresh_token}
     │  → New access_token + refresh_token
```

### 5.2 Authorization Model

```
Role        │ Capabilities
────────────┼──────────────────────────────────────────
admin       │ All trader capabilities PLUS:
            │ • Update risk settings
            │ • View all users' audit events
            │ • Enable/disable live trading
────────────┼──────────────────────────────────────────
trader      │ • CRUD own watchlists
            │ • Place/cancel own orders
            │ • View own portfolio/positions
            │ • CRUD own strategies
            │ • Activate kill switch
            │ • View own audit events
```

### 5.3 Trading Safety Gates (Defense in Depth)

```
Live Trading Activation requires ALL THREE gates:

  Gate 1: Environment Variable
  ┌─────────────────────────────────┐
  │ LIVE_TRADING_ENABLED=true       │  ← Set in .env, requires restart
  │ TRADING_MODE=live               │
  └─────────────────────────────────┘
                 AND
  Gate 2: Database Setting
  ┌─────────────────────────────────┐
  │ risk_settings.live_trading_enabled = true  │  ← Admin-only API
  │ risk_settings.trading_mode = "live"        │
  └─────────────────────────────────┘
                 AND
  Gate 3: UI Confirmation
  ┌─────────────────────────────────┐
  │ Settings page toggle + save     │  ← Requires admin role
  └─────────────────────────────────┘
```

### 5.4 Risk Control Matrix

```
Control                │ Scope         │ Enforcement Point     │ Default
───────────────────────┼───────────────┼───────────────────────┼──────────
Symbol allowlist       │ Per order     │ RiskEngine            │ 10 symbols
Max notional/order     │ Per order     │ RiskEngine            │ $10,000
Max position size      │ Per symbol    │ RiskEngine            │ $25,000
Max orders/day         │ Per account   │ RiskEngine (DB count) │ 50
Max daily loss         │ Per account   │ RiskEngine            │ $5,000
Kill switch            │ Global        │ RiskEngine + Strategy │ Off
Idempotency keys       │ Per order     │ DB unique constraint  │ Auto-generated
```

---

## 6. Technology Decisions

### 6.1 Technology Stack Rationale

| Layer | Choice | Rationale |
|---|---|---|
| **Frontend** | Next.js 15 + TypeScript | SSR-capable, file-based routing, strong typing, large ecosystem |
| **Styling** | Tailwind CSS | Utility-first, rapid UI development, zero runtime cost |
| **State** | Zustand | Minimal boilerplate vs Redux, TypeScript-native, 1KB |
| **Charts** | Recharts | React-native SVG charts, composable, no D3 dependency overhead |
| **Backend** | FastAPI (Python) | Async-native, auto OpenAPI docs, Pydantic validation, Python quant ecosystem |
| **ORM** | SQLAlchemy 2.0 (async) | Industry standard, async support, migration tooling |
| **Migrations** | Alembic | SQLAlchemy companion, autogenerate from models |
| **Database** | PostgreSQL 16 | ACID, JSON support, proven at scale, rich indexing |
| **Cache** | Redis 7 | Sub-ms latency, pub/sub for future use, Celery broker |
| **Task Queue** | Celery + Beat | Mature, reliable, scheduled + on-demand tasks |
| **Auth** | bcrypt + JWT (HS256) | Industry standard password hashing, stateless tokens |
| **Broker SDK** | httpx (async HTTP) | Non-blocking broker API calls, connection pooling |
| **Logging** | structlog | Structured JSON logging, context propagation |
| **Containers** | Docker + Compose | Reproducible environments, one-command startup |

### 6.2 Key Abstractions

```python
# Broker — implement for any broker
class BrokerClient(ABC):
    async def place_order(symbol, side, qty, order_type, ...) -> BrokerOrder
    async def cancel_order(broker_order_id) -> bool
    async def get_order(broker_order_id) -> BrokerOrder
    async def get_orders(status?) -> list[BrokerOrder]
    async def get_positions() -> list[BrokerPosition]
    async def get_account() -> BrokerAccount

# Market Data — implement for any data source
class MarketDataService:
    async def get_quote(symbol) -> dict
    async def get_bars(symbol, timeframe, limit) -> list[dict]
    async def get_multi_quotes(symbols) -> dict[str, dict]

# Strategy — implement for any trading strategy
class MACrossoverStrategy:
    def compute_signal(bars) -> "buy" | "sell" | "hold"
    def get_reason(bars) -> str
```

---

## 7. API Design

### 7.1 Endpoint Map

```
Auth
  POST   /api/v1/auth/register       Create account
  POST   /api/v1/auth/login           Get JWT tokens
  POST   /api/v1/auth/refresh         Refresh access token
  GET    /api/v1/auth/me              Current user info

Portfolio
  GET    /api/v1/portfolio/account    Account summary (equity, cash, buying power)
  GET    /api/v1/portfolio/positions  Open positions with P&L

Watchlists
  GET    /api/v1/watchlists           List user's watchlists
  POST   /api/v1/watchlists           Create watchlist
  PUT    /api/v1/watchlists/:id       Rename watchlist
  DELETE /api/v1/watchlists/:id       Delete watchlist
  POST   /api/v1/watchlists/:id/items Add symbol
  DELETE /api/v1/watchlists/:id/items/:symbol  Remove symbol

Orders
  GET    /api/v1/orders               Order history (filterable by status)
  POST   /api/v1/orders               Place order (risk-validated)
  DELETE /api/v1/orders/:id           Cancel order

Market Data
  GET    /api/v1/market/quote/:sym    Single quote (Redis-cached, 15s TTL)
  GET    /api/v1/market/quotes?symbols=  Multi-quote
  GET    /api/v1/market/bars/:sym     OHLCV bars

Strategies
  GET    /api/v1/strategies           List strategies
  POST   /api/v1/strategies           Create strategy
  PUT    /api/v1/strategies/:id       Update/enable/disable
  DELETE /api/v1/strategies/:id       Delete strategy
  GET    /api/v1/strategies/:id/runs  Execution history
  GET    /api/v1/strategies/:id/signals  Signal history
  POST   /api/v1/strategies/kill-switch  Emergency stop
  POST   /api/v1/strategies/kill-switch/reset  Resume

Settings
  GET    /api/v1/settings/risk        Get risk limits
  PUT    /api/v1/settings/risk        Update (admin only)

Audit
  GET    /api/v1/audit                Event log (filterable)

WebSocket
  WS     /ws/quotes?symbols=          Live quote stream (5s interval)
  WS     /ws/orders/:user_id          Order status updates

Health
  GET    /health                      Liveness
  GET    /health/ready                Readiness (DB + Redis check)
```

### 7.2 Error Response Format

```json
{
  "detail": "Symbol PLTR is not in the allowlist"
}
```

All errors use standard HTTP status codes. Secrets are never included in error messages.

---

## 8. Frontend Architecture

### 8.1 Page Structure

```
src/app/
├── layout.tsx              Root layout (global CSS, metadata)
├── page.tsx                Root redirect (→ /login or /dashboard)
├── login/page.tsx          Login form
├── register/page.tsx       Registration form
├── dashboard/page.tsx      Equity chart + positions table
├── watchlists/page.tsx     Watchlist CRUD + live quotes via WS
├── orders/page.tsx         Order form + order history table
├── strategies/page.tsx     Strategy CRUD + runs/signals viewer
├── settings/page.tsx       Risk limits + paper/live toggle
└── audit/page.tsx          Filterable audit event log
```

### 8.2 State Management

```
┌─────────────────────────────────────────────────────┐
│                  Zustand Store                       │
│                                                      │
│  user: User | null          ← from /auth/me          │
│  account: Account | null    ← from /portfolio/account│
│  positions: Position[]      ← from /portfolio/pos    │
│  quotes: Record<str, Quote> ← from WebSocket stream  │
│                                                      │
│  setUser(), setAccount(), setPositions(),            │
│  updateQuotes()                                      │
└─────────────────────────────────────────────────────┘

Page-local state (useState):
  - Form inputs, loading flags, error messages
  - Lists fetched on mount (orders, strategies, audit events)
```

### 8.3 Auth Flow (Client-Side)

```
1. Login → store access_token + refresh_token in localStorage
2. Every API call → attach Authorization: Bearer <token>
3. On 401 → attempt refresh with refresh_token
4. If refresh fails → clear tokens, redirect to /login
5. useAuth() hook → called in AppLayout, gates all protected pages
```

---

## 9. Observability

### 9.1 Structured Logging

Every HTTP request produces a log entry:

```json
{
  "event": "http_request",
  "method": "POST",
  "path": "/api/v1/orders",
  "status": 201,
  "duration": 0.045,
  "request_id": "4a92c1f3",
  "timestamp": "2026-02-15T03:43:30Z"
}
```

Business events are logged at the service layer:

```json
{
  "event": "risk_check_passed",
  "symbol": "AAPL",
  "side": "buy",
  "qty": 5,
  "notional": 750.0,
  "orders_today": 3
}
```

### 9.2 Health Checks

| Endpoint | Purpose | Checks |
|---|---|---|
| `GET /health` | Liveness probe | App is responding |
| `GET /health/ready` | Readiness probe | PostgreSQL + Redis connectivity |

### 9.3 Request Tracing

Every response includes:
- `X-Request-ID`: Unique 8-char ID for correlation
- `X-Response-Time`: Server-side duration

---

## 10. Strategy Framework

### 10.1 Moving Average Crossover (Included)

```
Configuration:
  symbols: ["SPY"]         Symbols to trade
  fast_period: 5           Fast MA window
  slow_period: 20          Slow MA window
  qty: 1                   Shares per trade

Logic:
  1. Fetch last N bars for each symbol
  2. Compute fast MA and slow MA
  3. Compute previous fast/slow MA
  4. If fast crosses above slow → BUY signal
  5. If fast crosses below slow → SELL signal
  6. Otherwise → HOLD

Safety:
  - Only trades symbols in the allowlist
  - Respects max_notional_per_trade from strategy config
  - Every signal logged to signals table with reason
  - Every order logged to audit_events
  - Kill switch checked before every run
```

### 10.2 Adding a New Strategy

```python
# 1. Create app/strategies/my_strategy.py
class MyStrategy:
    def __init__(self, config: dict): ...
    def compute_signal(self, bars: list[dict]) -> str: ...  # "buy"|"sell"|"hold"
    def get_reason(self, bars: list[dict]) -> str: ...

# 2. Register in app/tasks/strategy_task.py
STRATEGY_REGISTRY = {
    "ma_crossover": MACrossoverStrategy,
    "my_strategy": MyStrategy,           # ← add here
}

# 3. Create via API with strategy_type="my_strategy"
```

---

## 11. Production Readiness Roadmap

### 11.1 Security Hardening

| # | Item | Priority | Effort |
|---|---|---|---|
| 1 | Generate cryptographic SECRET_KEY and JWT_SECRET_KEY (64+ chars) | Critical | 5 min |
| 2 | TLS termination (nginx/Caddy reverse proxy) | Critical | 1 hr |
| 3 | Restrict CORS to actual production domain | Critical | 5 min |
| 4 | Move secrets to Vault / AWS Secrets Manager / GCP Secret Manager | High | 2 hr |
| 5 | Switch JWT to RS256 with key rotation | High | 4 hr |
| 6 | Add rate limiting middleware (Redis-backed) | High | 2 hr |
| 7 | Add CSRF protection for cookie-based sessions | Medium | 2 hr |
| 8 | Enable Redis AUTH + TLS | Medium | 1 hr |
| 9 | Postgres SSL connections + separate read/write credentials | Medium | 2 hr |
| 10 | Revoke UPDATE/DELETE on audit_events at DB level | Medium | 15 min |
| 11 | Add password complexity requirements | Low | 30 min |
| 12 | Add account lockout after N failed logins | Low | 1 hr |

### 11.2 Infrastructure

| # | Item | Priority |
|---|---|---|
| 1 | Kubernetes manifests or ECS task definitions | High |
| 2 | Managed PostgreSQL (RDS/Cloud SQL) with automated backups | High |
| 3 | Managed Redis (ElastiCache/Memorystore) | High |
| 4 | CI/CD pipeline (GitHub Actions → build → test → deploy) | High |
| 5 | Container image scanning (Trivy/Snyk) | Medium |
| 6 | Run containers as non-root user | Medium |
| 7 | Network policies (internal services not publicly exposed) | Medium |
| 8 | Auto-scaling for backend + celery workers | Low |

### 11.3 Observability

| # | Item | Priority |
|---|---|---|
| 1 | Prometheus metrics endpoint + Grafana dashboards | High |
| 2 | Alerting on kill switch activation, error rate spikes | High |
| 3 | Centralized logging (ELK/Datadog/CloudWatch) | High |
| 4 | Distributed tracing (OpenTelemetry) | Medium |
| 5 | Uptime monitoring (external health check) | Medium |

### 11.4 Feature Enhancements

| # | Item | Priority |
|---|---|---|
| 1 | IBKR / Tradier broker implementation | High |
| 2 | Real-time WebSocket from broker (Alpaca streaming API) | High |
| 3 | Multi-timeframe chart with candlesticks (TradingView widget) | Medium |
| 4 | Backtesting engine (historical data replay) | Medium |
| 5 | Position sizing algorithms (Kelly criterion, etc.) | Medium |
| 6 | Multi-user support with isolated accounts | Medium |
| 7 | Email/SMS alerts on strategy signals | Low |
| 8 | Mobile-responsive PWA | Low |

---

## 12. File Map Reference

```
Trading/
├── docker-compose.yml              Container orchestration
├── .env.example                    Configuration template
├── Makefile                        Developer shortcuts
│
├── backend/
│   ├── Dockerfile                  Python 3.12 slim
│   ├── requirements.txt            23 dependencies
│   ├── alembic.ini                 Migration config
│   ├── alembic/
│   │   ├── env.py                  Migration environment
│   │   └── versions/001_initial.py 12 tables
│   ├── app/
│   │   ├── main.py                 FastAPI app, middleware, routes
│   │   ├── seed.py                 Demo data seeder
│   │   ├── core/
│   │   │   ├── config.py           Pydantic settings (env-driven)
│   │   │   ├── database.py         Async SQLAlchemy engine
│   │   │   ├── redis.py            Redis client singleton
│   │   │   ├── security.py         bcrypt + JWT + RBAC
│   │   │   └── logging.py          structlog setup
│   │   ├── models/                 8 model files, 12 tables
│   │   ├── schemas/schemas.py      All Pydantic request/response models
│   │   ├── api/routes/             8 route modules
│   │   ├── services/
│   │   │   ├── broker_base.py      Abstract BrokerClient
│   │   │   ├── broker_alpaca.py    Alpaca REST implementation
│   │   │   ├── broker_paper.py     In-memory paper trading
│   │   │   ├── broker_factory.py   Broker instance factory
│   │   │   ├── market_data.py      Quote/bar service + Redis cache
│   │   │   ├── risk_engine.py      Order validation (6 checks)
│   │   │   └── audit.py            Append-only event logging
│   │   ├── strategies/
│   │   │   └── ma_crossover.py     MA crossover signal generator
│   │   ├── tasks/
│   │   │   ├── celery_app.py       Celery config + beat schedule
│   │   │   └── strategy_task.py    Background strategy runner
│   │   └── websockets/
│   │       ├── manager.py          Connection manager
│   │       └── endpoints.py        WS quote + order streams
│   └── tests/
│       ├── test_broker.py          11 tests — paper broker
│       ├── test_risk_engine.py     6 tests — risk validation
│       └── test_strategy.py        7 tests — MA crossover logic
│
└── frontend/
    ├── Dockerfile                  Node 20 alpine
    ├── package.json                Next.js 15, React 19, Recharts, Zustand
    └── src/
        ├── types/index.ts          12 TypeScript interfaces
        ├── lib/
        │   ├── api.ts              Full REST client (25+ functions)
        │   └── ws.ts               WebSocket client factory
        ├── store/store.ts          Zustand global state
        ├── hooks/useAuth.ts        Auth gate hook
        ├── components/layout/
        │   ├── Sidebar.tsx         Navigation with active state
        │   └── AppLayout.tsx       Auth wrapper + sidebar layout
        └── app/                    7 page routes
```

---

## 13. Disclaimers

- This software is an **engineering project only**. It does not constitute financial advice.
- No claims of profitability are made or implied.
- The authors are not responsible for any financial losses incurred through use of this software.
- Paper trading results do not guarantee live trading performance.
- Always review and understand any automated trading strategy before enabling it with real money.
