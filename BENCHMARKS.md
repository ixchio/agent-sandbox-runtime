# Benchmark

35 small coding problems, defined in [`problems.py`](src/agent_sandbox/evaluation/problems.py).

| Suite | Problems | Examples |
|-------|----------|----------|
| `algorithms` | 10 | Fibonacci, binary search, merge sort |
| `error_recovery` | 5 | Division by zero, missing file, bad index |
| `data` | 5 | JSON, CSV, filtering |
| `math` | 5 | Statistics, matrices, quadratics |
| `strings` | 5 | Word counts, compression, vowels |
| `hard` | 5 | Longest common subsequence, knapsack, graph search |
| `full` | 35 | All of the above |

## How a pass is decided

1. The model writes a program for the task.
2. The program runs in the Docker sandbox, with no network.
3. If it crashes, the error goes to the critic and the model tries again.
4. It passes only if the program exits cleanly and prints the expected result.

## Run it

```bash
pip install -e .

# Groq
export GROQ_API_KEY=your_key_here
agent-sandbox benchmark --suite full

# or a local model through Ollama
ollama pull qwen2.5-coder:7b
LLM_PROVIDER=ollama agent-sandbox benchmark --suite full
```
