# 🤖 A2A Agent Marketplace

> 基于 **A2A 协议**的多 Agent 代码理解助手 —— 多个专业 Agent 自动协作，帮你读懂任何代码库的架构并生成可视化图表。

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)](https://python.org)
[![A2A SDK](https://img.shields.io/badge/A2A_SDK-0.3.25-purple)](https://a2a-protocol.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red?logo=streamlit)](https://streamlit.io)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

## ✨ 这是什么

你输入一个本地项目路径，系统会自动：

1. **CodeReader Agent** 扫描目录结构、搜索关键代码
2. **Analyst Agent** 基于读到的代码，写一份架构分析报告
3. **Diagrammer Agent** 生成 Mermaid 架构图
4. **Analyst Agent** 审核图表，如有偏差打回 Diagrammer 修改
5. 最终产出：**中文分析报告 + 可视化架构图 + 可下载的 HTML 报告**

Agent 之间通过 **A2A 协议**互相发现、传递消息、协商结果 —— 不是一个大模型做所有事，而是多个专业 Agent 真正协作。

---

## 🎬 Demo

```
用户: 帮我分析 /Users/xxx/coding/my_project 的支付模块架构

🔍 路由中...
📂 CodeReader Agent → 读取项目结构: /Users/xxx/coding/my_project
✅ CodeReader 返回目录结构（63 行）
📂 CodeReader Agent → 搜索关键词: payment
✅ CodeReader 返回搜索结果（100 行）
🔍 Analyst Agent → 分析架构（调用 LLM）...
✅ Analyst Agent 架构分析完成
🎨 Diagrammer Agent → 生成 Mermaid 架构图...
✅ Diagrammer Agent 图表生成完成
🔄 Analyst Agent → 确认图表准确性...
✅ Analyst Agent 确认图表准确
🏁 所有 Agent 完成协作
```

> 每一步 A2A 调用实时显示，让你看到 Agent 之间的协作过程。

---

## 🏗️ 架构设计

```
用户输入
   ↓
Orchestrator (coordinator.py)
   ↓
┌──────────────────────────────────────────────┐
│  A2A Agent Marketplace                        │
│                                              │
│  ┌─────────────┐    ┌──────────────────────┐ │
│  │  Registry   │    │   CodeReader Agent   │ │
│  │  :5010      │    │   :5001              │ │
│  │  Agent 发现  │    │   读目录/文件/grep    │ │
│  └─────────────┘    └──────────────────────┘ │
│                                              │
│  ┌──────────────────┐  ┌──────────────────┐  │
│  │  Analyst Agent   │  │ Diagrammer Agent │  │
│  │  :5002           │◄─┤  :5003           │  │
│  │  架构分析 + 确认  │─►│  Mermaid 图生成  │  │
│  └──────────────────┘  └──────────────────┘  │
└──────────────────────────────────────────────┘
   ↓
Streamlit UI (app.py)
分析报告 + 图表渲染 + HTML 下载
```

### Agent 对照表

| Agent | 端口 | 技术 | 职责 |
|-------|------|------|------|
| Registry | 5010 | A2A Server | Agent 发现与路由 |
| CodeReader | 5001 | A2A Server + 文件系统 | 读代码，不调 LLM |
| Analyst | 5002 | A2A Server + Claude | 分析架构，协调其他 Agent |
| Diagrammer | 5003 | A2A Server + Claude | 生成 Mermaid 图表 |

---

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/your-username/agent2agent.git
cd agent2agent
```

### 2. 安装依赖

```bash
# 推荐用 uv（更快）
pip install uv
uv venv && source .venv/bin/activate
uv pip install -r requirements.txt

# 或直接用 pip
pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，填入你的 Anthropic API Key
```

```env
ANTHROPIC_API_KEY=sk-ant-xxxxx
ANTHROPIC_BASE_URL=https://api.anthropic.com
```

### 4. 启动所有 Agent

```bash
python start_all.py
```

成功后看到：
```
✅ Registry   — http://localhost:5010
✅ CodeReader — http://localhost:5001
✅ Analyst    — http://localhost:5002
✅ Diagrammer — http://localhost:5003
```

### 5. 启动 UI

```bash
# 新开一个终端
streamlit run app.py
# 打开 http://localhost:8501
```

---

## 💬 使用示例

| 输入 | 触发行为 |
|------|---------|
| `帮我分析 /path/to/project 的整体架构` | 完整流水线：读代码 → 分析 → 画图 |
| `分析 /path/to/project 的支付模块` | 同上，重点关注 payment 相关代码 |
| `list /path/to/project` | 只调 CodeReader，返回目录结构 |
| `A2A 和 MCP 有什么区别？` | 直接 LLM 回答，不触发 Agent 流水线 |

---

## 📁 项目结构

```
agent2agent/
├── agents/
│   ├── registry/server.py        # Registry A2A Server（Agent 发现）
│   ├── code_reader/
│   │   ├── agent.py              # 文件系统操作（无 LLM）
│   │   └── server.py             # CodeReader A2A Server
│   ├── analyst/
│   │   ├── agent.py              # 架构分析逻辑
│   │   └── server.py             # Analyst A2A Server
│   └── diagrammer/
│       ├── agent.py              # Mermaid 图生成逻辑
│       └── server.py             # Diagrammer A2A Server
├── orchestrator/
│   ├── coordinator.py            # 主调度流水线（带实时进度回调）
│   └── router.py                 # 意图路由（关键词匹配，无 LLM）
├── common/
│   ├── config.py                 # 端口/URL/LLM 全局配置
│   └── a2a_utils.py              # A2A 客户端封装
├── docs/
│   └── project-guide.html        # 交互式工程说明（可直接浏览器打开）
├── tests/
│   ├── test_a2a_imports.py
│   └── test_code_reader_agent.py
├── app.py                        # Streamlit 聊天 UI
├── start_all.py                  # 一键启动所有 Agent
├── requirements.txt
└── .env.example
```

---

## 🔑 核心技术亮点

### Agent 真正互动（区别于普通流水线）

| 普通 Orchestrator 模式 | 本项目 A2A 模式 |
|----------------------|----------------|
| 中央调度器串行控制所有步骤 | Analyst 主动向 CodeReader 追问 |
| Agent 被动等待调用 | Analyst ↔ Diagrammer 互相确认 |
| 流程固定 | 图表不准确时自动打回重做 |

### CodeReader 不用 LLM

CodeReader 全程用真实文件系统操作（Python `pathlib` + `rglob`），速度快、结果准确，零 token 消耗。

### A2A 协议标准接口

每个 Agent 暴露两个标准端点：
```
GET /.well-known/agent-card.json  →  暴露能力描述（AgentCard）
POST /                            →  JSON-RPC 接收任务，返回结果
```

Agent 之间通过 `A2AClient.send_message()` 互相调用，完全解耦，可独立部署替换。

---

## 🛠️ 开发

```bash
# 运行测试
pytest tests/ -v

# 单独启动某个 Agent（开发调试）
python -m uvicorn agents.code_reader.server:app --port 5001 --reload

# 查看工程说明文档
open docs/project-guide.html
```

---

## 🗺️ 技术栈

| 类别 | 技术 |
|------|------|
| 多 Agent 协议 | [A2A SDK 0.3.25](https://a2a-protocol.org)（Google） |
| LLM | [Anthropic Claude](https://anthropic.com)（claude-sonnet-4-6） |
| Agent Server | FastAPI + uvicorn |
| UI | Streamlit |
| 图表 | Mermaid.js |
| HTTP 客户端 | httpx |

---

## 📚 相关资源

- [A2A 协议规范](https://a2a-protocol.org)
- [google-a2a/a2a-python](https://github.com/google-a2a/a2a-python)
- [Anthropic Claude API 文档](https://docs.anthropic.com)

---

## 📄 License

MIT
