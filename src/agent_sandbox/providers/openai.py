"""
OpenAI Provider
===============

OpenAI API provider for GPT models.
"""

import time
from collections.abc import AsyncIterator

import structlog
from openai import AsyncOpenAI

from agent_sandbox.providers.base import (
    MIN_TOKENS_WITH_THINKING,
    LLMProvider,
    LLMResponse,
    ProviderConfig,
)

logger = structlog.get_logger()


class OpenAIProvider(LLMProvider):
    """
    OpenAI GPT API provider.

    Features:
    - Native JSON mode
    - Function calling
    - Streaming support
    - Wide model selection
    """

    name = "openai"
    supports_json_mode = True
    supports_streaming = True

    def __init__(self, config: ProviderConfig) -> None:
        super().__init__(config)
        self.client = AsyncOpenAI(
            api_key=config.api_key,
            base_url=config.base_url,
            timeout=config.timeout,
            max_retries=config.max_retries,
        )

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        """Generate completion using OpenAI."""
        start_time = time.time()

        response = await self.client.chat.completions.create(
            model=self.config.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            # No temperature: models that reason accept only the default.
            max_completion_tokens=max(
                max_tokens or self.config.max_tokens, MIN_TOKENS_WITH_THINKING
            ),
        )

        latency_ms = (time.time() - start_time) * 1000

        return LLMResponse(
            content=response.choices[0].message.content or "",
            model=response.model,
            provider=self.name,
            prompt_tokens=response.usage.prompt_tokens if response.usage else 0,
            completion_tokens=response.usage.completion_tokens if response.usage else 0,
            total_tokens=response.usage.total_tokens if response.usage else 0,
            finish_reason=response.choices[0].finish_reason,
            latency_ms=latency_ms,
        )

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        """Generate JSON completion using OpenAI."""
        start_time = time.time()

        response = await self.client.chat.completions.create(
            model=self.config.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            # No temperature: models that reason accept only the default.
            max_completion_tokens=max(
                max_tokens or self.config.max_tokens, MIN_TOKENS_WITH_THINKING
            ),
            response_format={"type": "json_object"},
        )

        latency_ms = (time.time() - start_time) * 1000

        return LLMResponse(
            content=response.choices[0].message.content or "",
            model=response.model,
            provider=self.name,
            prompt_tokens=response.usage.prompt_tokens if response.usage else 0,
            completion_tokens=response.usage.completion_tokens if response.usage else 0,
            total_tokens=response.usage.total_tokens if response.usage else 0,
            finish_reason=response.choices[0].finish_reason,
            latency_ms=latency_ms,
        )

    async def stream(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float | None = None,
    ) -> AsyncIterator[str]:
        """Stream completion using OpenAI."""
        stream = await self.client.chat.completions.create(
            model=self.config.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_completion_tokens=max(self.config.max_tokens, MIN_TOKENS_WITH_THINKING),
            stream=True,
        )

        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
