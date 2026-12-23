# How It Works

A deep dive into the runtime mechanics of Agent Sandbox Runtime.

## The Complete Request Lifecycle

When you run `agent-sandbox run "Calculate fibonacci(10)"`, here's exactly what happens:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         REQUEST LIFECYCLE                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  1. CLI PARSING                                                             │
│     └── Typer parses command → creates task string                          │
│                                                                             │
│  2. RUNTIME INITIALIZATION                                                  │
│     └── Load .env → Create Settings → Initialize SandboxManager             │
│     └── Connect to Docker and find the sandbox image                        │
│                                                                             │
│  3. LANGGRAPH WORKFLOW                                                      │
│     └── Create state machine → Set initial state → Start execution          │
│                                                                             │
│  4. [GENERATE NODE]                                                         │
│     └── Build prompt with task + examples                                   │
│     └── Call LLM (e.g., Groq gpt-oss-120b)                                  │
│     └── Parse response → Extract code + dependencies + reasoning            │
│                                                                             │
│  5. [EXECUTE NODE]                                                          │
│     └── Create a fresh container                                            │
│     └── Mount the code read-only at /sandbox/code.py                        │
│     └── Run with timeout: python /sandbox/code.py                           │
│     └── Capture stdout, stderr, exit_code                                   │
│     └── Remove the container                                                │
│                                                                             │
│  6. [DECISION]                                                              │
│     ├── exit_code == 0? → SUCCESS → Go to step 9                            │
│     └── exit_code != 0? → FAILURE → Continue to step 7                      │
│                                                                             │
│  7. [CRITIQUE NODE] (only if failed)                                        │
│     └── Build critique prompt with code + error                             │
│     └── Call LLM to analyze why it failed                                   │
│     └── Extract specific issues and suggested fixes                         │
│                                                                             │
│  8. [RETRY NODE]                                                            │
│     ├── attempt < max_attempts? → Loop back to step 4 with feedback         │
│     └── attempt >= max_attempts? → Give up → Go to step 9                   │
│                                                                             │
│  9. [FINALIZE]                                                              │
│     └── Package results → Return to user                                    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## The Reflexion Loop in Detail

### What is Reflexion?

Reflexion is a self-improvement technique where an AI agent:
1. Attempts a task
2. Gets feedback (success/failure + error messages)
3. Reflects on what went wrong
4. Tries again with learned knowledge

This mimics how humans learn from mistakes.

### How We Implement It

```python
# Simplified from orchestrator/graph.py

class ReflexionLoop:
    def run(self, task: str) -> Result:
        state = {"task": task, "attempt": 0, "history": []}
        
        while state["attempt"] < MAX_ATTEMPTS:
            # GENERATE: Create code from task description
            # On a retry it also gets the last code, its error and the critique
            code = self.generator.generate(state)
            
            # EXECUTE: Run in Docker sandbox
            result = self.sandbox.execute(code)
            
            if result.success:
                return result  # Done!
            
            # CRITIQUE: Analyze what went wrong
            critique = self.critic.analyze(
                code=code,
                error=result.stderr,
                output=result.stdout
            )
            
            # Learn from this attempt
            state["history"].append({
                "code": code,
                "error": result.stderr,
                "critique": critique
            })
            
            state["attempt"] += 1
        
        return Result(success=False, message="Max retries exceeded")
```

### Real Example: Self-Correction in Action

One real run of Qwen2.5-Coder 7B, through Ollama on 4 CPU cores.

**Task**: "Write a recursive function for the nth Fibonacci number and print the 40th."

**Attempt 1** (LLM generates):
```python
def fibonacci(n):
    if n <= 0:
        return 0
    elif n == 1:
        return 1
    else:
        return fibonacci(n-1) + fibonacci(n-2)

print(fibonacci(40))
```

**Execution**: ❌ Failed
```
Execution timed out after 5074ms
```

**Critique** (LLM analyzes):
> The function is inefficient due to repeated calculations. The recursive calls for fibonacci(n-1) and fibonacci(n-2) are made multiple times, leading to a significant increase in the number of function calls as n increases.
>
> Use memoization to store the results of previous calculations and avoid redundant computations. This can be achieved using a dictionary to cache the results of the function calls.

**Attempt 2** (LLM self-corrects):
```python
def fibonacci(n, memo={0: 0, 1: 1}):
    if n not in memo:
        memo[n] = fibonacci(n-1, memo) + fibonacci(n-2, memo)
    return memo[n]

print(fibonacci(40))
```

**Execution**: ✅ Success (output: `102334155`)

## Docker Sandbox Deep Dive

### Why Docker?

| Approach | Security | Speed | Isolation |
|----------|----------|-------|-----------|
| `eval()` | ❌ Dangerous | ⚡ Fast | ❌ None |
| `subprocess` | ⚠️ Limited | ⚡ Fast | ⚠️ Process-level |
| **Docker** | ✅ Strong | ✓ Good | ✅ Full OS-level |

### Container Configuration

```python
# From sandbox/manager.py

container = client.containers.create(
    image="agent-sandbox-python:latest",
    command=["python", "/sandbox/code.py"],
    
    # RESOURCE LIMITS
    mem_limit="256m",         # 256MB max memory
    memswap_limit="256m",     # No swap
    cpu_period=100000,
    cpu_quota=50000,          # 0.5 CPU cores
    pids_limit=128,           # Stops fork bombs
    
    # SECURITY
    network_disabled=True,    # No internet access
    read_only=True,           # Read-only filesystem
    user="nobody",
    security_opt=["no-new-privileges"],
    cap_drop=["ALL"],         # Drop all capabilities
    
    # ISOLATION
    tmpfs={"/tmp": "size=64m"},  # RAM-backed /tmp
    volumes={code_path: {"bind": "/sandbox/code.py", "mode": "ro"}},
)
```

## LLM Provider Abstraction

### The Interface

All 7 providers implement the same interface:

```python
from abc import ABC, abstractmethod

class LLMProvider(ABC):
    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> GenerateResponse:
        """Generate text completion."""
        pass
    
    @abstractmethod
    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: dict | None = None,
    ) -> GenerateResponse:
        """Generate JSON-structured completion."""
        pass
```

### Provider Selection at Runtime

```python
# From providers/__init__.py

def create_provider(provider_name: str, api_key: str, model: str) -> LLMProvider:
    providers = {
        "groq": GroqProvider,
        "openrouter": OpenRouterProvider,
        "anthropic": AnthropicProvider,
        "google": GoogleProvider,
        "openai": OpenAIProvider,
        "ollama": OllamaProvider,
        "cerebras": CerebrasProvider,
    }
    
    provider_class = providers[provider_name]
    return provider_class(api_key=api_key, model=model)
```

## Structured Output Parsing

### The Problem

LLMs return text. We need structured data.

### Our Solution

1. **System prompt** instructs LLM to output JSON
2. **Pydantic models** validate the response
3. **Retry** if parsing fails

```python
# From orchestrator/nodes/generator.py

class GeneratedCode(BaseModel):
    code: str
    dependencies: list[str]
    reasoning: str
    confidence: float

async def generate(self, state: GraphState) -> GraphState:
    response = await self.provider.generate_json(
        system_prompt=GENERATOR_PROMPT,
        user_prompt=state["task"],
    )
    
    # Parse and validate
    generated = GeneratedCode.model_validate_json(response.content)
    
    return {
        "code": generated.code,
        "dependencies": generated.dependencies,
        "reasoning": generated.reasoning,
        "confidence": generated.confidence,
    }
```

## Error Handling Philosophy

### Graceful Degradation

```python
# Every external call is wrapped in try/except

async def execute(self, code: str) -> ExecutionResult:
    try:
        container = await self._get_container()
        result = await self._run_code(container, code)
        return ExecutionResult(success=True, output=result.stdout)
    
    except docker.errors.ContainerError as e:
        # Container crashed - return error for critique
        return ExecutionResult(success=False, error=str(e))
    
    except asyncio.TimeoutError:
        # Timeout - kill container, return timeout error
        return ExecutionResult(success=False, error="Execution timed out")
    
    except Exception as e:
        # Unexpected - log and return generic error
        logger.exception("Unexpected error in sandbox")
        return ExecutionResult(success=False, error="Internal error")
```

### Retry at Every Level

1. **LLM calls**: The Groq and OpenAI clients retry rate limits with exponential backoff
2. **Reflexion loop**: Failed code goes back to the model, up to 3 attempts in total

## Observability

### Structured Logging

```python
import structlog

logger = structlog.get_logger()

# Every significant operation is logged
logger.info(
    "Code generated",
    task=task[:100],
    code_lines=code.count('\n'),
    confidence=generated.confidence,
    provider=self.settings.llm_provider,
)
```

### Log Output Example

```
2024-12-19 12:00:01 [info] Agent workflow started task="Calculate fibonacci(10)"
2024-12-19 12:00:01 [info] Code generated code_lines=8 confidence=0.95
2024-12-19 12:00:02 [info] Sandbox execution started container_id="abc123"
2024-12-19 12:00:02 [info] Execution complete exit_code=0 duration_ms=134
2024-12-19 12:00:02 [info] Agent workflow completed success=true attempts=1
```
