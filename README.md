<div align="center">

# 🧠 Agent Sandbox Runtime ⚡
### *The "Self-Correcting" Architecture That Actually Works*

[![MIT License](https://img.shields.io/badge/License-MIT-success.svg?style=flat-square)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-blue.svg?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-Sandboxed-2496ED.svg?style=flat-square&logo=docker&logoColor=white)](https://www.docker.com/)

<br/>

> **"It's like giving your AI agent a private gym where it trains until it beats the task."** 🏋️‍♂️✨

<br/>

[🚀 **Quick Start**](#-quick-start) &nbsp;•&nbsp; [📖 **Documentation**](docs/) &nbsp;•&nbsp; [⚔️ **Battle Benchmarks**](#-benchmarks--performance)

</div>

---

## 🎐 What Is This?

Most AI agents are like eager interns: they write code, hand it to you, and pray it works. When it breaks, you have to fix it. `(ノಠ益ಠ)ノ彡┻━┻`

**Agent Sandbox Runtime** is different. It's a **secure, self-correcting runtime** that treats code generation like a loop, not a one-off:

1.  **Generate** code with the model you pick 🤖
2.  **Execute** inside a locked-down Docker container 🔒
3.  **Explode?** 💥 Catch the error, analyze the stack trace.
4.  **Fix it.** 🛠️ Rewrite the code.
5.  **Repeat** until it works or hits the retry limit.

The result? **Code that actually runs.** `(⌐■_■)`

---

## 🌊 Flow & Architecture

We call it the **Reflexion Loop**: run the code, read the error, fix it, run it again.

```mermaid
graph LR
    A[User Task] --> B(Generate)
    B --> C{Sandbox Execution}
    C -->|✅ Success| D[Return Result]
    C -->|❌ Failure| E[Critique & Fix]
    E --> B
    style C fill:#ff9,stroke:#333,stroke-width:2px
    style E fill:#f9f,stroke:#333,stroke-width:2px
```


### 🧠 Swarm Intelligence `[Optional]`
A separate module, `agent_sandbox.swarm`, gives one task to a council of specialized agents. The main loop does not use it.
*   🎩 **The Architect** - Plans the structure.
*   💻 **The Coder** - Writes the raw Python.
*   🧐 **The Critic** - Hunts for logic bugs.
*   ⚡ **The Optimizer** - Makes it faster and cleaner.
*   🛡️ **The Security** - Ensures no shenanigans (rm -rf /).

---

## 🔩 System Core & Capabilities

Under the hood, this isn't just a wrapper. It's a full-blown runtime environment.

### 🛡️ The Safety Contract (Sandboxing)
Every line of code runs inside an ephemeral Docker container. These are the defaults, and `.env` can change the memory, CPU and time limits.
*   **No Network Access:** Code cannot call home or download malware. `[OFFLINE]`
*   **Resource Limits:** Capped at 256MB RAM / 0.5 CPU / 128 processes. No fork bombs. `[CAPPED]`
*   **Timeouts:** Hard cut-off at 5 seconds. No infinite loops. `[STRICT]`
*   **Ephemeral:** Container dies immediately after execution. No persistence. `[CLEAN]`

### 🔌 Provider Agnostic Layer
Switch intelligence providers instantly via `.env`. logic remains the same.
*   `GROQ` (Llama 3 70B) - *Recommended for speed*
*   `OPENAI` (GPT-4o) - *Best for complex logic*
*   `ANTHROPIC` (Claude 3.5 Sonnet) - *Best for code quality*
*   `OLLAMA` (DeepSeek Coder / Qwen) - *100% Local & Private*

### 💾 Memory & State (LangGraph)
A LangGraph state machine carries the whole context through the reflection loop.
*   **Retry Context:** Every retry gets the task, the last code and what went wrong.
*   **Attempt History:** The result keeps the earlier attempts, with their errors and critiques.
*   **Structured Output:** Models answer in JSON, and the code passes a safety check before it runs.


---

## 🎨 Visual Showcase

| The Awakening (Swarm Init) 🌌 | Code Alchemy (Generation) ⚗️ |
|:-----------------------------:|:----------------------------:|
| ![Swarm Init](docs/screenshots/demo_1_swarm_init.png) | ![Code Gen](docs/screenshots/demo_2_code_generation.png) |

| The Solution 📜 | Victory (Result) 🏆 |
|:------------------:|:-----------------------:|
| ![Solution](docs/screenshots/demo_3_solution.png) | ![Result](docs/screenshots/demo_4_result.png) |

### 🎬 Witness the Magic
See the agent build a full snake game from scratch in under 30 seconds.

[![Watch Demo](https://img.shields.io/badge/▶️_Watch_Demo-YouTube-red?style=for-the-badge&logo=youtube)](https://youtu.be/9x3v3XjQHbQ)

---

## ⚔️ Benchmarks & Performance

The repo ships 35 coding problems: algorithms, error recovery, data, math, strings, dynamic programming and data structures. Each answer runs in the sandbox, and it only passes if the code exits cleanly and prints the right result.

```bash
agent-sandbox benchmark --suite full
```

[BENCHMARKS.md](BENCHMARKS.md) lists the problems and how a pass is decided.

---

## 🚀 Quick Start

Get up and running faster than you can say "Segmentational Fault".

You need Docker running, and one model: a free [Groq](https://console.groq.com) key, or a local one through [Ollama](https://ollama.com).

```bash
# 1. Clone the Scroll
git clone https://github.com/ixchio/agent-sandbox-runtime.git
cd agent-sandbox-runtime

# 2. Summon Dependencies
pip install -e .

# 3. Configure Your Mana
export GROQ_API_KEY=your_key
# or go local, no key needed:
# ollama pull qwen2.5-coder:7b && export LLM_PROVIDER=ollama

# 4. Cast Spell
agent-sandbox run "Calculate the first 10 prime numbers"
```

`.env.example` lists every setting. Copy it to `.env` to keep yours.

---

## ⚙️ Power Ups (Configuration)

Adjust your runtime environment via `.env` or environment variables.

| Variable | Description | Default |
|:---------|:------------|:--------:|
| `LLM_PROVIDER` | Choose your champion: `groq`, `openai`, `anthropic`, `ollama` | `groq` |
| `MAX_REFLEXION_ATTEMPTS` | How many times to try fixing bugs before giving up? | `3` |
| `SANDBOX_TIMEOUT_SECONDS` | Max execution time (prevent infinite loops) | `5.0` |
| `LLM_TIMEOUT_SECONDS` | How long one model call may take. Raise it for local models on a slow machine | `30.0` |

---

## 🤝 Join the Guild (Contributing)

We are building the future of agentic coding. Want to help?
Check out [CONTRIBUTING.md](CONTRIBUTING.md) for the rules of engagement.

**We love PRs!** `(ﾉ◕ヮ◕)ﾉ*:･ﾟ✧`

---

<div align="center">

**Built with 💜 by the Open Source Community**

[Report Bug 🐛](https://github.com/ixchio/agent-sandbox-runtime/issues) • [Request Feature 💡](https://github.com/ixchio/agent-sandbox-runtime/issues)

</div>
