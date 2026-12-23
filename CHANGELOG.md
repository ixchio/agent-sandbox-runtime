# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed
- Every retry gets the task, the last code and the error, and the loop stops after 3 attempts
- Default models that providers had shut down, including the Groq one in the Quick Start
- `agent-sandbox serve` crashed at startup
- A local model that had to load first ran into a hidden 60 second limit, and the error was empty
- One benchmark answer key rejected a correct answer

### Changed
- The sandbox stops at 128 processes, and its filesystem is read-only except for 64 MB in `/tmp`
- The benchmark reports first try and with retries, and `--output` saves every result

### Added
- `LLM_TIMEOUT_SECONDS`, the time limit for one model call
- Measured results for Qwen2.5-Coder 7B and 1.5B

### Removed
- Scores that were never measured, and the scripts that printed them
- Claims about features that are not in the code: a container pool, vector memory, checkpoints and Redis caching

## [1.0.0] - 2025-12-19

### 🎉 Initial Release

**Agent Sandbox Runtime** - A production-grade self-correcting AI agent platform with sandboxed execution.

### ✨ Features

- **Self-Correcting Agents** - Automatic error recovery and retry mechanisms
- **Swarm Intelligence** - Multi-agent orchestration with specialized roles (Architect, Coder, Reviewer, Debugger)
- **Sandboxed Execution** - Secure Docker-based code execution with resource limits and network isolation
- **Multi-Provider LLM Support** - Groq, OpenAI, Anthropic, and Google Gemini integration
- **LangGraph Orchestration** - State machine-based agent workflows
- **Real-time Streaming** - WebSocket-based live output streaming
- **API Server** - FastAPI backend with structured logging

### 🏗️ Architecture

- Modular plugin system for extensibility
- Contract-based validation for reliability
- Comprehensive test suite with unit, integration, and E2E tests
- Docker Compose setup for local development
- Railway deployment configuration

### 📚 Documentation

- Comprehensive README with installation guide
- Architecture documentation (`docs/ARCHITECTURE.md`)
- Capabilities reference (`docs/CAPABILITIES.md`)
- How It Works guide (`docs/HOW_IT_WORKS.md`)
- GitHub Pages documentation site

### 🔧 DevOps

- GitHub Actions CI/CD pipeline
- Automated testing and linting
- Docker image builds
- GitHub Pages documentation deployment

[1.0.0]: https://github.com/ixchio/agent-sandbox-runtime/releases/tag/v1.0.0
