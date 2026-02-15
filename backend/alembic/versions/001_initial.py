"""Initial migration - create all tables

Revision ID: 001
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("username", sa.String(50), unique=True, nullable=False, index=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False, index=True),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False, server_default="trader"),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "watchlists",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "watchlist_items",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("watchlist_id", sa.Integer(), sa.ForeignKey("watchlists.id"), nullable=False),
        sa.Column("symbol", sa.String(10), nullable=False),
        sa.Column("added_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("watchlist_id", "symbol", name="uq_watchlist_symbol"),
    )

    op.create_table(
        "accounts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("broker", sa.String(50), nullable=False, server_default="alpaca"),
        sa.Column("mode", sa.String(10), nullable=False, server_default="paper"),
        sa.Column("buying_power", sa.Float(), server_default=sa.text("100000")),
        sa.Column("equity", sa.Float(), server_default=sa.text("100000")),
        sa.Column("cash", sa.Float(), server_default=sa.text("100000")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "positions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("symbol", sa.String(10), nullable=False),
        sa.Column("qty", sa.Float(), nullable=False, server_default=sa.text("0")),
        sa.Column("avg_entry_price", sa.Float(), nullable=False, server_default=sa.text("0")),
        sa.Column("current_price", sa.Float(), server_default=sa.text("0")),
        sa.Column("market_value", sa.Float(), server_default=sa.text("0")),
        sa.Column("unrealized_pl", sa.Float(), server_default=sa.text("0")),
        sa.Column("realized_pl", sa.Float(), server_default=sa.text("0")),
        sa.Column("side", sa.String(10), server_default="long"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "strategies",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.String(500)),
        sa.Column("strategy_type", sa.String(50), nullable=False, server_default="ma_crossover"),
        sa.Column("config", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("enabled", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("schedule_cron", sa.String(50)),
        sa.Column("max_position_size", sa.Float(), server_default=sa.text("10000")),
        sa.Column("max_notional_per_trade", sa.Float(), server_default=sa.text("5000")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "orders",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("broker_order_id", sa.String(100), index=True),
        sa.Column("idempotency_key", sa.String(100), unique=True, nullable=False, index=True),
        sa.Column("symbol", sa.String(10), nullable=False),
        sa.Column("side", sa.String(10), nullable=False),
        sa.Column("order_type", sa.String(20), nullable=False, server_default="market"),
        sa.Column("qty", sa.Float(), nullable=False),
        sa.Column("limit_price", sa.Float()),
        sa.Column("stop_price", sa.Float()),
        sa.Column("filled_qty", sa.Float(), server_default=sa.text("0")),
        sa.Column("filled_avg_price", sa.Float()),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("notional", sa.Float()),
        sa.Column("strategy_id", sa.Integer(), sa.ForeignKey("strategies.id")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "fills",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("order_id", sa.Integer(), sa.ForeignKey("orders.id"), nullable=False),
        sa.Column("qty", sa.Float(), nullable=False),
        sa.Column("price", sa.Float(), nullable=False),
        sa.Column("filled_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "strategy_runs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("strategy_id", sa.Integer(), sa.ForeignKey("strategies.id"), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(20), server_default="running"),
        sa.Column("result", sa.JSON()),
        sa.Column("error", sa.String(1000)),
    )

    op.create_table(
        "signals",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("strategy_id", sa.Integer(), sa.ForeignKey("strategies.id"), nullable=False),
        sa.Column("symbol", sa.String(10), nullable=False),
        sa.Column("action", sa.String(10), nullable=False),
        sa.Column("reason", sa.String(500)),
        sa.Column("price_at_signal", sa.Float()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "audit_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("event_type", sa.String(50), nullable=False, index=True),
        sa.Column("entity_type", sa.String(50)),
        sa.Column("entity_id", sa.Integer()),
        sa.Column("details", sa.JSON()),
        sa.Column("ip_address", sa.String(45)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "risk_settings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("max_orders_per_day", sa.Integer(), server_default=sa.text("50")),
        sa.Column("max_notional_per_order", sa.Float(), server_default=sa.text("10000")),
        sa.Column("max_position_size", sa.Float(), server_default=sa.text("25000")),
        sa.Column("max_daily_loss", sa.Float(), server_default=sa.text("5000")),
        sa.Column(
            "symbol_allowlist",
            sa.String(2000),
            server_default="AAPL,MSFT,GOOGL,AMZN,TSLA,META,NVDA,SPY,QQQ,IWM",
        ),
        sa.Column("live_trading_enabled", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("trading_mode", sa.String(10), server_default="paper"),
        sa.Column("kill_switch_active", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("risk_settings")
    op.drop_table("audit_events")
    op.drop_table("signals")
    op.drop_table("strategy_runs")
    op.drop_table("fills")
    op.drop_table("orders")
    op.drop_table("strategies")
    op.drop_table("positions")
    op.drop_table("accounts")
    op.drop_table("watchlist_items")
    op.drop_table("watchlists")
    op.drop_table("users")
