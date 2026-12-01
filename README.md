
<div align="center">

<img src="figures/logo2.jpeg" width="200">

### ContextHub: Unified Context Management <br> for Multi-Agent Collaboration

A context-governance engine built on a **filesystem paradigm** with **LLM-native commands**.
Agents navigate memories, skills, documents, and data-lake metadata through filesystem-style
navigation and search over `ctx://` URIs — with version control, visibility boundaries,
change propagation, and cross-agent sharing.

Built on FastAPI + PostgreSQL. Single database. No external vector store. No message queue.

English | [中文](README_zh.md)
</div>

---

## Why ContextHub? 🔎

When multiple AI agents collaborate on the same business entities, their contexts are siloed, unversioned, and disconnected:

> * **41–87% of multi-agent LLM systems fail** in production, with failures clustering into system design issues, inter-agent misalignment, and task verification — structural problems, not individual model deficiencies ([Cemri et al., NeurIPS 2025](https://arxiv.org/abs/2503.13657)).

These are structural deficits in system architecture — they cannot be fixed by improving individual model capabilities. ContextHub addresses this by unifying four types of context under one governance layer.

## What Does ContextHub Manage? 📦

| Context Type | What It Is | Example |
|---|---|---|
| **Memory** | Facts, patterns, and decisions an agent learns during conversations | A SQL query pattern that worked for monthly sales reports |
| **Skill** | Reusable capabilities that agents publish, version, and subscribe to | A "SQL Generator" skill — subscribers get notified on breaking changes |
| **Resource** | Documents that agents read, understand, and retrieve | API docs, runbooks, or policy documents referenced during tasks |
| **Data-Lake Metadata** | Structured metadata for lakehouse tables — schemas, columns, lineage | Table `orders(user_id, amount, created_at)` and its upstream/downstream dependencies |

All four are managed under a unified `ctx://` URI namespace with the same versioning, visibility, and propagation semantics.

> ContextHub is also the runtime substrate for an ongoing research line on cost-bounded change propagation — see [Research](#research-) below.

## Core Capabilities ✨

| Capability | What It Solves |
|---|---|
| **Filesystem Paradigm** | All context types managed as files under `ctx://` URIs — one model for memories, skills, documents, and table metadata |
| **LLM-native Commands** | Agents navigate and search context through `contexthub_ls`, `contexthub_read`, `contexthub_search`, and `contexthub_stat` |
| **Multi-Agent Collaboration** | Team hierarchy with visibility inheritance (child reads parent, parent doesn't see child); memory promotion `private → team → org` with `derived_from` lineage |
| **Version Management** | Pin agents to stable versions; `is_breaking` flag prevents silent breakage; immutable published versions |
| **Change Propagation** | Upstream changes auto-notify all downstream dependents — no polling, no "latest version wins". An opt-in cost-controlled path lands in core: a confidence cascade discovers `derived_from` edges cheapest-tier-first at write time, and staleness cascades along those edges multi-hop. Tuning the staleness check itself to spend only as much as each edge warrants is the active research frontier (see [Research](#research-)) |
| **L0/L1/L2 Layered Retrieval** | Vector search → BM25 rerank → on-demand full content; **60–80% token reduction** vs. flat retrieval |
| **Tenant Isolation** | Row-Level Security on all tables; request-scoped tenant binding |
| **PostgreSQL-centric Single DB** | ACID + RLS + LISTEN/NOTIFY + pgvector in one database; no dual-write, no message queue |

## Architecture 🏛️

```
         Agents (via OpenClaw / Deep Agents / SDK)
              │
              ▼
    ContextHub Server (FastAPI)
    ├── ContextStore       — ctx:// URI routing
    ├── MemoryService      — promote, lineage, team sharing
    ├── SkillService       — publish, subscribe, version resolution
    ├── RetrievalService   — pgvector + BM25 rerank
    ├── PropagationEngine  — outbox, retry, dependency dispatch
    └── ACLService         — visibility / write permissions
              │
              ▼
    PostgreSQL + pgvector  (single DB: metadata + content + vectors + events)
```

**Single database. No external vector store. No message queue.** This eliminates dual-write consistency problems and minimizes infrastructure complexity for on-premise deployment.

---

Opt-in knowledge ingestion and maintenance through HTTP/Python SDK: [S7 user guide](docs/knowledge-maintenance.md) (awaiting independent review; synthetic validation only).

## Quick Start 🚀

### Prerequisites

- **Python 3.12+**
- **PostgreSQL 16** with **pgvector** extension

### Step 1: Install PostgreSQL + pgvector

<details>
<summary><strong>macOS (Homebrew)</strong></summary>

```bash
brew install postgresql@16
brew install pgvector
brew services start postgresql@16
```

</details>

<details>
<summary><strong>Linux (Ubuntu / Debian)</strong></summary>

```bash
# Add PostgreSQL APT repository
sudo apt install -y curl ca-certificates
sudo install -d /usr/share/postgresql-common/pgdg
sudo curl -o /usr/share/postgresql-common/pgdg/apt.postgresql.org.asc \
  --fail https://www.postgresql.org/media/keys/ACCC4CF8.asc
echo "deb [signed-by=/usr/share/postgresql-common/pgdg/apt.postgresql.org.asc] \
  https://apt.postgresql.org/pub/repos/apt $(lsb_release -cs)-pgdg main" \
  | sudo tee /etc/apt/sources.list.d/pgdg.list

sudo apt update
sudo apt install -y postgresql-16 postgresql-16-pgvector
sudo systemctl start postgresql
```

</details>

Verify PostgreSQL is running:

```bash
pg_isready
# Expected: "accepting connections"
```

### Step 2: Create Database

```bash
# macOS (Homebrew): psql postgres
# Linux: sudo -u postgres psql
psql postgres
```

Inside the `psql` shell:

```sql
CREATE USER contexthub WITH PASSWORD 'contexthub' SUPERUSER;
CREATE DATABASE contexthub OWNER contexthub;
\c contexthub
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
\q
```

> The SQL above gives the `contexthub` account PostgreSQL administrator privileges. PostgreSQL therefore does not restrict which tenants' rows that account can read, so this setup cannot verify database-level tenant isolation. For a demo using an ordinary application account, see the [Deep Agents tutorial](docs/setup/deepagents-integration-guide.md), which also explains the current background-worker limitation.

### Step 3: Install & Start ContextHub

```bash
git clone https://github.com/The-AI-Framework-and-Data-Tech-Lab-HK/ContextHub.git
cd ContextHub

python3 -m venv .venv
source .venv/bin/activate

pip install -e ".[dev]"
pip install greenlet
pip install -e sdk/
```

Configure `.env` (copy from the example, then fill in your API key and adjust model settings if needed):

```bash
cp .env.example .env
```

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `API_KEY` | Yes | `changeme` | Server auth — all SDK/HTTP requests must send this as `X-API-Key` header |
| `OPENAI_API_KEY` | For LLM-backed features | *(empty)* | Enables vector embeddings for `search` and the chat-based tree builder / tree selector used by long-document ingestion and retrieval; without it, vector search is disabled and long-document ingestion returns `503` |
| `OPENAI_BASE_URL` | No | `https://api.openai.com/v1` | Shared base URL for both chat and embedding requests; can point to an OpenAI-compatible endpoint |
| `CHAT_MODEL` | No | `gpt-4o-mini` | Chat model used by long-document tree construction and tree-based section selection |
| `CHAT_ENABLE_THINKING` | No | *(unset)* | Optional provider parameter for server chat calls; use `false` for supported DashScope models with short output budgets, and leave unset for other endpoints |
| `EMBEDDING_MODEL` | No | `text-embedding-3-small` | Embedding model used for L0/query embeddings during retrieval |
| `EMBEDDING_DIMENSIONS` | No | `1536` | Target stored vector dimension; exact matches are accepted, shorter compatible embeddings are zero-padded, and larger embeddings are rejected |

By default, ContextHub uses the official OpenAI endpoint with `gpt-4o-mini` for chat and `text-embedding-3-small` for embeddings. To switch to another OpenAI-compatible deployment, change `OPENAI_BASE_URL`, `CHAT_MODEL`, and `EMBEDDING_MODEL` together. If your provider returns a shorter embedding than the configured `EMBEDDING_DIMENSIONS`, ContextHub pads it with trailing zeros before storage and retrieval so it can still fit the configured pgvector column.

```bash
# Run database migrations
alembic upgrade head

# Start the server
uvicorn contexthub.main:app --port 8000
```

Verify:

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

API docs available at http://localhost:8000/docs.

### Step 4: Try the Python SDK

```python
import asyncio
from contexthub_sdk import ContextHubClient

async def main():
    async with ContextHubClient(
        url="http://localhost:8000",
        api_key="changeme",
        account_id="acme",
        agent_id="query-agent",
    ) as client:
        # Store a private memory
        memory = await client.memory.add(
            content="SELECT date_trunc('month', created_at), SUM(amount) FROM orders GROUP BY 1",
            tags=["sql", "sales"],
        )

        # Promote to team-shared knowledge
        promoted = await client.memory.promote(uri=memory.uri, target_team="engineering")

        # Semantic search across all visible contexts
        results = await client.search("monthly sales summary", top_k=5)

asyncio.run(main())
```

ContextHub connects to [OpenClaw](https://github.com/openclaw/openclaw) as a context engine and to [Deep Agents](https://www.langchain.com/deep-agents) through native Python tools. See the integration sections below for each setup.

For the full E2E demo and integration tests, see [Local Setup & E2E Verification Guide](docs/setup/local-setup&end2end-verification-guide.md).

---

## Integration with OpenClaw 🦞

ContextHub gives [OpenClaw](https://github.com/openclaw/openclaw) persistent memories, team sharing, and versioned skills through a **context-engine plugin**. The plugin replaces OpenClaw's built-in context engine and connects to the ContextHub server through a Python sidecar.

**Install the plugin:**

```bash
pnpm openclaw plugins install -l /path/to/ContextHub/bridge
```

**How it works:** once the plugin, sidecar, and server are configured, OpenClaw invokes the lifecycle hooks automatically. The agent can also call ContextHub tools explicitly.

| Event | ContextHub Action |
|-------|-------------------|
| Agent receives a prompt | `assemble()` searches visible contexts and adds relevant results to the prompt |
| Agent completes a response | `afterTurn()` selects candidate facts from the response and stores them as private memories |

**8 available tools:**

| Capability | Tools |
|---|---|
| Find and read context | `contexthub_ls`, `contexthub_read`, `contexthub_search`, `contexthub_stat` |
| Save and share memories | `contexthub_store`, `contexthub_promote` |
| Publish skill versions | `contexthub_skill_publish` |
| Report retrieval usefulness | `contexthub_feedback` |

For example, one agent can save a SQL pattern privately and promote it to the `engineering` team. Another team member can then retrieve it through automatic recall or an explicit search. ContextHub applies the configured visibility and version rules to both paths. Recall and fact-capture accuracy still need separate evaluation.

For full setup instructions, see the [OpenClaw Integration Guide](docs/setup/openclaw-integration-guide.md).

When upgrading from the old tool names, rebuild the bridge and restart OpenClaw and the sidecar. Update custom prompts and tool allowlists to use `contexthub_ls`, `contexthub_read`, `contexthub_search`, and `contexthub_stat`; the old names are no longer accepted.

---

## Integration with Deep Agents

ContextHub gives [Deep Agents](https://www.langchain.com/deep-agents) persistent memories, team sharing, versioned skills, and document retrieval through **native async tools**. The adapter connects directly to the ContextHub server through the Python SDK; Deep Agents continues to manage conversations and its own filesystem.

**Install the adapter** from the repository root, then install the LangChain provider package for your model:

```bash
python -m pip install -e ./sdk -e ./plugins/deepagents
```

**How it works:** the agent chooses when to search, read, or save through tool calls. Add the tools to your agent and use `ainvoke` or `astream`. This integration does not add automatic pre-turn recall or post-turn capture.

With your model and an open `ContextHubClient` already configured:

```python
from contexthub_deepagents import CONTEXTHUB_INSTRUCTIONS, create_contexthub_tools
from deepagents import create_deep_agent

async def answer(question, model, client):
    agent = create_deep_agent(
        model=model,
        tools=create_contexthub_tools(client),
        system_prompt=CONTEXTHUB_INSTRUCTIONS,
    )
    return await agent.ainvoke({"messages": [{"role": "user", "content": question}]})
```

**10 available tools:**

| Capability | Tools |
|---|---|
| Find and read context | `contexthub_ls`, `contexthub_read`, `contexthub_search`, `contexthub_stat` |
| Read document sections | `contexthub_sections`, `contexthub_read_section` |
| Save and share memories | `contexthub_store`, `contexthub_promote` |
| Publish skill versions | `contexthub_skill_publish` |
| Report retrieval usefulness | `contexthub_feedback` |

For example, one agent can save a SQL pattern privately and promote it to the `engineering` team. Another team member can then call `contexthub_search` and `contexthub_read` to use it. Each SDK client binds the account and agent identity; ContextHub applies the configured visibility and version rules.

For full setup instructions, follow the [Deep Agents + ContextHub tutorial](docs/setup/deepagents-integration-guide.md). It covers model configuration, saving and sharing memories, and reading document sections. See the [adapter reference](plugins/deepagents/README.md) for tool details, client lifetime, and tests.

---

## Roadmap 🗺️

- [x] **Phase 1 — Core Engine** ✅
  - The foundation: unified `ctx://` address scheme for all context types, core services for memory storage & sharing, skill versioning & subscription, semantic search, and automatic change propagation. 
  - Team-hierarchy visibility with PostgreSQL row-level tenant isolation. 
  - Python SDK, OpenClaw context-engine plugin, and Deep Agents tools.
  - 17 integration tests covering propagation correctness, multi-agent collaboration, and access isolation.
- [x] **Phase 2 — Fine-Grained Access Control & Audit** ✅
  - Explicit permission rules beyond default team visibility: 
    - administrators can block access to specific resources (deny always overrides allow)
    - auto-mask sensitive fields (e.g., salary → `[MASKED]`)
    - allow specific agents to access another team's context
  - Audit logging (critical operations guaranteed durable) with Admin API for querying access records by resource, agent, or time range. 
  - 11 additional integration tests.
- [x] **Phase 3 — Feedback & Lifecycle** ✅
  - Quality feedback loop — tracking whether agents actually use, ignore, or get corrected on retrieved context. 
  - Automatic content lifecycle (unused context gradually deprioritized: active → stale → archived). 
  - Tree-navigation retrieval for long documents (100+ page financial reports, technical manuals).
- [ ] **Phase 4 — Quantitative Benchmarking**
  - Mapping external benchmarks onto ContextHub's context model to measure governance behavior, rather than treating ContextHub as another retrieval baseline.
    - Derived-memory staleness under cascading updates, with cost accounting aligned to the benchmark's own protocol (via [`integrations/memebench`](integrations/memebench/)).
    - Additional harnesses for cross-agent privacy and enterprise-collaboration tasks live under [`integrations/`](integrations/); see [Research](#research-).
- [ ] **Cost-Aware Propagation** (research track, cuts across phases)
  - Build side (landed, opt-in): a confidence cascade discovers `derived_from` edges cheapest-tier-first at write time, and staleness cascades along those edges multi-hop.
  - Propagation side (in progress): route the staleness check itself through the same cheap-first / escalate-when-uncertain cascade inside the propagation engine, so each edge spends only as much compute as it warrants — with a bound on what gets missed. See [Research](#research-).
- [ ] **Phase 5 — Production Hardening**
  - Multi-instance deployment: propagation engine runs concurrently across nodes (PostgreSQL `SKIP LOCKED`)
  - MCP Server for broader agent framework integration
  - Connectors for enterprise data catalogs (e.g., Hive Metastore), replacing the current mock connector.

## Research 🔬

Beyond the engine, ContextHub is the runtime substrate for an ongoing research line on **keeping derived knowledge fresh at controlled cost.** When an upstream fact changes, some downstream artifacts — derived from it, but not literally containing it — silently go stale. Deciding which ones is the hard part: a cheap check (a rule, an embedding) is fast but misses; a strong LLM catches them but is expensive. The research question is how to spend only as much compute as each dependency edge actually warrants, while keeping a bound on what gets missed. Unlike incremental view maintenance, which assumes change detection is exact and free, this treats the detector as a first-class cost.

The cheap-first, escalate-only-when-needed policy lives in core as a confidence cascade ([`cascade_router`](src/contexthub/services/cascade_router.py)) that discovers `derived_from` edges at write time ([`dependency_discovery_service`](src/contexthub/services/dependency_discovery_service.py), wired opt-in through [`memory_service`](src/contexthub/services/memory_service.py)); the [`integrations/memebench`](integrations/memebench/) harness maps a cascade-style derived-memory benchmark onto this model to measure it. It builds the dependency graph over extracted memories, propagates an upstream change down the derived chain, and reports both staleness accuracy and per-episode cost aligned to the benchmark's own protocol — so the cascade can be compared against always paying for the strong model. ContextHub here is the evaluation substrate, not a competitor system in a leaderboard.

> The harness maps external work onto ContextHub for measurement; it does not vendor upstream datasets. Fetch those separately per each harness's notes.

## Documentation 📄

| Document | Description |
|----------|-------------|
| [Run MEME-32k from a fresh clone](experiments/meme32k/README.md) | Pinned baselines, Jev + DeepSeek configuration, setup, batch execution and recovery |
| [Run MemDerive with ContextHub](integrations/memderive/README.md) | Shared memory core, session ingestion, event citations, and official Q1/Q2/Q3 evaluation |
| [MEME-32k 100-case experiment index](docs/memory-research/MEME-32K-EXPERIMENTS.md) | Dates, changes, results, and reports for complete MEME-32k 100-case experiments |
| [OpenClaw Integration Guide](docs/setup/openclaw-integration-guide.md) | Full 5-terminal setup for ContextHub + OpenClaw |
| [Deep Agents + ContextHub Tutorial](docs/setup/deepagents-integration-guide.md) | Demo setup, model configuration, memory sharing, and document section reads |
| [Deep Agents Adapter Reference](plugins/deepagents/README.md) | Native async tools, team identities, and tests |
| [Document Retrieval Design](docs/design%20and%20development/document-retrieval.md) | Two retrieval routes, inner/outer fusion, current decisions, evidence, and open questions |
| [Document Section Generation](docs/setup/document-section-generation.md) | Model configuration, source boundaries, fallback behavior, and manual verification |
| [Local Setup & E2E Verification](docs/setup/local-setup&end2end-verification-guide.md) | Dev environment, migrations, E2E demo |
| [MVP Verification Plan](docs/mvp%20verification/mvp-verification-plan.md) | Three-layer verification: tests → API demo → runtime contract |
| [Developer Guide](docs/design%20and%20development/development-guide.md) | API overview, SDK reference, tech stack, project structure |

## References 📚

- [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657) — Cemri et al., NeurIPS 2025: MAST taxonomy of 14 failure modes across 7 MAS frameworks
- [Multi-Agent Memory Systems for Production](https://mem0.ai/blog/multi-agent-memory-systems) — Mem0, 2026
- [Governed Memory](https://arxiv.org/abs/2603.17787) — Taheri, 2026
- [Collaborative Memory](https://arxiv.org/abs/2505.18279) — Multi-user memory sharing with dynamic ACL
- [OpenViking](https://github.com/volcengine/OpenViking) — Core design inspiration (personal-edition context management)
- [Model Context Protocol](https://www.anthropic.com/news/model-context-protocol) — Anthropic, 2024

## License ⚖️

[Apache License 2.0](LICENSE)

## Managed memory

Applications can use `client.memory.ingest()` and `client.memory.context()` through the existing server. Extraction, rule binding, invalidation, repair and context selection share `contexthub.memory` with the current MEME adapter. See [setup and migration notes](docs/memory-core.txt) and the [SDK example](examples/memory_application.py). The previous public knowledge API has been replaced; manual memory add/list/promote remains separate.
