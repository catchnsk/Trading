"""Factory to create the appropriate broker client based on config."""

from app.services.broker_base import BrokerClient
from app.services.broker_alpaca import AlpacaBrokerClient
from app.services.broker_paper import PaperBrokerClient
from app.core.config import get_settings

_broker_instance: BrokerClient | None = None


def get_broker_client() -> BrokerClient:
    global _broker_instance
    if _broker_instance is not None:
        return _broker_instance

    settings = get_settings()

    if settings.trading_mode == "paper" and not settings.alpaca_api_key:
        _broker_instance = PaperBrokerClient()
    elif settings.default_broker == "alpaca":
        _broker_instance = AlpacaBrokerClient()
    else:
        _broker_instance = PaperBrokerClient()

    return _broker_instance


def reset_broker_client():
    global _broker_instance
    _broker_instance = None
