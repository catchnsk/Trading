from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "TradingPlatform"
    environment: str = "development"
    debug: bool = True
    secret_key: str = "change-me"
    log_level: str = "INFO"

    # Postgres
    database_url: str = "postgresql+asyncpg://trader:trader_secret@postgres:5432/trading"
    database_url_sync: str = "postgresql://trader:trader_secret@postgres:5432/trading"

    # Redis
    redis_url: str = "redis://redis:6379/0"

    # JWT
    jwt_secret_key: str = "change-me-jwt"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    jwt_refresh_token_expire_days: int = 7

    # Alpaca
    alpaca_api_key: str = ""
    alpaca_secret_key: str = ""
    alpaca_base_url: str = "https://paper-api.alpaca.markets"
    alpaca_data_url: str = "https://data.alpaca.markets"

    # Trading
    live_trading_enabled: bool = False
    default_broker: str = "alpaca"
    trading_mode: str = "paper"

    # Risk limits
    max_orders_per_day: int = 50
    max_notional_per_order: float = 10000.0
    max_position_size: float = 25000.0
    max_daily_loss: float = 5000.0

    # Symbol allowlist
    symbol_allowlist: str = "AAPL,MSFT,GOOGL,AMZN,TSLA,META,NVDA,SPY,QQQ,IWM"

    # Celery
    celery_broker_url: str = "redis://redis:6379/1"
    celery_result_backend: str = "redis://redis:6379/2"

    @property
    def allowed_symbols(self) -> set[str]:
        return {s.strip().upper() for s in self.symbol_allowlist.split(",") if s.strip()}

    @property
    def is_live(self) -> bool:
        return self.live_trading_enabled and self.trading_mode == "live"

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
