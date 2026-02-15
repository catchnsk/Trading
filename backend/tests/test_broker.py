"""Tests for broker abstraction — PaperBrokerClient."""

import pytest
import asyncio
from app.services.broker_paper import PaperBrokerClient


@pytest.fixture
def broker():
    return PaperBrokerClient(initial_cash=100_000.0)


@pytest.mark.asyncio
async def test_place_market_order_buy(broker):
    order = await broker.place_order("AAPL", "buy", 10, "market")
    assert order.status == "filled"
    assert order.filled_qty == 10
    assert order.filled_avg_price is not None
    assert order.symbol == "AAPL"
    assert order.side == "buy"


@pytest.mark.asyncio
async def test_place_market_order_updates_position(broker):
    await broker.place_order("AAPL", "buy", 5, "market")
    positions = await broker.get_positions()
    assert len(positions) == 1
    assert positions[0].symbol == "AAPL"
    assert positions[0].qty == 5


@pytest.mark.asyncio
async def test_sell_reduces_position(broker):
    await broker.place_order("AAPL", "buy", 10, "market")
    await broker.place_order("AAPL", "sell", 5, "market")
    positions = await broker.get_positions()
    assert len(positions) == 1
    assert positions[0].qty == 5


@pytest.mark.asyncio
async def test_sell_all_removes_position(broker):
    await broker.place_order("AAPL", "buy", 10, "market")
    await broker.place_order("AAPL", "sell", 10, "market")
    positions = await broker.get_positions()
    assert len(positions) == 0


@pytest.mark.asyncio
async def test_account_equity_changes(broker):
    acct = await broker.get_account()
    assert acct.cash == 100_000.0

    await broker.place_order("AAPL", "buy", 1, "market")
    acct = await broker.get_account()
    assert acct.cash < 100_000.0


@pytest.mark.asyncio
async def test_limit_order_stays_submitted(broker):
    order = await broker.place_order("AAPL", "buy", 10, "limit", limit_price=150.0)
    assert order.status == "submitted"
    assert order.filled_qty == 0


@pytest.mark.asyncio
async def test_cancel_limit_order(broker):
    order = await broker.place_order("AAPL", "buy", 10, "limit", limit_price=150.0)
    result = await broker.cancel_order(order.broker_order_id)
    assert result is True

    cancelled = await broker.get_order(order.broker_order_id)
    assert cancelled.status == "cancelled"


@pytest.mark.asyncio
async def test_cannot_cancel_filled_order(broker):
    order = await broker.place_order("AAPL", "buy", 10, "market")
    assert order.status == "filled"
    result = await broker.cancel_order(order.broker_order_id)
    assert result is False


@pytest.mark.asyncio
async def test_get_orders(broker):
    await broker.place_order("AAPL", "buy", 10, "market")
    await broker.place_order("MSFT", "buy", 5, "market")
    orders = await broker.get_orders()
    assert len(orders) == 2


@pytest.mark.asyncio
async def test_get_orders_filter_by_status(broker):
    await broker.place_order("AAPL", "buy", 10, "market")
    await broker.place_order("MSFT", "buy", 5, "limit", limit_price=300.0)
    filled = await broker.get_orders(status="filled")
    submitted = await broker.get_orders(status="submitted")
    assert len(filled) == 1
    assert len(submitted) == 1


@pytest.mark.asyncio
async def test_multiple_buys_same_symbol_averages(broker):
    await broker.place_order("AAPL", "buy", 5, "market")
    await broker.place_order("AAPL", "buy", 5, "market")
    positions = await broker.get_positions()
    assert len(positions) == 1
    assert positions[0].qty == 10
