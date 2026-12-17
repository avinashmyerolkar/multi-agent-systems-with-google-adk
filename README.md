<div align="center">

# 🤖 Multi-Agent Systems with Google ADK

**Building production-style multi-agent AI systems with Google's Agent Development Kit, one milestone at a time.**

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Google ADK](https://img.shields.io/badge/Google%20ADK-2.17-4285F4?logo=google&logoColor=white)](https://google.github.io/adk-docs/)
[![LiteLLM](https://img.shields.io/badge/LiteLLM-model--agnostic-7C3AED)](https://docs.litellm.ai/)
[![Status](https://img.shields.io/badge/status-in%20progress-F59E0B)](#-roadmap)

</div>

---

## 📌 About

This repository documents my hands-on work with the **[Google Agent Development Kit (ADK)](https://google.github.io/adk-docs/)**, an open-source framework for building, evaluating and deploying AI agents.

The goal is to grow from a single LLM agent into a **coordinated multi-agent system** with tools, delegation, memory and evaluation. Each milestone is committed separately so the progression stays easy to follow.

## ✨ What's built so far

### Milestone 1: Foundation agent ✅

- Set up an isolated **Python 3.13 virtual environment** and installed `google-adk` with its extensions
- Scaffolded the agent app with the **ADK CLI** (`adk create`)
- Defined a `root_agent` with a name, description, instruction and model
- Made the agent **model-agnostic** through **LiteLLM**: it currently runs on OpenAI `gpt-4o`, and switching to Gemini is a one-line change
- Tuned the generation behaviour with `GenerateContentConfig` (temperature, output-token limit)
- Kept secrets out of source control: API keys load from `.env`, and only `.env.example` is committed
- Ran and tested the agent in the **ADK Dev UI** (`adk web`) and the **CLI** (`adk run`)

## 🏗️ Architecture

```mermaid
flowchart LR
    U([👤 User]) -->|query| R[ADK Runner<br/>adk web / adk run]
    R --> A[🤖 root_agent<br/>LlmAgent]
    A -->|LiteLLM| M[(LLM<br/>gpt-4o / Gemini)]
    M -->|response| A
    A -->|events| R
    R -->|answer| U
```

## 📁 Project structure

```
multi-agent-systems-with-google-adk/
├── root_agent/
│   ├── __init__.py        # Exposes the agent module to the ADK loader
│   ├── agent.py           # root_agent definition
│   └── .gitignore         # Ignores .env and local ADK state
├── .env.example           # Template for the required API keys
├── requirements.txt
└── README.md
```

## 🧩 The agent

```python
from google.adk.agents.llm_agent import Agent
from google.adk.models.lite_llm import LiteLlm
from google.genai import types

root_agent = Agent(
    model=LiteLlm(model="openai/gpt-4o"),   # or simply: model="gemini-3.5-flash"
    name="root_agent",
    description="A helpful assistant for user questions.",
    instruction="Answer user questions to the best of your knowledge",
    generate_content_config=types.GenerateContentConfig(
        temperature=0.3,
        max_output_tokens=800,
    ),
)
```

## 🚀 Getting started

**1. Clone and create a virtual environment**

```bash
git clone https://github.com/avinashmyerolkar/multi-agent-systems-with-google-adk.git
cd multi-agent-systems-with-google-adk
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**2. Add your API keys**

```bash
cp .env.example root_agent/.env
# then edit root_agent/.env and fill in OPENAI_API_KEY and/or GOOGLE_API_KEY
```

**3. Run the agent**

```bash
adk web .            # browser Dev UI with an event trace, at http://localhost:8000
adk run root_agent   # interactive chat in the terminal
```

> 💡 **zsh users:** quote package extras when installing by hand: `pip install "google-adk[extensions]"`.

## 🗺️ Roadmap

- [x] **Milestone 1:** Foundation agent (setup, configuration, Dev UI and CLI)
- [ ] **Milestone 2:** Tools: custom Python function tools and built-in tools
- [ ] **Milestone 3:** Multi-agent delegation: a coordinator with specialist sub-agents
- [ ] **Milestone 4:** Workflow agents: `SequentialAgent`, `ParallelAgent`, `LoopAgent`
- [ ] **Milestone 5:** State, sessions and memory
- [ ] **Milestone 6:** Evaluation with `adk eval`
- [ ] **Milestone 7:** Deployment (API server / Cloud Run)

## 🛠️ Tech stack

| Layer | Technology |
|---|---|
| Agent framework | Google Agent Development Kit (ADK) 2.17 |
| Model access | LiteLLM (OpenAI `gpt-4o`), Gemini through `google-genai` |
| Language | Python 3.13 |
| Configuration | `python-dotenv` / `.env` |

## 👤 Author

**Avinash Yerolkar**: [GitHub @avinashmyerolkar](https://github.com/avinashmyerolkar)

If you find this useful, consider giving the repo a ⭐.
