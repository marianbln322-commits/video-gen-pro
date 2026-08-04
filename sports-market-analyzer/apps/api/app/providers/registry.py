"""Runtime provider registry; analysis and persistence never import concrete adapters."""

from app.core.config import get_settings
from app.providers.base import OddsProvider
from app.providers.mock import MockOddsProvider


def get_active_provider() -> OddsProvider:
    """Build the configured provider adapter without leaking it into core services."""
    provider_name = get_settings().active_provider.casefold()
    if provider_name == "mock":
        return MockOddsProvider()
    raise ValueError(f"Provider adapter is not installed: {provider_name}")
