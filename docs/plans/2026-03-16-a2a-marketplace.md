# A2A Agent Marketplace — 代码理解助手

**Date:** 2026-03-16
**Status:** Draft — 待用户确认

## 目标

构建一个基于 A2A 协议的 Agent 市场，多个 Agent 各有专长，用户给一个复合需求（比如"帮我分析这个项目的架构并画图"），Agent 之间通过 A2A 协议发现彼此能力、协商分工、协作完成任务。

**贴合用户当前学习目标：**
- 学 A2A 协议 → 每个 Agent 是独立 A2A Server
- 理解代码项目 → Agent 帮你读代码、写分析、画图
- 面试展示 → 体现 Agent 发现、协商、协作全流程

## 场景

用户输入：
```
帮我分析 /Users/xxx/coding/cip_backend 这个项目，
我想知道支付模块的架构和关键流程，画个架构图
```

系统自动分工：
1. **CodeReader Agent** 读代码，提取模块结构和关键逻辑
2. **Analyst Agent** 基于 CodeReader 的产出，写架构分析报告
3. **Diagrammer Agent** 基于分析结果，画 Mermaid 架构图/流程图

Agent 之间的互动（这是核心）：
- Analyst 发现信息不够 → 通过 A2A 向 CodeReader 追问："这个函数的调用链是什么？"
- Diagrammer 画完图 → 发给 Analyst 确认："这个架构图对吗？"
- Analyst 说"不对，少了 xx 模块" → Diagrammer 修改后重新提交

## Agent 设计

### 1. Registry Agent（市场注册中心）
- **角色**：Agent 发现和路由
- **能力**：管理所有 Agent 的 AgentCard，根据需求匹配合适的 Agent
- **A2A 特性**：实现 `getAgentCard` + Agent 列表查询

### 2. CodeReader Agent
- **角色**：代码阅读专家
- **Skills**：
  - `read_project_structure` — 扫描目录结构
  - `read_file` — 读取指定文件
  - `search_code` — grep/搜索代码
  - `trace_call_chain` — 追踪函数调用链
- **工具**：实际文件系统读取（不是 LLM 模拟）
- **A2A AgentCard**：
```json
{
  "name": "CodeReader",
  "description": "Reads and navigates codebases",
  "skills": [
    {"id": "read_project_structure", "name": "Read Project Structure"},
    {"id": "read_file", "name": "Read File"},
    {"id": "search_code", "name": "Search Code"},
    {"id": "trace_call_chain", "name": "Trace Call Chain"}
  ]
}
```

### 3. Analyst Agent
- **角色**：架构分析师
- **Skills**：
  - `analyze_architecture` — 分析项目架构
  - `analyze_module` — 分析指定模块
  - `write_report` — 写分析报告
- **特点**：会主动向 CodeReader 发 A2A 请求获取更多信息
- **A2A 互动**：
  - 收到任务 → 先请求 CodeReader 读项目结构
  - 分析中发现需要更多细节 → 追问 CodeReader
  - 产出报告后 → 发给 Diagrammer 让它画图

### 4. Diagrammer Agent
- **角色**：画图专家
- **Skills**：
  - `draw_architecture` — 画架构图（Mermaid）
  - `draw_sequence` — 画时序图（Mermaid）
  - `draw_flowchart` — 画流程图（Mermaid）
- **A2A 互动**：
  - 收到 Analyst 的分析 → 画图
  - 画完 → 发回 Analyst 确认
  - 被打回 → 根据反馈修改

## 核心协作流程

```
User: "分析 cip_backend 支付模块"
         ↓
   ┌─────────────┐
   │  Orchestrator│ ← 查 Registry，发现 3 个相关 Agent
   └──────┬──────┘
          │
    ┌─────┼──────────────────────────┐
    ↓     ↓                          ↓
┌────────┐   ┌──────────┐    ┌────────────┐
│CodeRead│   │ Analyst  │    │ Diagrammer │
│  Agent │   │  Agent   │    │   Agent    │
└────┬───┘   └─────┬────┘    └─────┬──────┘
     │             │               │
     │◄── A2A ────│  "读项目结构"   │
     │── 返回 ───►│               │
     │             │               │
     │◄── A2A ────│  "读支付模块"   │
     │── 返回 ───►│               │
     │             │               │
     │             │── A2A ──────►│  "画架构图"
     │             │               │
     │             │◄── A2A ──────│  "确认这个图？"
     │             │── "少了xx" ─►│
     │             │               │
     │             │◄── A2A ──────│  "修改后的图"
     │             │── "OK" ─────►│
     │             │               │
     └─────────────┴───────────────┘
                   ↓
            最终产出：分析报告 + 架构图
```

**这里体现了真正的 Agent 互动：**
- Agent 之间主动发起请求（不是被 Orchestrator 串起来）
- 有确认/打回循环（Analyst ↔ Diagrammer）
- 有追问机制（Analyst → CodeReader "再给我看看这个文件"）

## 技术实现

### A2A SDK 使用

```python
# Agent Server 端
from a2a.server import A2AServer
from a2a.types import AgentCard, Skill, Task, Message, Artifact

class CoderReaderAgent:
    def get_agent_card(self) -> AgentCard:
        return AgentCard(
            name="CodeReader",
            skills=[Skill(id="read_file", name="Read File"), ...],
            url="http://localhost:5001"
        )

    async def handle_task(self, task: Task) -> Task:
        # 根据 skill 分发处理
        ...

# Agent Client 端（Analyst 调 CodeReader）
from a2a.client import A2AClient

client = A2AClient(url="http://localhost:5001")
card = await client.get_agent_card()
result = await client.send_task(task)
```

### 文件结构

```
agent2agent/
├── agents/
│   ├── registry/
│   │   ├── server.py         # Registry Agent — Agent 发现
│   │   └── agent_card.json
│   ├── code_reader/
│   │   ├── server.py         # CodeReader A2A Server
│   │   ├── agent.py          # 实际逻辑（文件读取、grep）
│   │   └── agent_card.json
│   ├── analyst/
│   │   ├── server.py         # Analyst A2A Server
│   │   ├── agent.py          # 分析逻辑 + 主动调其他 Agent
│   │   └── agent_card.json
│   └── diagrammer/
│       ├── server.py         # Diagrammer A2A Server
│       ├── agent.py          # 画图逻辑
│       └── agent_card.json
├── orchestrator/
│   ├── router.py             # 需求路由 → 匹配 Agent
│   └── coordinator.py        # 协调初始任务分发
├── common/
│   ├── a2a_utils.py          # A2A 公共工具
│   └── config.py             # 配置（端口、LLM 等）
├── app.py                    # Streamlit UI — 显示 Agent 对话过程
├── start_all.py              # 一键启动所有 Agent Server
├── requirements.txt
└── README.md
```

### 实施步骤

**Phase 1: A2A 基础设施（2h）**
1. 搭建 CodeReader Agent（A2A Server + 文件读取能力）
2. 搭建 Registry Agent（管理 AgentCard 列表）
3. 验证 A2A 通信：Client → CodeReader → 返回结果

**Phase 2: 分析 Agent + 互动（3h）**
4. 搭建 Analyst Agent，实现主动调 CodeReader 的逻辑
5. 搭建 Diagrammer Agent
6. 实现 Analyst ↔ Diagrammer 确认/打回循环
7. 实现 Analyst → CodeReader 追问机制

**Phase 3: 编排 + UI（2h）**
8. Orchestrator：接收用户需求 → 查 Registry → 分发任务
9. Streamlit UI：实时展示 Agent 之间的 A2A 通信过程
10. 输出最终报告 + 图

**Phase 4: 收尾（1h）**
11. README + 面试讲述准备
12. 清理旧代码

**总计: 8h（CC 执行约 4-5h）**

## 面试讲述

1. **为什么选 A2A** — 开放协议，Agent 解耦，可独立部署替换
2. **和 MCP 的区别** — MCP 是 Agent→Tool 单向，A2A 是 Agent↔Agent 双向对等
3. **Agent 互动** — Analyst 会主动追问 CodeReader，Diagrammer 画的图要 Analyst 确认
4. **可扩展** — 想加新能力只需注册新 Agent，不改现有代码
5. **Agent 发现** — 通过 AgentCard 发现能力，不硬编码依赖
