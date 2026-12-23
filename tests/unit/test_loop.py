"""
Tests for the Reflexion Loop

These use a fake model and a fake sandbox, so they need no API key and no Docker.
"""

import json
from types import SimpleNamespace

import pytest

from agent_sandbox.config import Settings
from agent_sandbox.orchestrator.graph import AgentGraph
from agent_sandbox.orchestrator.nodes import critic, generator
from agent_sandbox.sandbox.models import ExecutionResult, ExecutionStatus

BROKEN = "print(total)"
FIXED = "total = 1\nprint(total)"
ERROR = "NameError: name 'total' is not defined"


def reply(code: str, **fields) -> str:
    """A model answer in the format the generator asks for."""
    return json.dumps({"code": code, "reasoning": "print the total", "confidence": 0.9} | fields)


class FakeModel:
    """Gives the scripted answers in order, repeats the last one, and records every prompt."""

    def __init__(self, *answers: str | Exception) -> None:
        self.answers = list(answers)
        self.generator_prompts: list[str] = []
        self.critic_prompts: list[str] = []
        self.critic_is_down = False

    async def generate_json(self, system_prompt: str, user_prompt: str, **_) -> SimpleNamespace:
        if system_prompt == critic.SYSTEM_PROMPT:
            self.critic_prompts.append(user_prompt)
            if self.critic_is_down:
                raise TimeoutError
            return SimpleNamespace(
                content=json.dumps({"diagnosis": "total is missing", "fix_suggestion": "define it"})
            )
        self.generator_prompts.append(user_prompt)
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        return SimpleNamespace(content=answer)


class FakeSandbox:
    """Runs nothing. Code works only if it defines total."""

    def __init__(self) -> None:
        self.ran: list[str] = []

    async def execute(self, request) -> ExecutionResult:
        self.ran.append(request.code)
        if "total = 1" in request.code:
            return ExecutionResult(status=ExecutionStatus.SUCCESS, stdout="1\n", exit_code=0)
        return ExecutionResult(status=ExecutionStatus.ERROR, stderr=ERROR, exit_code=1)


@pytest.fixture
def run_loop(monkeypatch):
    """Run the real graph on scripted answers and return the result, the model and the sandbox."""

    async def run(*answers: str | Exception, critic_is_down: bool = False):
        model, sandbox = FakeModel(*answers), FakeSandbox()
        model.critic_is_down = critic_is_down
        for node in (generator, critic):
            monkeypatch.setattr(node, "create_provider", lambda **_: model)
        agent = AgentGraph(sandbox, Settings(_env_file=None, llm_provider="ollama"))
        return await agent.run("Print the total", max_attempts=3), model, sandbox

    return run


class TestReflexionLoop:
    """The loop has to remember what it is fixing, and know when to stop."""

    async def test_retry_sees_the_task_the_code_and_the_error(self, run_loop):
        """A retry without these would be a blind second guess."""
        result, model, _ = await run_loop(reply(BROKEN), reply(FIXED))

        assert result["success"]
        assert result["final_output"] == "1\n"
        for part in ("Print the total", BROKEN, ERROR):
            assert part in model.critic_prompts[0]
        for part in ("Print the total", BROKEN, ERROR, "total is missing"):
            assert part in model.generator_prompts[1]

    async def test_retry_sees_the_error_when_the_critic_is_down(self, run_loop):
        """The critic is a second model call, and it can time out."""
        result, model, _ = await run_loop(reply(BROKEN), reply(FIXED), critic_is_down=True)

        assert result["success"]
        assert ERROR in model.generator_prompts[1]

    async def test_result_reports_the_final_code_and_attempts(self, run_loop):
        """The benchmark and the CLI read both of these."""
        result, _, _ = await run_loop(reply(BROKEN), reply(FIXED))

        assert result["code"] == FIXED
        assert result["attempt"] == 2

    async def test_stops_after_max_attempts(self, run_loop):
        """Code that never works must not loop forever."""
        result, model, _ = await run_loop(reply(BROKEN))

        assert not result["success"]
        assert result["attempt"] == 3
        assert len(model.generator_prompts) == 3

    async def test_good_code_survives_a_weak_explanation(self, run_loop):
        """The whole JSON answer used to be run as Python, which exits cleanly and prints nothing."""
        result, _, sandbox = await run_loop(reply(FIXED, reasoning="ok", confidence=95))

        assert sandbox.ran == [FIXED]
        assert result["final_output"] == "1\n"

    async def test_blocked_code_never_runs_and_the_model_hears_why(self, run_loop):
        """The safety check has to send the model back, not be skipped."""
        result, model, sandbox = await run_loop(reply("eval('total = 1')"), reply(FIXED))

        assert sandbox.ran == [FIXED]
        assert "Blocked: eval()" in model.critic_prompts[0]
        assert result["success"]

    async def test_a_timeout_is_named_in_the_result(self, run_loop):
        """Timeouts carry no message, so the error used to be empty."""
        result, _, sandbox = await run_loop(TimeoutError())

        assert sandbox.ran == []
        assert "TimeoutError" in result["final_output"]
