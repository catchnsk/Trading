"""Tests for risk engine validation logic."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone
from app.services.risk_engine import RiskEngine, RiskViolation


@pytest.fixture
def engine():
    return RiskEngine()


@pytest.fixture
def mock_risk_settings():
    s = MagicMock()
    s.kill_switch_active = False
    s.live_trading_enabled = False
    s.symbol_allowlist = "AAPL,MSFT,GOOGL,SPY,QQQ"
    s.max_notional_per_order = 10000.0
    s.max_position_size = 25000.0
    s.max_orders_per_day = 50
    s.max_daily_loss = 5000.0
    return s


@pytest.mark.asyncio
async def test_kill_switch_blocks_orders(engine, mock_risk_settings):
    mock_risk_settings.kill_switch_active = True
    db = AsyncMock()
    db.execute = AsyncMock(return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=mock_risk_settings)))

    with pytest.raises(RiskViolation, match="Kill switch"):
        await engine.validate_order(db, 1, "AAPL", "buy", 1, 150.0)


@pytest.mark.asyncio
async def test_blocked_symbol_rejected(engine, mock_risk_settings):
    db = AsyncMock()

    # Return risk settings on first call
    db.execute = AsyncMock(return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=mock_risk_settings)))

    with pytest.raises(RiskViolation, match="not in the allowlist"):
        await engine.validate_order(db, 1, "UNKNOWN_TICKER", "buy", 1, 50.0)


@pytest.mark.asyncio
async def test_max_notional_exceeded(engine, mock_risk_settings):
    db = AsyncMock()
    db.execute = AsyncMock(return_value=MagicMock(
        scalar_one_or_none=MagicMock(return_value=mock_risk_settings),
        scalar=MagicMock(return_value=0),
    ))

    with pytest.raises(RiskViolation, match="notional"):
        await engine.validate_order(db, 1, "AAPL", "buy", 100, 150.0)  # 15000 > 10000


def test_allowed_symbols_parsing(engine, mock_risk_settings):
    from app.core.config import get_settings
    settings = get_settings()
    result = engine._get_allowed_symbols(mock_risk_settings, settings)
    assert "AAPL" in result
    assert "MSFT" in result
    assert "UNKNOWN" not in result


def test_allowed_symbols_fallback_to_env(engine):
    from app.core.config import get_settings
    settings = get_settings()
    result = engine._get_allowed_symbols(None, settings)
    assert len(result) > 0
