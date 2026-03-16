# Agent2Agent (A2A) Protocol Multi-Agent Refactor Plan

**Date:** 2026-03-16
**Status:** Draft — 待用户确认

## 背景

当前 `agent2agent` 项目是一个 LangGraph 串行 pipeline（plan → code → test → doc），每个 node 直接调 Anthropic API 生成文本。**不是真正的 Multi-Agent 系统。**

用户目标：**学习 A2A 协议，把这个项目改造成基于 A2A 的真正 Multi-Agent 系统。**

## A2A 协议核心概念

A2A（Agent-to-Agent）是 Google 开源的 Agent 间通信协议：

- **Agent Card**：每个 Agent 发布一个 JSON 描述自己的能力（skills）、端点、认证方式
- **Task**：Agent 之间协作的基本单位，有完整生命周期（submitted → working → completed/failed）
- **Message**：Agent 之间的通信载体（role=user/agent），包含 Parts（text/file/data）
- **Artifact**：Agent 产出的结果物（代码文件、文档等）
- **传输层**：JSON-RPC 2.0 over HTTP(S)，支持同步/SSE streaming/异步 push

**A2A vs MCP 的区别：**
- MCP = Agent 调用工具（client → server 单向）
- A2A = Agent 之间对等通信（agent ↔ agent 双向协作）

## 改造方案

### 架构

```
┌─────────────┐     A2A Protocol      ┌─────────────┐
│  Orchestrator│◄────────────────────►│  Coder Agent │
│  (Client)    │     JSON-RPC/HTTP     │  (A2A Server)│
│              │                       │  Port: 5001  │
│  LangGraph   │◄────────────────────►├──────────────┤
│  编排流程     │                      │ Reviewer Agent│
│              │◄────────────────────►│  (A2A Server)│
│              │                       │  Port: 5002  │
│              │◄────────────────────►├──────────────┤
└─────────────┘                       │ Tester Agent  │
                                      │  (A2A Server)│
                                      │  Port: 5003  │
                                      └──────────────┘
```

每个 Agent 是独立的 A2A Server 进程，暴露标准 A2A 接口。Orchestrator 通过 A2A 协议发现和调用它们。

### Agent 设计

| Agent | 端口 | Skills | 描述 |
|-------|------|--------|------|
| **Coder** | 5001 | `write_code`, `fix_code` | 根据需求写代码，根据 review/test 反馈修复代码 |
| **Reviewer** | 5002 | `review_code` | 审查代码，返回通过/打回+修改意见 |
| **Tester** | 5003 | `run_tests` | 生成测试并执行，返回通过/失败+错误信息 |

每个 Agent：
1. 有自己的 `AgentCard`（声明 skills/capabilities）
2. 作为 HTTP server 运行
3. 通过 A2A SDK 处理 `tasks/send` 请求
4. 返回标准 A2A `Message` + `Artifact`

### 协作流程

```
User 需求
    ↓
Orchestrator（LangGraph）
    ↓
    ├──[1] tasks/send → Coder Agent（skill: write_code）
    │       → 返回: Artifact（代码文件）
    ↓
    ├──[2] tasks/send → Reviewer Agent（skill: review_code）
    │       → 输入: Coder 的 Artifact
    │       → 返回: Message（approved/rejected + 修改意见）
    ↓
    ├──[2a] 如果 rejected → tasks/send → Coder Agent（skill: fix_code）
    │       → 输入: 原代码 + review 意见
    │       → 回到 [2]（最多 3 轮）
    ↓
    ├──[3] tasks/send → Tester Agent（skill: run_tests）
    │       → 输入: 代码 Artifact
    │       → 返回: Message（pass/fail + 错误信息）
    ↓
    ├──[3a] 如果 fail → tasks/send → Coder Agent（skill: fix_code）
    │       → 输入: 代码 + test 错误
    │       → 回到 [2]（最多 3 轮）
    ↓
    └── 完成: 输出代码 + review 记录 + 测试报告
```

**关键差异（vs 当前版本）：**
- Reviewer ↔ Coder 有对话循环（打回→修改→再审）
- Agent 之间通过标准 A2A 协议通信，不是函数调用
- 每个 Agent 是独立进程，可以独立部署/替换
- Agent 通过 AgentCard 发现彼此的能力

### 技术选型

| 组件 | 技术 |
|------|------|
| A2A SDK | `a2a-sdk` 0.3.25（已安装） |
| Agent Server | a2a-sdk 内置 HTTP server |
| Agent 内部 LLM | Anthropic API（保持不变） |
| 编排层 | LangGraph（保持不变，改为通过 A2A 调用 Agent） |
| UI | Streamlit（保持不变） |

### 文件结构（改造后）

```
agent2agent/
├── agents/
│   ├── coder/
│   │   ├── agent.py          # Coder Agent 实现
│   │   ├── agent_card.json   # A2A Agent Card
│   │   └── server.py         # A2A Server 启动入口
│   ├── reviewer/
│   │   ├── agent.py
│   │   ├── agent_card.json
│   │   └── server.py
│   └── tester/
│       ├── agent.py
│       ├── agent_card.json
│       └── server.py
├── orchestrator/
│   ├── graph.py              # LangGraph 编排（通过 A2A 调用 Agent）
│   ├── a2a_client.py         # A2A Client 封装
│   └── state.py              # State 定义
├── app.py                    # Streamlit UI
├── main.py                   # CLI 入口
├── start_agents.py           # 一键启动所有 Agent Server
└── docs/
    └── plans/
```

### 实施步骤

**Phase 1: Agent Server 搭建（核心）**
1. 用 a2a-sdk 搭建 Coder Agent Server，实现 AgentCard + tasks/send
2. 搭建 Reviewer Agent Server
3. 搭建 Tester Agent Server
4. 写 `start_agents.py` 一键启动所有 Agent

**Phase 2: Orchestrator 改造**
5. 写 `a2a_client.py` 封装 A2A 协议调用
6. 改造 `graph.py`：每个 node 改为通过 A2A Client 调用 Agent
7. 实现 Reviewer ↔ Coder 对话循环
8. 实现 Tester → Coder 失败重试循环

**Phase 3: UI & 收尾**
9. 更新 Streamlit UI，展示 Agent 通信过程
10. 更新 README
11. 写测试

### 面试讲述要点

改造完成后，面试可以讲：

1. **为什么用 A2A 而不是直接函数调用** — Agent 解耦，可独立部署/替换/扩展
2. **A2A vs MCP** — MCP 是 Agent→Tool，A2A 是 Agent↔Agent
3. **协作模式** — Reviewer 可以打回代码（不是单向 pipeline），展示真正的 Agent 协商
4. **可观测性** — 所有通信走标准 HTTP，可以用 A2A Inspector 观察
5. **技术细节** — AgentCard 发现机制、Task 生命周期、JSON-RPC 传输层

## 风险

- a2a-sdk 还在 0.3.x，API 可能不稳定
- 本地多进程启动/管理有一定复杂度
- Reviewer 循环逻辑需要和 LangGraph 条件路由配合

## 预估工作量

- Phase 1: 3-4 小时
- Phase 2: 2-3 小时
- Phase 3: 1-2 小时
- **总计: 6-9 小时（CC 执行约 3-4 小时）**
