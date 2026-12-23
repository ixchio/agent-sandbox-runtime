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

## Results

| Model | First try | With retries | Median time per problem |
|-------|-----------|--------------|-------------------------|
| Qwen2.5-Coder 7B | 34 / 35 | 35 / 35 | 43 s |
| Qwen2.5-Coder 1.5B | 27 / 35 | 29 / 35 | 11 s |

One run per model on 2026-12-23. Both ran locally through Ollama 0.40.25 with Q4_K_M weights, on 4 cores of an Intel Xeon server CPU (2.3 GHz, with AMX) and no GPU, so expect other times on your machine. Every answer is in [`benchmarks/`](benchmarks).

- **Qwen2.5-Coder 7B:** One crashed on the first try (`palindrome-001`), and a retry fixed it. That retry used an earlier wording of the retry prompt. In five more runs the problem passed right away, so expect these numbers to move by a problem or so.
- **Qwen2.5-Coder 1.5B:** Four crashed on the first try. Retries fixed two (`index-001`, `graph-001`), but not `json-001`, `csv-001`. Four ran cleanly but printed the wrong thing: `gcd-001`, `list-comp-001`, `freq-001`, `regex-001`.

The loop reacts to crashes and timeouts. It can't tell that a program ran cleanly and printed the wrong thing, so those answers never get a retry.

The problems are small and well known, and a model may have seen them in training. Use them to check that the loop works or to compare settings, not to rank models.

## How a pass is decided

1. The model writes a program for the task.
2. The program runs in the Docker sandbox, with no network.
3. If it crashes, the error goes to the critic and the model tries again, up to 3 attempts in total.
4. It passes only if the program exits cleanly and prints the expected result.

## Run it

```bash
pip install -e .

# Groq
export GROQ_API_KEY=your_key_here
agent-sandbox benchmark --suite full --output results.json

# or a local model through Ollama
ollama pull qwen2.5-coder:7b
LLM_PROVIDER=ollama agent-sandbox benchmark --suite full --output results.json
```

Or run it on GitHub: add a `GROQ_API_KEY` secret, then start the **Benchmark** workflow from the Actions tab.
