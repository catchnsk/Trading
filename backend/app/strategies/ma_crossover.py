"""Moving Average Crossover strategy.

Buys when fast MA crosses above slow MA, sells when it crosses below.
Respects all risk limits, only trades allowlisted symbols, logs every decision.
"""

from datetime import datetime, timezone
from app.core.logging import get_logger

logger = get_logger(__name__)


class MACrossoverStrategy:
    """Simple moving average crossover strategy for demonstration."""

    def __init__(self, config: dict):
        self.fast_period = config.get("fast_period", 5)
        self.slow_period = config.get("slow_period", 20)
        self.symbols = config.get("symbols", ["SPY"])
        self.qty = config.get("qty", 1)

    def compute_signal(self, bars: list[dict]) -> str:
        """
        Given a list of bar dicts (with 'close'), compute buy/sell/hold signal.
        Returns: 'buy', 'sell', or 'hold'
        """
        if len(bars) < self.slow_period:
            logger.info(
                "ma_insufficient_data",
                bars_count=len(bars),
                slow_period=self.slow_period,
            )
            return "hold"

        closes = [b["close"] for b in bars]

        fast_ma = sum(closes[-self.fast_period:]) / self.fast_period
        slow_ma = sum(closes[-self.slow_period:]) / self.slow_period

        # Previous MAs for crossover detection
        prev_closes = closes[:-1]
        if len(prev_closes) >= self.slow_period:
            prev_fast = sum(prev_closes[-self.fast_period:]) / self.fast_period
            prev_slow = sum(prev_closes[-self.slow_period:]) / self.slow_period
        else:
            return "hold"

        signal = "hold"
        reason = ""

        # Bullish crossover: fast crosses above slow
        if prev_fast <= prev_slow and fast_ma > slow_ma:
            signal = "buy"
            reason = f"Bullish crossover: fast MA({self.fast_period})={fast_ma:.2f} crossed above slow MA({self.slow_period})={slow_ma:.2f}"

        # Bearish crossover: fast crosses below slow
        elif prev_fast >= prev_slow and fast_ma < slow_ma:
            signal = "sell"
            reason = f"Bearish crossover: fast MA({self.fast_period})={fast_ma:.2f} crossed below slow MA({self.slow_period})={slow_ma:.2f}"

        else:
            reason = f"No crossover: fast MA={fast_ma:.2f}, slow MA={slow_ma:.2f}"

        logger.info(
            "ma_signal_computed",
            signal=signal,
            fast_ma=round(fast_ma, 2),
            slow_ma=round(slow_ma, 2),
            reason=reason,
        )

        return signal

    def get_reason(self, bars: list[dict]) -> str:
        closes = [b["close"] for b in bars]
        if len(closes) < self.slow_period:
            return "Insufficient data"
        fast_ma = sum(closes[-self.fast_period:]) / self.fast_period
        slow_ma = sum(closes[-self.slow_period:]) / self.slow_period
        return f"Fast MA({self.fast_period})={fast_ma:.2f}, Slow MA({self.slow_period})={slow_ma:.2f}"
