from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass
class ProviderConfig:
    id: str
    type: str
    name: str
    enabled: bool = True
    base_url: str | None = None
    model: str | None = None


class ProviderAdapter(Protocol):
    async def list_models(self, config: ProviderConfig, secret: str | None = None) -> list[dict[str, Any]]: ...
    async def test_connection(self, config: ProviderConfig, secret: str | None = None) -> None: ...
    async def generate(self, config: ProviderConfig, messages: list[dict[str, str]], secret: str | None = None) -> str: ...


def provider_error(status: int) -> str:
    if status in (401, 403):
        return "The provider rejected the API key. Check the credential and account access."
    if status == 404:
        return "The selected model or API endpoint was not found. Check the model ID and endpoint."
    if status == 429:
        return "The provider rate limit or usage quota was reached. Check your plan and try again later."
    if status == 400:
        return "The provider rejected the request. Check the selected model and request compatibility."
    if status >= 500:
        return "The AI provider is temporarily unavailable. Try again later."
    return f"The AI provider returned HTTP {status}."
