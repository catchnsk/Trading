"""Tests for strategy runner decision logic."""

import pytest
from app.strategies.ma_crossover import MACrossoverStrategy


@pytest.fixture
def strategy():
    return MACrossoverStrategy({
        "symbols": ["SPY"],
        "fast_period": 3,
        "slow_period": 5,
        "qty": 1,
    })


def test_hold_when_insufficient_data(strategy):
    bars = [{"close": 100.0 + i} for i in range(3)]
    signal = strategy.compute_signal(bars)
    assert signal == "hold"


def test_hold_when_no_crossover(strategy):
    # Steady uptrend, fast always above slow
    bars = [{"close": 100.0 + i * 0.5} for i in range(10)]
    signal = strategy.compute_signal(bars)
    assert signal == "hold"


def test_bullish_crossover_detected():
    strategy = MACrossoverStrategy({"fast_period": 2, "slow_period": 4, "qty": 1})
    # Construct bars where fast MA crosses above slow MA
    # Slow MA is over fast, then fast catches up
    bars = [
        {"close": 100.0},  # 0
        {"close": 99.0},   # 1
        {"close": 98.0},   # 2
        {"close": 97.0},   # 3
        {"close": 96.0},   # 4 — prev: fast=96.5, slow=97.5 => fast < slow
        {"close": 100.0},  # 5 — now: fast=98.0, slow=97.75 => fast > slow => BUY
    ]
    signal = strategy.compute_signal(bars)
    assert signal == "buy"


def test_bearish_crossover_detected():
    strategy = MACrossoverStrategy({"fast_period": 2, "slow_period": 4, "qty": 1})
    bars = [
        {"close": 96.0},   # 0
        {"close": 97.0},   # 1
        {"close": 98.0},   # 2
        {"close": 99.0},   # 3
        {"close": 100.0},  # 4 — prev: fast=99.5, slow=98.5 => fast > slow
        {"close": 95.0},   # 5 — now: fast=97.5, slow=98.0 => fast < slow => SELL
    ]
    signal = strategy.compute_signal(bars)
    assert signal == "sell"


def test_get_reason(strategy):
    bars = [{"close": 100.0 + i} for i in range(10)]
    reason = strategy.get_reason(bars)
    assert "Fast MA" in reason
    assert "Slow MA" in reason


def test_get_reason_insufficient_data(strategy):
    bars = [{"close": 100.0}]
    reason = strategy.get_reason(bars)
    assert reason == "Insufficient data"


def test_custom_periods():
    strategy = MACrossoverStrategy({
        "fast_period": 10,
        "slow_period": 30,
        "qty": 5,
    })
    assert strategy.fast_period == 10
    assert strategy.slow_period == 30
    assert strategy.qty == 5
