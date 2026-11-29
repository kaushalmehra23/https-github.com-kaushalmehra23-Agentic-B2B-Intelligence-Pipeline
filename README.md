# 🧠 Vantage - AI-Powered Customer Intelligence Copilot

**Ask questions about your clients in plain English. Get deep, evidence-backed intelligence in seconds.**

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![LangGraph](https://img.shields.io/badge/LangGraph-Agentic_AI-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://langchain-ai.github.io/langgraph/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org)
[![Groq](https://img.shields.io/badge/GPT--OSS--120B-Groq-F58025?style=for-the-badge)](https://groq.com)
[![Gemini](https://img.shields.io/badge/Gemini_3.5_Flash_Lite-Google-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)

*An enterprise-grade, multi-agent AI system that transforms natural-language queries into actionable B2B customer insights — powered by stateful LLM orchestration, structured SQL retrieval, and dense semantic search.*

---

## 📌 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Performance & Evaluation](#-performance--evaluation)
- [System Architecture](#-system-architecture)
- [Agent Pipeline](#-agent-pipeline)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Database Schema](#-database-schema)
- [API Endpoints](#-api-endpoints)
- [Getting Started](#-getting-started)
- [Usage Examples](#-usage-examples)
- [Roadmap](#-roadmap)
- [License](#-license)

---

## 🔍 Overview

**Vantage** is an **Agentic Customer Operations Platform** designed for B2B companies that manage complex client portfolios. Instead of digging through legacy CRM dashboards, support ticketing systems, or fragmented spreadsheets, account managers can simply ask:

> *"What's the churn risk for Radiant Financial?"*

> *"Which customers are complaining about the SSO login failing?"*

> *"Draft a check-in email to the top 3 at-risk accounts."*

Vantage orchestrates a team of specialized AI agents that **plan**, **retrieve**, **analyze**, **critique**, and **execute** — delivering structured, evidence-based intelligence with full traceability and human-in-the-loop safety.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🤖 **Multi-Agent Orchestration** | 7 specialized agents (Planner, Retriever, Semantic Retriever, Analyst, Action Planner, Critic, Report Generator) working together through a stateful LangGraph pipeline. |
| 🔎 **Hybrid Retrieval Strategy** | Combines precise structured database queries (exact SQL lookups) with dense semantic vector search (similarity-based ticket discovery via `pgvector`). |
| 🧩 **Fuzzy Entity Resolution** | Users can type approximate or misspelled company names — RapidFuzz autonomously resolves them to exact account IDs before querying the database. |
| 📊 **Quantitative Health Scoring** | Computes composite churn risk scores by aggregating signals from support ticket pressure, usage trends, and billing health. |
| ✅ **Self-Correcting Pipeline** | The Critic Agent acts as a quality gate, independently verifying outputs. If hallucinations or poor logic are detected, it triggers automatic re-planning (up to 2 retries). |
| 🛡️ **Action Safety Model** | Proposed actions (like drafting emails) require explicit human-in-the-loop (HITL) approval, ensuring enterprise safety standards. |
| 📡 **REST API + Streaming Chat** | FastAPI backend exposing traditional RESTful endpoints alongside LangServe streaming for real-time agent token generation. |
| ⚙️ **Robust Configuration** | Centralized environment and secret management using Pydantic Settings across the backend. |
| 📜 **Agent Tracing & Logging** | Built-in custom logging module (`logger/`) for monitoring LLM interactions, tool calls, and application state. |

---

## 📊 Performance & Evaluation

Vantage includes a custom **"short-circuit" evaluation framework** to rigorously test agentic routing and tool selection deterministically, completely isolating the agent's logic from database latency.

- 🧠 **Agentic Routing (Trajectory Accuracy): 86.7%**
  - The Llama 3.3 70B Orchestrator correctly classifies complex customer intents and routes them across 5 possible execution paths (lookup, metric, search, aggregate, action) with extremely high precision.
- 🛠️ **Autonomous Tool Selection: 73.3%**
  - The Gemini 3 Flash Retriever reliably navigates a complex ecosystem of 16 different API tools (including SQL aggregates, vector searches, and fuzzy matching) to gather required context zero-shot.
- ⚡ **Sub-second Vector Search:**
  - `pgvector` retrieves Top-K semantic matches from an embedded corpus of ~8,800 customer support tickets in milliseconds.

---

## 🏗️ System Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                        FRONTEND (React + Vite)                       │
│               Modern, responsive dashboard interface                 │
└───────────────────────────────┬──────────────────────────────────────┘
                                │
                                ▼
┌──────────────────────────────────────────────────────────────────────┐
│                     BACKEND (FastAPI)                                │
│         REST API endpoints  ·  Streaming agent endpoint              │
└───────────────────────────────┬──────────────────────────────────────┘
                                │
                                ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│                      AGENTIC LAYER (LangGraph StateGraph)                        │
│                                                                                  │
│   Orchestrator ──► Customer Data Retriever ------──┐                             │
│     ▲                    │      ▲                  │                             │
│     │                    ▼      │                  ▼                             │
│     │                  (Tools)  │         (Collect Tool Result)─────────┐        │
│     │                    │      │              │                        │        │
│     │                    └──────┘              ▼                        │        │
│     │                                   ┌──Analyst --──┐        (skip_to_report) │
│     │                                   │              │                │        │
│     ▲                                   │              ▼                │        │
│     │                                   ▼       Action Planner          │        │
│     │                                   │              │                │        │
│     │                                   │              ▼                │        │
│     │                                   └────────────►Critic            │        │
|     |                                                   │               │        │
│     │                                                   ▼               │        │
│     └──────(Needs More Info)─────────────────────────────────────┐      │        │
│                                       │                          │      │        │
│                                       ▼                          │      │        │
│                               (Ready for HITL)                   │      │        │
│                                       │                          │      │        │
│                                       │                          ▼      ▼        │
│                                       └─ ▶HITL Node─────────────▶ Final Report   │
│                                                                                  │
└──────────────────────────────────────────────────────────────────────────────────┘
                                │
                  ┌─────────────┴──────────────┐
                  ▼                            ▼
    ┌──────────────────────┐     ┌──────────────────────────┐
    │   PostgreSQL (SQL)   │     │   pgvector (Embeddings)  │
    │  Accounts, Contacts, │     │  Ticket embeddings via   │
    │  Tickets, Invoices…  │     │  Gemini Embedding Model  │
    └──────────────────────┘     └──────────────────────────┘
```

---

## 🤖 Agent Pipeline

The core of Vantage is a **LangGraph StateGraph** that orchestrates 7 specific agents in a directed, cyclic workflow:

![Agent Graph](graph.png)

| Agent | Role | LLM |
|---|---|---|
| **Planner** | Decomposes user query into an execution plan with strict routing dependencies | GPT-OSS 120B (Groq) |
| **Customer Data Retriever** | Autonomously selects from 16 API tools to retrieve structured SQL data | GPT-OSS 20B (Groq) |
| **Semantic Retriever** | Performs dense vector search over ticket embeddings for similarity-based retrieval | Direct pgvector query |
| **Analyst** | Synthesizes retrieved data into structured findings, risks, and health assessments | GPT-OSS 120B (Groq) |
| **Action Planner & HITL** | Proposes concrete actions and pauses graph execution for Human-In-The-Loop approval via `hitl.py` | Gemini 3.5 Flash Lite |
| **Critic** | Independently verifies factual accuracy, action validity, and user intent alignment | Gemini 3 Flash Preview |
| **Report Generator** | Produces the final polished, markdown-formatted user-facing response | GPT-OSS 20B (Groq) |

---

## 🛠️ Tech Stack

### AI / ML & Agentic Framework
- **[LangGraph](https://langchain-ai.github.io/langgraph/)**: Multi-agent orchestration with stateful, cyclic graph execution and persistent Checkpointer memory.
- **[LangChain](https://www.langchain.com/)**: LLM abstraction layer, tool binding, and structured output parsing.
- **[Groq — GPT-OSS Series](https://groq.com/)**: Ultra-fast inference via LPUs for reasoning-heavy agents (Planner, Analyst) and reporting/retrieval (Report Generator, Customer Data Retriever) using `gpt-oss-120b` and `gpt-oss-20b`.
- **[Google Gemini](https://ai.google.dev/)**: Cost-effective, high-accuracy tool calling and action planning using `gemini-3.5-flash-lite` and `gemini-3-flash-preview` for Action Planner and Critic agents.
- **Gemini Embeddings**: `gemini-embedding-2-preview` for generating 1536-dimensional vectors for semantic search.

### Backend & Database
- **[FastAPI](https://fastapi.tiangolo.com/)**: High-performance async REST API framework.
- **JWT Authentication**: Secure user management and authentication layer with hashed passwords (`pwdlib`).
- **[PostgreSQL](https://www.postgresql.org/)**: Primary relational database for B2B customer data spanning 14 tables.
- **[pgvector](https://github.com/pgvector/pgvector)**: Open-source vector similarity search extension enabling cosine distance searches directly within SQL.
- **[SQLAlchemy 2.0](https://www.sqlalchemy.org/)**: ORM mapping and connection pooling.
- **[RapidFuzz](https://github.com/rapidfuzz/RapidFuzz)**: High-speed fuzzy string matching for natural language entity resolution.

### Frontend
- **[React 19 & Vite](https://vitejs.dev/)**: Blazing fast modern frontend tooling and component architecture.
- **[React Router](https://reactrouter.com/)**: Client-side routing for seamless navigation.
- **[Lucide React](https://lucide.dev/)**: Beautiful, consistent icon set.
- **[React Markdown](https://github.com/remarkjs/react-markdown)**: For rendering agent reports and markdown responses securely.
- **[Oxlint](https://oxc-project.github.io/oxc/tools/oxlint.html)**: Ultra-fast JavaScript/TypeScript linter for the frontend ecosystem.

---

## 📁 Project Structure

```
Vantage/
├── agentic/                        # Multi-agent orchestration layer
│   ├── agents/                     # Individual agent implementations (Planner, HITL, etc.)
│   ├── utils/                      # Tool result collection & routing logic
│   ├── graph.py                    # LangGraph StateGraph definition
│   └── tools.py                    # 16+ LangChain tool definitions
├── backend/                        # API & business logic layer
│   ├── services/                   # Core business logic, routes, and database queries
│   └── user/                       # JWT Authentication and user management controllers
├── rag/                            # Retrieval-Augmented Generation pipeline
│   └── vector_store/               # Gemini EmbeddingManager and batch persistence
├── db_scripts/                     # Database setup & management
│   ├── tables.py                   # SQLAlchemy ORM models (14 tables)
│   └── data_insert.py              # Bulk data ingestion from JSON
├── configs/                        # Environment & Pydantic Settings management
├── logger/                         # Custom application and agent tracing logger
├── frontend/                       # React & Vite application
│   └── src/                        # Components, Context, Pages, and Assets
├── tests/                          # Automated evaluation pipeline & endpoints
├── data/                           # B2B customer dataset (~16MB)
├── test_graph.ipynb                # Sandbox environment for testing LangGraph execution
└── langgraph.json                  # LangGraph deployment configuration
```

---

## 🗄️ Database Schema

Vantage relies on a highly structured, relational foundation to ground the LLM's responses in reality:

| Table | Description |
|---|---|
| `accounts` | Core client company profiles (industry, plan, contract value, status) |
| `contacts` | People at each account (job title, email, decision-maker flag) |
| `tickets` | Support tickets with status, priority, and **pgvector embeddings** |
| `ticket_messages` | Individual messages within a ticket thread |
| `subscriptions` | Plan details, contract value, renewal dates |
| `invoices` & `billing_events` | Billing records, amounts, due dates, and payment history |
| `usage_events` | Product usage telemetry tracking per account |
| `emails` & `meetings` | CRM communication and historical meeting notes |
| `call_transcripts` | Raw transcripts from customer calls |
| `csm_notes` | Qualitative Customer Success Manager observations |

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.12+**
- **PostgreSQL** with [pgvector extension](https://github.com/pgvector/pgvector) installed
- **uv** package manager — [install guide](https://github.com/astral-sh/uv)
- API keys for **Groq** and **Google AI**

### Installation

```bash
# Clone the repository
git clone https://github.com/kaushalmehra23/https-github.com-kaushalmehra23-Agentic-B2B-Intelligence-Pipeline.git Vantage
cd Vantage

# Install dependencies with uv
uv sync

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys and database credentials
```

### Database Setup

```bash
# Create tables and ingest the 16MB dataset
uv run python -m db_scripts.tables
uv run python -m db_scripts.data_insert

# Generate and store ticket embeddings in pgvector
uv run python -m rag.save_emb_pipeline
```

### Run the Application

```bash
# Start the FastAPI backend
uv run uvicorn backend.main:app --reload

# In a separate terminal — start the React frontend
cd frontend
npm install
npm run dev
```

### Evaluate the Agents

```bash
# Run the custom short-circuit evaluation script against the Golden Dataset
uv run python -m tests.evaluate_pipeline
```

---

## 🗺️ Roadmap

- [x] **Evaluation Framework** — Automated quality benchmarks for agent trajectories and zero-shot tool calling accuracy.
- [x] **Conversation Memory** — Persistent LangGraph checkpointer memory and database integration for thread-level context.
- [x] **Production Frontend** — Migrated from Streamlit to a production-grade React/Vite application.
- [x] **Authentication & RBAC** — JWT-based user authentication and management.
- [x] **Human-in-the-Loop Execution** — Actually execute proposed actions (update ticket status, send emails via SendGrid) with explicit human approval via the UI.
- [ ] **Expanded Data Ingestion** — Richer datasets covering granular usage events and telemetry for deeper predictive insights.
- [ ] **Observability** — LangSmith integration for granular agent tracing, latency monitoring, and token cost tracking.
- [ ] **Deployment** — Dockerized deployment with LangGraph Cloud support.

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

**Built by [Kaushal Mehra](https://github.com/kaushalmehra23)** · If you find this project interesting or helpful, consider giving it a ⭐!
