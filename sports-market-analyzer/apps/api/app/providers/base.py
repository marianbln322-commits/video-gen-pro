"""Domain port implemented by all odds providers."""

from abc import ABC, abstractmethod
from datetime import datetime

from app.providers.dto import ProviderCapabilities, ProviderPayload


class OddsProvider(ABC):
    name: str

    @property
    @abstractmethod
    def capabilities(self) -> ProviderCapabilities:
        raise NotImplementedError

    @abstractmethod
    def collect(self, *, now: datetime | None = None) -> ProviderPayload:
        """Return provider data normalized into canonical DTOs."""
        raise NotImplementedError
