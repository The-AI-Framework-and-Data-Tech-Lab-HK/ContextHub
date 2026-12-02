
<div align="center">

<img src="figures/logo2.jpeg" width="200">

### ContextHub: 面向多 Agent 协作的 <br> 统一上下文管理

基于**文件系统范式**和 **LLM 原生命令**的上下文治理引擎。 Agent 通过列目录、读取、检索和查看元信息等操作，经由 `ctx://` URI 导航和管理记忆、技能、文档和数据湖元数据—— 具备版本控制、可见性边界、变更传播和跨 Agent 共享能力。

基于 FastAPI + PostgreSQL 构建。单数据库。无外部向量库。无消息队列。

[English](README.md) | 中文
</div>

---

## 为什么需要 ContextHub？ 🔎

当多个 AI Agent 协作处理相同的业务实体时，它们的上下文是孤立的、无版本的、互不连通的：

> * **41–87% 的多 Agent LLM 系统在生产中失败**——失败根因聚类为系统设计问题、Agent 间不一致和任务验证缺陷，属于系统架构层面的结构性缺陷，而非单个模型能力不足（[Cemri et al., NeurIPS 2025](https://arxiv.org/abs/2503.13657)）。

这是系统架构层面的结构性缺陷——无法通过提升单个模型的能力来解决。ContextHub 将四类上下文统一在一个治理层下来解决这一问题。

## ContextHub 管理什么？ 📦

| 上下文类型 | 含义 | 示例 |
|---|---|---|
| **Memory（记忆）** | Agent 在对话中学到的事实、模式和决策 | 一个在月度销售报表中验证有效的 SQL 查询模式 |
| **Skill（技能）** | Agent 发布、版本化并订阅的可复用能力 | "SQL 生成器"技能——订阅者在 breaking change 时收到通知 |
| **Resource（资源）** | Agent 阅读、理解和检索的文档 | Agent 在任务中引用的 API 文档、运维手册或规范文件 |
| **Data-Lake Metadata（数据湖元数据）** | 数据湖表的结构化元数据——表结构、字段、血缘关系 | 表 `orders(user_id, amount, created_at)` 及其上下游依赖关系 |

四者统一在 `ctx://` URI 命名空间下，共享相同的版本控制、可见性和变更传播语义。

> ContextHub 同时是一条「代价受限的变更传播」研究主线的运行时载体，详见下文 [研究](#研究-)。

## 核心能力 ✨

| 能力 | 解决什么问题 |
|---|---|
| **文件系统范式** | 所有上下文类型统一为 `ctx://` URI 下的文件——记忆、技能、文档、表元数据共用一套模型 |
| **LLM 原生命令** | Agent 通过 `contexthub_ls`、`contexthub_read`、`contexthub_search` 和 `contexthub_stat` 浏览和检索上下文 |
| **多 Agent 协作** | 团队层级可见性继承（子读父、父不见子）；记忆晋升 `私有 → 团队 → 组织`，`derived_from` 血缘追踪 |
| **版本管理** | 将 Agent 锁定在稳定版本；`is_breaking` 标记防止静默破坏；已发布版本不可变 |
| **变更传播** | 上游变更自动通知所有下游依赖方——无需轮询，不是"最新版覆盖一切"。我们正在研究**代价可控**的变更传播问题（见 [研究](#研究-)）：写入时用置信度级联"先便宜档后升级"地发现 `derived_from` 依赖边，失效再沿这些边多跳级联。成本/代价可控的思路在于进一步调优"是否过时"的判断、让它在每条边上只花该花的算力。 |
| **L0/L1/L2 分层检索** | 向量检索 → BM25 精排 → 按需加载完整内容；相比平坦检索**节省 60–80% token** |
| **租户隔离** | 所有表启用行级安全（RLS）；请求级租户绑定 |
| **PostgreSQL 单库架构** | ACID + RLS + LISTEN/NOTIFY + pgvector 集于一库；无双写、无消息队列 |

## 架构 🏛️

```
         Agents（通过 OpenClaw / Deep Agents / SDK 接入）
              │
              ▼
    ContextHub Server (FastAPI)
    ├── ContextStore       — ctx:// URI 路由
    ├── MemoryService      — 记忆晋升、血缘、团队共享
    ├── SkillService       — 发布、订阅、版本解析
    ├── RetrievalService   — pgvector + BM25 精排
    ├── PropagationEngine  — outbox、重试、依赖分发
    └── ACLService         — 可见性 / 写权限
              │
              ▼
    PostgreSQL + pgvector（单库：元数据 + 内容 + 向量 + 事件）
```

**单数据库。无外部向量库。无消息队列。** 消除双写一致性问题，最小化私有化部署的基础设施复杂度。

---

## 自动记忆与上下文

应用可以通过现有服务的 `client.memory.ingest()` 写入对话，再用 `client.memory.context()` 获取可用上下文。抽取、条件绑定、失效修复和上下文筛选与当前 MEME 实验共用 `contexthub.memory`。部署配置、数据库迁移和使用边界见 [接入说明](docs/memory-core.txt)，代码示例见 [memory_application.py](examples/memory_application.py)。手动添加、列出和分享记忆仍使用独立接口。

## 快速开始 🚀

### 前置条件

- **Python 3.12+**
- **PostgreSQL 16** + **pgvector** 扩展

### 第 1 步：安装 PostgreSQL + pgvector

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
# 添加 PostgreSQL APT 源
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

验证 PostgreSQL 已启动：

```bash
pg_isready
# 预期输出: "accepting connections"
```

### 第 2 步：创建数据库

```bash
# macOS (Homebrew): psql postgres
# Linux: sudo -u postgres psql
psql postgres
```

在 `psql` 中执行：

```sql
CREATE USER contexthub WITH PASSWORD 'contexthub' SUPERUSER;
CREATE DATABASE contexthub OWNER contexthub;
\c contexthub
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
\q
```

> 上面的 SQL 给了 `contexthub` 账号数据库管理员权限。用这个账号连接时，PostgreSQL 不会按租户限制它能读取的数据，因此这套配置不能用来验证数据库层的租户隔离。若要使用普通账号验证隔离效果，请参考 [Deep Agents 教程](docs/setup/deepagents-integration-guide.md)，其中也说明了当前后台任务的限制。

### 第 3 步：安装并启动 ContextHub

```bash
git clone https://github.com/The-AI-Framework-and-Data-Tech-Lab-HK/ContextHub.git
cd ContextHub

python3 -m venv .venv
source .venv/bin/activate

pip install -e ".[dev]"
pip install greenlet
pip install -e sdk/
```

配置 `.env`（从示例文件复制后，填入你的 API Key；如有需要再调整模型配置）：

```bash
cp .env.example .env
```

| 变量 | 是否必填 | 默认值 | 用途 |
|---|---|---|---|
| `API_KEY` | 是 | `changeme` | 服务端认证——所有 SDK/HTTP 请求需在 `X-API-Key` header 中携带此值 |
| `OPENAI_API_KEY` | 使用 LLM 相关功能时必填 | *（空）* | 启用 `search` 所需的向量 embedding，以及长文档入库 / 检索时用到的文档树构建与 tree 选段；不填则向量搜索不可用，长文档入库会返回 `503` |
| `OPENAI_BASE_URL` | 否 | `https://api.openai.com/v1` | chat 和 embedding 共用的 base URL；也可以指向兼容 OpenAI API 的端点 |
| `CHAT_MODEL` | 否 | `gpt-4o-mini` | 长文档文档树构建与 tree-based section selection 使用的 chat model |
| `CHAT_ENABLE_THINKING` | 否 | *不设置* | 服务端模型调用的可选参数；支持该参数的 DashScope 模型可设为 `false`，避免思考耗尽短输出预算，其他端点保持不设置 |
| `EMBEDDING_MODEL` | 否 | `text-embedding-3-small` | 检索阶段为 L0/query 生成 embedding 的模型 |
| `EMBEDDING_DIMENSIONS` | 否 | `1536` | 向量在库中的目标存储维度；与该维度一致时直接写入，更短的兼容 embedding 会自动补零，更长的 embedding 会被拒绝 |

默认情况下，ContextHub 使用官方 OpenAI 端点，chat model 为 `gpt-4o-mini`，embedding model 为 `text-embedding-3-small`。如果你想切换到其他兼容 OpenAI API 的部署，只需一起调整 `OPENAI_BASE_URL`、`CHAT_MODEL` 和 `EMBEDDING_MODEL`。如果新 provider 返回的 embedding 比配置的 `EMBEDDING_DIMENSIONS` 更短，ContextHub 会在写库和检索前自动在尾部补零，使其仍能适配当前 pgvector 列。

```bash
# 执行数据库迁移
alembic upgrade head

# 启动服务
uvicorn contexthub.main:app --port 8000
```

验证：

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

API 文档：http://localhost:8000/docs

### 第 4 步：使用 Python SDK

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
        # 存储私有记忆
        memory = await client.memory.add(
            content="SELECT date_trunc('month', created_at), SUM(amount) FROM orders GROUP BY 1",
            tags=["sql", "sales"],
        )

        # 晋升为团队共享知识
        promoted = await client.memory.promote(uri=memory.uri, target_team="engineering")

        # 语义检索所有可见上下文
        results = await client.search("monthly sales summary", top_k=5)

asyncio.run(main())
```

ContextHub 可以作为 [OpenClaw](https://github.com/openclaw/openclaw) 的上下文引擎，也可以通过原生 Python 工具接入 [Deep Agents](https://www.langchain.com/deep-agents)。两种接入方式的配置见下方集成章节。

完整的端到端 demo 和集成测试，请参阅[本地部署与端到端验证指南](docs/setup/local-setup&end2end-verification-guide-zh.md)。

---

## 与 OpenClaw 集成 🦞

ContextHub 通过**上下文引擎插件**，为 [OpenClaw](https://github.com/openclaw/openclaw) 提供跨会话记忆、团队共享和技能版本管理。插件替换 OpenClaw 的内置上下文引擎，通过一个 Python 辅助服务（sidecar）连接 ContextHub 服务端。

**安装插件：**

```bash
pnpm openclaw plugins install -l /path/to/ContextHub/bridge
```

**工作方式：** 配置好插件、sidecar 和服务端后，OpenClaw 会在每轮对话前后自动调用相应功能。Agent 也可以主动调用 ContextHub 工具。

| 事件 | ContextHub 行为 |
|------|----------------|
| Agent 收到用户提问 | `assemble()` 检索有权限查看的上下文，将相关结果加入提示词 |
| Agent 完成回复 | `afterTurn()` 从回复中筛选候选事实，存为私有记忆 |

**可用的 8 个工具：**

| 能力 | 工具 |
|---|---|
| 查找和读取上下文 | `contexthub_ls`、`contexthub_read`、`contexthub_search`、`contexthub_stat` |
| 保存和共享记忆 | `contexthub_store`、`contexthub_promote` |
| 发布技能版本 | `contexthub_skill_publish` |
| 反馈检索结果是否有用 | `contexthub_feedback` |

例如，一个 Agent 可以把 SQL 查询方法存为私有记忆，再共享给 `engineering` 团队。另一位团队成员随后可以通过自动召回或主动检索获取这条记忆。两种访问方式都由 ContextHub 检查可见范围和版本规则。自动召回和事实提取是否准确，仍需要独立评估。

完整搭建流程请参考 [OpenClaw 集成指南](docs/setup/openclaw-integration-guide-zh.md)。

从旧工具名升级时，请重新构建 bridge，并重启 OpenClaw 和 sidecar。自定义提示词和工具白名单中的名称也要改为 `contexthub_ls`、`contexthub_read`、`contexthub_search` 和 `contexthub_stat`；旧名称不再支持。

---

## 与 Deep Agents 集成

ContextHub 通过**原生异步工具**，为 [Deep Agents](https://www.langchain.com/deep-agents) 提供跨会话记忆、团队共享、技能版本管理和文档检索。适配器通过 Python SDK 直接连接 ContextHub 服务端；Deep Agents 继续负责管理对话和自身文件系统。

**安装适配器：** 在仓库根目录执行，再按所选模型安装对应的 LangChain 模型接入包。

```bash
python -m pip install -e ./sdk -e ./plugins/deepagents
```

**工作方式：** Agent 根据任务决定何时检索、读取或保存，通过工具调用访问 ContextHub。把工具加入 Agent 后，使用 `ainvoke` 或 `astream` 运行。这版适配不包含回合前自动召回和回合后自动保存。

配置好模型并打开 `ContextHubClient` 后，可以这样接入：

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

**可用的 10 个工具：**

| 能力 | 工具 |
|---|---|
| 查找和读取上下文 | `contexthub_ls`、`contexthub_read`、`contexthub_search`、`contexthub_stat` |
| 读取文档章节 | `contexthub_sections`、`contexthub_read_section` |
| 保存和共享记忆 | `contexthub_store`、`contexthub_promote` |
| 发布技能版本 | `contexthub_skill_publish` |
| 反馈检索结果是否有用 | `contexthub_feedback` |

例如，一个 Agent 可以把 SQL 查询方法存为私有记忆，再共享给 `engineering` 团队。另一位团队成员随后调用 `contexthub_search` 和 `contexthub_read` 获取并使用它。每个 SDK 客户端绑定账号和 Agent 身份，由 ContextHub 检查可见范围和版本规则。

完整搭建流程请参考 [Deep Agents + ContextHub 教程](docs/setup/deepagents-integration-guide.md)，其中包括模型配置、记忆保存与共享、文档章节读取。工具参数、客户端的打开与关闭以及测试方法见[适配器参考](plugins/deepagents/README.md)。

---

## 路线图 🗺️

- [x] **Phase 1 — 核心功能** ✅
  - 基础框架：使用统一的 `ctx://` 地址体系覆盖所有上下文类型，包括记忆存储与共享、技能版本管理与订阅、语义检索、自动变更传播等核心服务。
  - 基于 PostgreSQL 行级安全的团队层级可见性与租户隔离。
  - Python SDK、OpenClaw 上下文引擎插件和 Deep Agents 工具。
  - 17 项集成测试覆盖传播正确性、多 Agent 协作和访问隔离。
- [x] **Phase 2 — 细粒度访问控制与审计** ✅
  - 在默认团队可见性之上增加显式权限规则：
    - 管理员可禁止特定资源的访问（禁止规则始终优先于允许规则）；
    - 对敏感字段自动脱敏（如薪资 → `[MASKED]`）；
    - 授权特定 Agent 访问其他团队的上下文。
  - 操作审计日志（关键操作事务级保证不丢失）与管理 API，支持按资源、Agent、时间段查询访问记录。
  - 11 项新增集成测试。
- [x] **Phase 3 — 反馈与生命周期** ✅
  - 质量反馈闭环：追踪 Agent 是否实际使用了检索到的上下文、忽略了它、还是被用户纠正。
  - 自动内容生命周期管理（长期未使用的上下文逐步降权：活跃 → 过时 → 归档）。
  - 面向长文档（百页以上财报、技术手册）的树导航检索策略。
- [ ] **Phase 4 — 量化 Benchmark**
  - 将外部基准映射到 ContextHub 的上下文模型上以度量其治理行为，而非把 ContextHub 当作又一个检索基线来刷分。
    - 级联更新下的派生记忆过时判定，成本核算对齐该基准自身的协议（见 [`integrations/memebench`](integrations/memebench/)）。
    - 面向跨 Agent 隐私与企业协作任务的其它 harness 位于 [`integrations/`](integrations/)，详见 [研究](#研究-)。
- [ ] **代价可控的变更传播**（研究线，横跨各阶段）
  - 自动记忆：`contexthub.memory` 维护事实与规则之间的依赖，传播失效并修复结论；早期置信度级联组件保留为独立研究工具。
  - 传播侧（进行中）：把"是否过时"的判断本身也接入传播引擎内的同一套"便宜档先行 / 不确定再升级"级联，让每条边只花该花的算力——并对"会漏掉多少"给出可控上界。见 [研究](#研究-)。
- [ ] **Phase 5 — 生产加固**
  - 多实例部署：变更传播引擎可多节点并发处理事件（基于 PostgreSQL `SKIP LOCKED`）；
  - MCP Server 以接入更广泛的 Agent 框架；
  - 对接企业数据目录（如 Hive Metastore），替换当前的模拟连接器。

## 研究 🔬

除引擎本身外，ContextHub 还是一条研究主线的运行时载体：**如何以可控的代价，让派生出来的知识保持新鲜。** 当一个上游事实发生变更时，一些从它派生、却并不字面包含它的下游产物会悄悄过时。难点在于判断"哪些过时了"：便宜的判断方式（一条规则、一次向量相似度）快，但会漏判；强力的大模型能抓住，却很贵。研究要回答的是——如何让每条依赖边上只花它真正值得花的算力，同时对"会漏掉多少"给出可控的上界。这与增量视图维护（IVM）不同：IVM 假设变更检测既精确又免费，而这里把"检测本身有代价、且会漏判"当作首要问题。

当前自动记忆 API 使用 [`contexthub.memory`](src/contexthub/memory/) 完成抽取、依赖维护、失效、修复和上下文检索。应用与 [MEME-32k 适配器](integrations/memebench/memory_research/) 共用这些组件；[最新版 MEME 结果](docs/memory-research/MEME-32K-RESULTS.md) 记录了实际评测配置和对应源码。

早期置信度级联组件（[`cascade_router`](src/contexthub/services/cascade_router.py) 和 [`dependency_discovery_service`](src/contexthub/services/dependency_discovery_service.py)）仍作为独立研究工具保留，没有接入当前自动记忆 API。[MEME 目录说明](integrations/memebench/README.md) 列出了当前适配器与早期运行器的入口。

> 该 harness 只是把外部工作映射到 ContextHub 上以便度量，并不内置上游数据集。数据请按各 harness 的说明单独获取。

## 文档 📄

| 文档 | 说明 |
|------|------|
| [MEME-32k 最新保留结果](docs/memory-research/MEME-32K-RESULTS.md) | 538/694（77.52%），六任务均值 77.29%；评测配置与源码记录 |
| [MEME-32k 运行指南](experiments/meme32k/README.md) | 数据准备、批量运行、恢复和评测配置 |
| [OpenClaw 集成指南](docs/setup/openclaw-integration-guide-zh.md) | 将 ContextHub 作为 OpenClaw context engine 的完整 5 终端搭建 |
| [Deep Agents + ContextHub 教程](docs/setup/deepagents-integration-guide.md) | 演示环境、模型配置、记忆共享和文档章节读取 |
| [Deep Agents 适配器参考](plugins/deepagents/README.md) | 原生异步工具、团队身份配置和测试方法 |
| [文档检索设计](docs/design%20and%20development/document-retrieval.md) | 两条检索路线、内外两层融合、当前实现、验证记录与待讨论问题（英文） |
| [文档章节生成说明](docs/setup/document-section-generation.md) | 模型配置、原文位置、回退行为和手动验证方法 |
| [本地部署与端到端验证](docs/setup/local-setup&end2end-verification-guide-zh.md) | 开发环境搭建、数据库迁移、端到端 demo |
| [MVP 验证计划](docs/mvp%20verification/mvp-verification-plan.md) | 三层验证：自动化测试 → API 闭环 → 运行时合同 |
| [开发者指南](docs/design%20and%20development/development-guide-zh.md) | API 概览、SDK 参考、技术选型、项目结构 |

## 参考文献 📚

- [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657) — Cemri et al., NeurIPS 2025：7 个 MAS 框架中 14 种失败模式的 MAST 分类法
- [Multi-Agent Memory Systems for Production](https://mem0.ai/blog/multi-agent-memory-systems) — Mem0, 2026
- [Governed Memory](https://arxiv.org/abs/2603.17787) — Taheri, 2026
- [Collaborative Memory](https://arxiv.org/abs/2505.18279) — 多用户记忆共享 + 动态 ACL
- [OpenViking](https://github.com/volcengine/OpenViking) — 核心设计理念来源（个人版上下文管理）
- [Model Context Protocol](https://www.anthropic.com/news/model-context-protocol) — Anthropic, 2024

## 许可证 ⚖️

[Apache License 2.0](LICENSE)
