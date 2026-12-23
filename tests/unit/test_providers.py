"""
Tests for the Providers

No API key needed: these look at the request each provider would send.
"""

import json
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient

from agent_sandbox import main
from agent_sandbox.config import Settings
from agent_sandbox.orchestrator.nodes.generator import GeneratorNode
from agent_sandbox.providers.anthropic import AnthropicProvider
from agent_sandbox.providers.base import ProviderConfig
from agent_sandbox.providers.factory import DEFAULTS
from agent_sandbox.providers.openai import OpenAIProvider

ANSWER = '{"code": "print(1)"}'


@pytest.fixture
def config():
    return ProviderConfig(api_key="test", model="any-model")


@pytest.mark.parametrize("provider", DEFAULTS)
def test_default_models_agree(provider):
    """The settings and the factory each keep a list."""
    settings = Settings(_env_file=None, llm_provider=provider)
    assert settings.get_provider_model() == DEFAULTS[provider]


async def test_anthropic_request(config):
    """Current Claude models return an error for a temperature, and think before they answer."""
    sent = {}

    def answer(request: httpx.Request) -> httpx.Response:
        sent.update(json.loads(request.content))
        thinking = {"type": "thinking", "thinking": "One line will do."}
        return httpx.Response(200, json={"content": [thinking, {"type": "text", "text": ANSWER}]})

    provider = AnthropicProvider(config)
    provider.client = httpx.AsyncClient(
        base_url=provider.BASE_URL, transport=httpx.MockTransport(answer)
    )
    response = await provider.generate_json("system", "user", temperature=0.2, max_tokens=1024)

    assert response.content == ANSWER
    assert "temperature" not in sent
    assert sent["max_tokens"] >= 8192


async def test_openai_request(config, monkeypatch):
    """Reasoning models reject both temperature and max_tokens."""
    sent = {}

    async def create(**request):
        sent.update(request)
        choice = SimpleNamespace(message=SimpleNamespace(content=ANSWER), finish_reason="stop")
        return SimpleNamespace(choices=[choice], model="any-model", usage=None)

    provider = OpenAIProvider(config)
    monkeypatch.setattr(provider.client.chat.completions, "create", create)
    response = await provider.generate_json("system", "user", temperature=0.2, max_tokens=1024)

    assert response.content == ANSWER
    assert not {"temperature", "max_tokens"} & sent.keys()
    assert sent["max_completion_tokens"] >= 8192


def test_api_server_starts(monkeypatch):
    """It used to stop at startup on a setting that does not exist."""

    async def nothing(self):
        pass

    monkeypatch.setattr(main.SandboxManager, "initialize", nothing)
    monkeypatch.setattr(main.SandboxManager, "cleanup", nothing)
    with TestClient(main.app) as client:
        assert client.get("/health").status_code == 200


@pytest.mark.parametrize(
    "settings, seconds",
    [
        ({"llm_provider": "groq", "groq_api_key": "test"}, 30),
        ({"llm_provider": "ollama"}, 300),
        ({"llm_provider": "ollama", "llm_timeout_seconds": 45}, 45),
    ],
)
def test_time_limit_for_one_model_call(settings, seconds):
    limit = GeneratorNode(Settings(_env_file=None, **settings)).provider.client.timeout

    assert getattr(limit, "read", limit) == seconds
