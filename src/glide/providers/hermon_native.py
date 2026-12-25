"""Opt-in Hermon server. The pinned, process-based hermon: adapter stays separate."""

from __future__ import annotations

import re
from collections.abc import AsyncIterator, Sequence
from contextlib import aclosing

from ..config import Config, ConfigError
from ._http import post_json
from .base import Frame, Message, ProviderError, ToolSpec
from .openai_compatible import OpenAICompatibleProvider


class NativeHermon(OpenAICompatibleProvider):
    vendor = "hermon-native"

    async def stream(
        self,
        messages: list[Message],
        *,
        images: Sequence[Frame] = (),
        tools: Sequence[ToolSpec] = (),
        max_tokens: int = 800,
    ) -> AsyncIterator[str]:
        # Send just an alias until the local service confirms it can handle the
        # input. A stale catalog cannot redirect the subsequent inference call.
        info = await post_json(
            self.base_url.removesuffix("/v1") + "/api/show",
            headers=self.headers(),
            payload={"model": self.model},
            base_url=self.base_url,
        )
        if not isinstance(info, dict):
            raise ProviderError("Expected local Hermon model details")
        details, capabilities = info.get("details"), info.get("capabilities")
        if (
            not isinstance(details, dict)
            or details.get("runner") != "hermon"
            or info.get("remote_model") is not None
            or info.get("remote_host") is not None
            or not isinstance(capabilities, list)
            or "completion" not in capabilities
        ):
            raise ProviderError("Select an installed native Hermon chat model")
        if images and "vision" not in capabilities:
            raise ProviderError("Select a local Hermon vision model for screen frames")
        async with aclosing(super().stream(messages, images=images, tools=tools, max_tokens=max_tokens)) as stream:
            async for delta in stream:
                yield delta


def create(model: str, config: Config) -> NativeHermon:
    base = config.base_url("hermon-native")
    port = re.fullmatch(r"http://127[.]0[.]0[.]1:([1-9][0-9]{0,4})/native/v1", base)
    if not port or int(port[1]) > 65535:
        raise ConfigError("Hermon requires http://127.0.0.1:<port>/native/v1")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", model) or ".." in model:
        raise ConfigError("Select a Hermon model alias without a path")
    return NativeHermon(model, None, base, think_off=True)
