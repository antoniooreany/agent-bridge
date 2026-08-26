# 🌉 Agent Bridge

**Agent Bridge** is an automated bi-directional bridge between **Antigravity CLI** and external AI providers (**Google Gemini with multi-key rotation**, **OpenAI ChatGPT**, **Ollama local models**, **Anthropic Claude**, **Perplexity AI**, and offline **Mock** simulation).

[![Tests](https://img.shields.io/badge/tests-37%20passed-brightgreen.svg)](#)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](#)
[![SpecKit](https://img.shields.io/badge/SpecKit-v0.14.3-purple.svg)](#)

---

## 🌟 Supported AI Providers

| Provider | ID | Description | Default Model |
|---|---|---|---|
| **Mock** | `mock` | 100% offline simulation without keys or internet | `mock-agent-v1` |
| **Google Gemini** | `gemini` | Google AI Studio with **automatic multi-key rotation** across 4+ accounts on HTTP 429 quota limits | `gemini-2.5-pro` |
| **OpenAI** | `openai` | ChatGPT (`gpt-4o`, `gpt-4o-mini`, `o3-mini`, `o1`) | `gpt-4o` |
| **Ollama** | `ollama` | 100% free local models (`qwen2.5-coder`, `deepseek-r1`, `llama3.2`) | `qwen2.5-coder` |
| **Anthropic** | `claude` | Claude (`claude-3-7-sonnet`, `claude-3-5-haiku`) | `claude-3-7-sonnet-20250219` |
| **Perplexity** | `perplexity` | Web-grounded reasoning (`sonar-pro`, `sonar`) | `sonar-pro` |

---

## 🚀 Quick Start

### 1. Installation

```powershell
# Clone repository
if (!(Test-Path "agent-bridge")) { git clone https://github.com/antoniooreany/agent-bridge.git }
cd agent-bridge

# Create & activate virtual environment
if (!(Test-Path ".venv")) { python -m venv .venv }
.venv\Scripts\pip install -q -r requirements.txt
```

### 2. Launching Interactive Web Dashboard (UI)

```powershell
if (!(Test-Path ".venv")) { python -m venv .venv; .venv\Scripts\pip install -q -r requirements.txt }
.venv\Scripts\python -m agent_bridge.cli --ui
```
Opens the interactive Web UI at `http://127.0.0.1:8765`, where you can select providers, configure multi-keys, start/stop loops, and observe the live bi-directional stream.

---

## 💻 CLI Usage Examples

### 1. Instant Offline Test (Mock Mode, 0 keys needed)
```powershell
if (!(Test-Path ".venv")) { python -m venv .venv; .venv\Scripts\pip install -q -r requirements.txt }
.venv\Scripts\python -m agent_bridge.cli --provider mock --prompt "Solve task X"
```

### 2. Google Gemini with 4 Accounts Multi-Key Rotation
```powershell
# Supply one or multiple keys (comma-separated). Rotates automatically on 429!
$env:GEMINI_API_KEYS = "AIzaSyKey1...,AIzaSyKey2...,AIzaSyKey3...,AIzaSyKey4..."
if (!(Test-Path ".venv")) { python -m venv .venv; .venv\Scripts\pip install -q -r requirements.txt }
.venv\Scripts\python -m agent_bridge.cli --provider gemini --model gemini-2.5-pro --prompt "Review code"
```

### 3. OpenAI (ChatGPT)
```powershell
$env:OPENAI_API_KEY = "sk-proj-..."
if (!(Test-Path ".venv")) { python -m venv .venv; .venv\Scripts\pip install -q -r requirements.txt }
.venv\Scripts\python -m agent_bridge.cli --provider openai --model gpt-4o --prompt "Build feature Y"
```

### 4. Local Ollama (Free, Local GPU/CPU)
```powershell
if (!(Test-Path ".venv")) { python -m venv .venv; .venv\Scripts\pip install -q -r requirements.txt }
.venv\Scripts\python -m agent_bridge.cli --provider ollama --model qwen2.5-coder --prompt "Refactor functions"
```

### 5. Anthropic Claude
```powershell
$env:ANTHROPIC_API_KEY = "sk-ant-..."
if (!(Test-Path ".venv")) { python -m venv .venv; .venv\Scripts\pip install -q -r requirements.txt }
.venv\Scripts\python -m agent_bridge.cli --provider claude --model claude-3-7-sonnet-20250219 --prompt "Design system"
```

---

## 🧪 Testing (TDD)

```powershell
if (!(Test-Path ".venv")) { python -m venv .venv; .venv\Scripts\pip install -q -r requirements.txt }
.venv\Scripts\pytest
```

---

## 📐 Architecture & Principles
- **Spec-Driven Development (SDD)**: Formulated in `.specify/memory/constitution.md` and `specs/`.
- **Gitflow**: `main`, `develop`, `feature/*`, `chore/*`.
- **Zero Magic Numbers**: Strict constants registry in `src/agent_bridge/constants.py`.
